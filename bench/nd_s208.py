"""M9-S208 (7.4 on v75, S): does the prompt cache bring the variation back with the fix on? (amendment M9-S208,
reports/nd/m9_cause_prereg.md; written before any call).

M9-S104 (G, 8 Elite) had no reading because its cache barely acted (it re-read 655 of 722 tokens: consecutive prompts
share only the chat header). Here every prompt of nd_m9_first20.json is sent twice in a row: a cold copy (id "<n>c") and
an identical warm copy right after it (id "<n>w"). With cache_prompt on, the warm copy reuses the slot's KV of the cold
copy and evaluates only the last token(s), so its reply is computed from a cached prefix.

    python -m bench.nd_s208 build <out request file>
    python -m bench.nd_s208 read <out dir> [default threads, 4; M9-S208b on the SM8750: 6]
    python -m bench.nd_s208 build-c <out request file>      # M9-S208c
    python -m bench.nd_s208 read-c <out dir> [threads]       # M9-S208c
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from bench.nd_tune import record_hash  # noqa: E402

SOURCE = "reports/data/nd_m9_first20.json"
ARMS = ("F_n_a", "F_c_a", "D_c_a", "D_c_b", "F_c_b", "F_n_b")
REPS, N_PROMPTS = 5, 20
CALLS = REPS * N_PROMPTS * 2          # 200 per arm
SET_ASIDE = 2                         # first two calls of an arm (as every M9 run)
WARM_MAX_TOKENS = 16                  # a warm call evaluates at most this many prompt tokens when the cache acts
WARM_MIN = 80                         # of the 100 warm calls per cache-on arm
OK_SHARE = 0.98
BACK = 3                              # "the cache brings it back": >= 3 warm prompts varying in each F_c arm
CAP_LINE = "nd hmxcap: HMX matmuls use 1 HVX threads"
DEF_THREADS = 4
DATE = "26 Jul 2024"


def build(source: dict, start: int = 0, n: int = N_PROMPTS) -> dict:
    reqs = []
    for r in source["requests"][start:start + n]:
        reqs.append(dict(r, id=f"{r['id']}c"))
        reqs.append(dict(r, id=f"{r['id']}w"))
    return {"source": SOURCE, "design": "M9-S208 cold/warm pairs", "requests": reqs}


def varying(rows: list[dict], kind: str) -> int:
    by: dict = {}
    for r in rows[SET_ASIDE:]:
        if str(r["id"]).endswith(kind) and r.get("status") == "ok" and r.get("tokens"):
            by.setdefault(str(r["id"])[:-1], set()).add(record_hash(r["tokens"]))
    return sum(len(v) > 1 for v in by.values())


def modal_equal(rows: list[dict]) -> int:
    """Prompts whose most common warm reply equals the most common cold reply (reported, not a reading)."""
    from collections import Counter
    c: dict = {}
    for r in rows[SET_ASIDE:]:
        if r.get("status") == "ok":
            c.setdefault((str(r["id"])[:-1], str(r["id"])[-1]), Counter())[r.get("reply")] += 1
    keys = {k[0] for k in c}
    return sum(1 for k in keys if (k, "c") in c and (k, "w") in c
               and c[(k, "c")].most_common(1)[0][0] == c[(k, "w")].most_common(1)[0][0])


def arm_metrics(rows: list[dict], lane: str) -> dict:
    pe = [int(x) for x in re.findall(r"prompt eval time = +[0-9.]+ ms / +([0-9]+) tokens", lane)]
    hw = re.search(r"hwinfo: threads (\d+)", lane)
    return {"calls": len(rows), "ok": sum(r.get("status") == "ok" for r in rows),
            "unpinned": sum(r.get("date_string") != DATE for r in rows),
            "warm_varying": varying(rows, "w"), "cold_varying": varying(rows, "c"),
            "small_prompt_evals": sum(n <= WARM_MAX_TOKENS for n in pe), "prompt_evals": len(pe),
            "threads": int(hw.group(1)) if hw else None, "cap_line": CAP_LINE in lane,
            "warm_cold_modal_equal": modal_equal(rows)}


def score(m: dict[str, dict], threads: int = DEF_THREADS) -> dict:
    out: dict = {"arms": m}
    v = {
        "V1_complete": all(a in m and m[a]["calls"] == CALLS and m[a]["ok"] >= OK_SHARE * CALLS for a in ARMS),
        "V2_lanes": all(a in m and (m[a]["cap_line"] if a.startswith("F") else (m[a]["threads"] == threads and not m[a]["cap_line"]))
                        for a in ARMS),
        "V3_fix_holds_cold": all(a in m and m[a]["warm_varying"] == 0 and m[a]["cold_varying"] == 0 for a in ("F_n_a", "F_n_b")),
        "V4_cache_acts": all(a in m and m[a]["small_prompt_evals"] >= WARM_MIN for a in ARMS if "_c_" in a)
                         and all(a in m and m[a]["small_prompt_evals"] == 0 for a in ("F_n_a", "F_n_b")),
        "V5_date": all(a in m and m[a]["unpinned"] == 0 for a in ARMS),
    }
    out["validity"] = v
    if not all(v.values()):
        out["reading"] = "no reading: invalid (" + ", ".join(k for k, ok in v.items() if not ok) + ")"
        return out
    a, b = m["F_c_a"]["warm_varying"], m["F_c_b"]["warm_varying"]
    if a == 0 and b == 0:
        out["reading"] = "the fix holds with the cache"
    elif a >= BACK and b >= BACK:
        out["reading"] = "the cache brings it back"
    else:
        out["reading"] = "mixed"
    out["default_with_cache"] = {"warm_varying": [m["D_c_a"]["warm_varying"], m["D_c_b"]["warm_varying"]],
                                 "cold_varying": [m["D_c_a"]["cold_varying"], m["D_c_b"]["cold_varying"]]}
    return out


# M9-S208c (forward test of S208's post hoc observation): with the fix on, does the cache change the answer, repeatably?
C_ARMS = ("F_n_a", "F_c_a", "F_c_b", "F_n_b")
C_SOURCE, C_START = "reports/data/nd_m2_first50.json", 20     # requests 20-39: none shared with nd_m9_first20.json


def modal_text(rows: list[dict], kind: str | None = None) -> dict:
    from collections import Counter
    c: dict = {}
    for r in rows[SET_ASIDE:]:
        if r.get("status") == "ok" and (kind is None or str(r["id"]).endswith(kind)):
            c.setdefault(str(r["id"])[:-1], Counter())[r.get("reply")] += 1
    return {k: v.most_common(1)[0][0] for k, v in c.items()}


def score_c(rows: dict[str, list[dict]], lanes: dict[str, str], threads: int = DEF_THREADS, n: int = N_PROMPTS) -> dict:
    m = {a: arm_metrics(rows[a], lanes.get(a, "")) for a in C_ARMS if a in rows}
    ref = modal_text(rows["F_n_a"]) if "F_n_a" in rows else {}
    ref_b = modal_text(rows["F_n_b"]) if "F_n_b" in rows else {}
    differ = {a: sorted(k for k, t in modal_text(rows[a], "w").items() if ref.get(k) != t) for a in ("F_c_a", "F_c_b") if a in rows}
    v = {
        "V1_complete": all(a in m and m[a]["calls"] == REPS * n * 2 and m[a]["ok"] >= OK_SHARE * REPS * n * 2 for a in C_ARMS),
        "V2_lanes": all(a in m and m[a]["cap_line"] and m[a]["threads"] == threads for a in C_ARMS),
        "V3_fix_holds_cold": all(a in m and m[a]["warm_varying"] == 0 and m[a]["cold_varying"] == 0 for a in ("F_n_a", "F_n_b")),
        "V3b_reference_agrees": bool(ref) and ref == ref_b and len(ref) == n,
        "V4_cache_acts": all(a in m and m[a]["small_prompt_evals"] >= WARM_MIN for a in ("F_c_a", "F_c_b"))
                         and all(a in m and m[a]["small_prompt_evals"] == 0 for a in ("F_n_a", "F_n_b")),
        "V5_date": all(a in m and m[a]["unpinned"] == 0 for a in C_ARMS),
    }
    out: dict = {"arms": m, "validity": v, "warm_differs_from_uncached": differ}
    if not all(v.values()):
        out["reading"] = "no reading: invalid (" + ", ".join(k for k, ok in v.items() if not ok) + ")"
        return out
    a, b = differ["F_c_a"], differ["F_c_b"]
    if m["F_c_a"]["warm_varying"] == m["F_c_b"]["warm_varying"] == 0 and a and a == b:
        out["reading"] = "the cache changes the answer, repeatably"
    elif not a and not b:
        out["reading"] = "the cache does not change the answer"
    else:
        out["reading"] = "mixed"
    out["cold_differs_from_uncached"] = {x: sorted(k for k, t in modal_text(rows[x], "c").items() if ref.get(k) != t)
                                         for x in ("F_c_a", "F_c_b")}
    return out


def read_dir_c(d: Path, threads: int = DEF_THREADS, e: bool = False) -> dict:
    rows, lanes = {}, {}
    for a in C_ARMS:
        if (d / f"{a}.jsonl").exists():
            rows[a] = [json.loads(x) for x in open(d / f"{a}.jsonl") if x.strip()]
            lanes[a] = (d / f"{a}.lane.log").read_text(errors="ignore") if (d / f"{a}.lane.log").exists() else ""
    return (score_e if e else score_c)(rows, lanes, threads)


# M9-S208e: S208c's fix-arm design on S208's own prompts (nd_s208_cachepairs.json): does S208's post hoc set come back?
S208_SET = ["0", "1", "13", "16", "3", "4", "6"]      # S208 post hoc: warm text differs from uncached on these (both arms)


def score_e(rows: dict[str, list[dict]], lanes: dict[str, str], threads: int = DEF_THREADS) -> dict:
    out = score_c(rows, lanes, threads)
    if out["reading"].startswith("no reading"):
        return out
    d = out["warm_differs_from_uncached"]
    rep = all(out["arms"][a]["warm_varying"] == 0 for a in ("F_c_a", "F_c_b"))
    if rep and d["F_c_a"] == d["F_c_b"] == S208_SET:
        out["reading"] = "S208's set repeats"
    elif not d["F_c_a"] and not d["F_c_b"]:
        out["reading"] = "the cache does not change the answer"
    else:
        out["reading"] = "mixed"
    return out


# M9-S208f: breadth. S208c's design on 60 new agent prompts (requests 40-99 of nd_requests.json): how often does the cache
# change the answer? Same reading as S208c, plus the count reported as the estimate.
F_SOURCE, F_START, F_N = "reports/data/nd_requests.json", 40, 60


def read_dir_f(d: Path, threads: int = DEF_THREADS) -> dict:
    rows, lanes = {}, {}
    for a in C_ARMS:
        if (d / f"{a}.jsonl").exists():
            rows[a] = [json.loads(x) for x in open(d / f"{a}.jsonl") if x.strip()]
            lanes[a] = (d / f"{a}.lane.log").read_text(errors="ignore") if (d / f"{a}.lane.log").exists() else ""
    out = score_c(rows, lanes, threads, F_N)
    if "warm_differs_from_uncached" in out and not out["reading"].startswith("no reading"):
        out["estimate"] = {a: f"{len(v)} of {F_N}" for a, v in out["warm_differs_from_uncached"].items()}
    return out


def read_dir(d: Path, threads: int = DEF_THREADS) -> dict:
    m = {}
    for a in ARMS:
        f = d / f"{a}.jsonl"
        if f.exists():
            rows = [json.loads(x) for x in open(f) if x.strip()]
            lane = (d / f"{a}.lane.log").read_text(errors="ignore") if (d / f"{a}.lane.log").exists() else ""
            m[a] = arm_metrics(rows, lane)
    return score(m, threads)


def main(argv=None) -> int:
    argv = argv if argv is not None else sys.argv[1:]
    if len(argv) == 2 and argv[0] == "build":
        doc = build(json.loads(Path(SOURCE).read_text()))
        Path(argv[1]).write_text(json.dumps(doc, indent=1))
        print(len(doc["requests"]), "requests")
        return 0
    if len(argv) == 2 and argv[0] == "build-c":
        doc = build(json.loads(Path(C_SOURCE).read_text()), C_START)
        doc.update(source=C_SOURCE, design="M9-S208c cold/warm pairs, requests 20-39")
        Path(argv[1]).write_text(json.dumps(doc, indent=1))
        print(len(doc["requests"]), "requests")
        return 0
    if len(argv) == 2 and argv[0] == "build-f":
        doc = build(json.loads(Path(F_SOURCE).read_text()), F_START, F_N)
        doc.update(source=F_SOURCE, design="M9-S208f cold/warm pairs, requests 40-99")
        Path(argv[1]).write_text(json.dumps(doc, indent=1))
        print(len(doc["requests"]), "requests")
        return 0
    if len(argv) in (2, 3) and argv[0] == "read-f":
        print(json.dumps(read_dir_f(Path(argv[1]), int(argv[2]) if len(argv) == 3 else DEF_THREADS), indent=1))
        return 0
    if len(argv) in (2, 3) and argv[0] == "read-e":
        print(json.dumps(read_dir_c(Path(argv[1]), int(argv[2]) if len(argv) == 3 else DEF_THREADS, e=True), indent=1))
        return 0
    if len(argv) in (2, 3) and argv[0] == "read-c":
        print(json.dumps(read_dir_c(Path(argv[1]), int(argv[2]) if len(argv) == 3 else DEF_THREADS), indent=1))
        return 0
    if len(argv) in (2, 3) and argv[0] == "read":   # M9-S208b: optional default-arm thread count (SM8750: 6)
        print(json.dumps(read_dir(Path(argv[1]), int(argv[2]) if len(argv) == 3 else DEF_THREADS), indent=1))
        return 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main())
