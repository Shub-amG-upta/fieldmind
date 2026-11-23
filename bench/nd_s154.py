"""M9-S154 / M9-S155 (pre-registered, reports/nd/m9_cause_prereg.md): why are agent prompts more exposed?

40 prompts (reports/data/nd_s154_prompts.json): the 20 agent prompts as token ids, each paired with a TEP prompt cut to the same
length, alternating, sent by the same raw client (bench.nd_s139 run) back to back. Arms on pin-hmxsel at the default threads:
D512 / D1024 (micro-batch 512 = default, or -ub 1024) and the references C512 / C1024 (ND_HMX_NHVX=1 with the same micro-batch),
palindromic: D512_a D1024_a C512_a C1024_a C1024_b C512_b D1024_b D512_b. A call is clean if its full record equals its reference
arm's record for that prompt (first 2 calls of a session aside).
    python -m bench.nd_s154 read <out dir> [threads]
R1 (content at equal length and pacing): D512, agent clean < TEP clean, one-sided Fisher p < ALPHA.
R2 (micro-batch): agent prompts, D1024 clean vs D512 clean, two-sided Fisher p < ALPHA (direction reported).
Validity: each C arm <= 1 of 40 prompts varying; each D512 pass >= 10 of 20 agent prompts varying; 'hwinfo: threads N' in every
lane log; the 1024 arms' lane logs show n_ubatch = 1024 and the 512 arms' 512 (else that arm is void).
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

SKIP = 2
ALPHA = 0.01
ARMS = ("D512_a", "D1024_a", "C512_a", "C1024_a", "C1024_b", "C512_b", "D1024_b", "D512_b")
D_MIN_AGENT_VARYING, FIX_MAX_VARYING = 10, 1
_UB = re.compile(r"n_ubatch\s*=\s*(\d+)")


def _rec(r: dict) -> str:
    return json.dumps(r["tokens"], sort_keys=True)


def _ok(rows: list[dict]) -> list[dict]:
    return [r for r in rows[SKIP:] if r.get("status") == "ok" and r.get("tokens")]


def reference(rows_a: list[dict], rows_b: list[dict]) -> tuple[dict, int]:
    """One record per prompt over both passes of a C arm; returns (ref, prompts varying in the worse pass)."""
    by: dict = {}
    worst = 0
    for rows in (rows_a, rows_b):
        mine: dict = {}
        for r in _ok(rows):
            mine.setdefault(r["id"], set()).add(_rec(r))
            by.setdefault(r["id"], set()).add(_rec(r))
        worst = max(worst, sum(len(v) > 1 for v in mine.values()))
    return {k: next(iter(v)) for k, v in by.items() if len(v) == 1}, worst


def counts(rows: list[dict], ref: dict, family: dict) -> dict:
    out = {f: {"clean": 0, "calls": 0} for f in ("agent", "tep")}
    for r in _ok(rows):
        if r["id"] in ref:
            c = out[family[r["id"]]]
            c["calls"] += 1
            c["clean"] += _rec(r) == ref[r["id"]]
    return out


def agent_varying(rows: list[dict], family: dict) -> int:
    by: dict = {}
    for r in _ok(rows):
        if family.get(r["id"]) == "agent":
            by.setdefault(r["id"], set()).add(_rec(r))
    return sum(len(v) > 1 for v in by.values())


def ub_of(log_text: str) -> int | None:
    m = _UB.findall(log_text)
    return int(m[-1]) if m else None


def read(rows: dict[str, list[dict]], family: dict, ubs: dict[str, int | None] | None = None,
         threads: dict[str, bool] | None = None) -> dict:
    from scipy.stats import fisher_exact
    ubs, threads = ubs or {}, threads or {}
    void = [a for a in ARMS if a in ubs and ubs[a] != (1024 if "1024" in a else 512)]
    ref512, v512 = reference(rows["C512_a"], rows["C512_b"])
    ref1024, v1024 = reference(rows["C1024_a"], rows["C1024_b"])
    d_ok = all(agent_varying(rows[a], family) >= D_MIN_AGENT_VARYING for a in ("D512_a", "D512_b"))
    c_ok = v512 <= FIX_MAX_VARYING and v1024 <= FIX_MAX_VARYING
    bad_threads = [a for a in ARMS if a in threads and not threads[a]]
    out: dict = {"void_arms": void, "C_varying": {"512": v512, "1024": v1024},
                 "validity": {"D512_agent_varies": d_ok, "C_fixes": c_ok, "threads_ok": not bad_threads,
                              "ub_ok": not any(a.startswith("C") or a.startswith("D512") for a in void)}}
    pool = lambda arms, ref: {f: {k: sum(counts(rows[a], ref, family)[f][k] for a in arms) for k in ("clean", "calls")}
                              for f in ("agent", "tep")}
    c512 = pool(("D512_a", "D512_b"), ref512)
    out["D512"] = c512
    if not all(out["validity"].values()):
        out["reading"] = "no reading"
        return out
    a, t = c512["agent"], c512["tep"]
    p1 = float(fisher_exact([[a["clean"], a["calls"] - a["clean"]], [t["clean"], t["calls"] - t["clean"]]],
                            alternative="less").pvalue)
    out["R1_p"] = p1
    out["R1"] = ("agent content is more exposed at equal length and pacing" if p1 < ALPHA else
                 "no content effect at equal length and pacing")
    if any(x in void for x in ("D1024_a", "D1024_b", "C1024_a", "C1024_b")):
        out["R2"] = "void (micro-batch arm did not run at 1024)"
    else:
        c1024 = pool(("D1024_a", "D1024_b"), ref1024)
        out["D1024"] = c1024
        a2 = c1024["agent"]
        p2 = float(fisher_exact([[a2["clean"], a2["calls"] - a2["clean"]], [a["clean"], a["calls"] - a["clean"]]],
                                alternative="two-sided").pvalue)
        out["R2_p"] = p2
        direction = "cleaner" if a2["clean"] / max(a2["calls"], 1) > a["clean"] / max(a["calls"], 1) else "less clean"
        out["R2"] = (f"the micro-batch size changes the exposure (agent prompts {direction} at 1024)" if p2 < ALPHA else
                     "no micro-batch effect")
    out["reading"] = out["R1"] + "; " + out["R2"]
    return out


def read_dir(d: Path, want_threads: int, prompts: str = "reports/data/nd_s154_prompts.json") -> dict:
    from bench.nd_s135 import threads_ok
    family = {r["id"]: r["family"] for r in json.load(open(prompts))["requests"]}
    rows, ubs, thr = {}, {}, {}
    for a in ARMS:
        rows[a] = [json.loads(x) for x in open(d / f"{a}.jsonl")]
        log = (d / f"{a}.lane.log").read_text(errors="replace") if (d / f"{a}.lane.log").exists() else ""
        ubs[a], thr[a] = ub_of(log), threads_ok(log, want_threads)
    r = read(rows, family, ubs, thr)
    r["ubatch_seen"] = ubs
    return r


if __name__ == "__main__":
    if len(sys.argv) >= 3 and sys.argv[1] == "read":
        print(json.dumps(read_dir(Path(sys.argv[2]), int(sys.argv[3]) if len(sys.argv) > 3 else 4), indent=1))
    else:
        print(__doc__)
