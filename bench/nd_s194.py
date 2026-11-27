"""M9-S194: does F16 vary when the 8 Gen 3 is hot, with weights identical to the Q4_0 control? (amendment M9-S194,
reports/nd/m9_cause_prereg.md; written before any call).

M9-S185's design and readings with this chip's constants: Llama 3.2 1B in Q4_0 (e98128a5...) and F16 made from that Q4_0
(17fc197b...), package pin-hmxcap (fix = ND_HMX_NHVX=1), default 4 threads, 17 layers, ST-1's 12 prompts
(reports/data/nd_stress_ids.json) x 10 repeats = 120 calls per arm, 2 warm-up calls per start (sent, not counted).
Arms (S185's names and order): C4_a Ch_a | D4c_a Dhc_a D4h_a Dhh_a | Dhh_b D4h_b Dhc_b D4c_b | Ch_b C4_b.
Cool gate before every arm (the driver): >= 10 min since the last arm and cpu_max_c <= 35.1 C; the reading that passed it is
the arm's gate_c. Hot arms: after the warm-ups, the arm's own server serves uncounted 12-prompt passes until
cpu_max_c >= 65.5 C (at most 15 min, never at >= 95 C); start cpu_max_c is read after that.
Validity: V1 the two C arms of each format agree on every prompt; V2 threads 4 and all 17 layers on the NPU in every arm;
V3 hot arms start at >= 65.5 C (and < 95 C), cool arms' gate_c <= 35.1 C; V4 every arm 120 rows, 12 prompts x 10 ok records.
Levels per format and condition over two passes: "varies" both >= 3 prompts varying, "repeats" both <= 1, else "partly".
R1 control (Q4_0 hot varies); R2 F16 hot; R3 reported (cool levels, token-only varying counts, F16/Q4_0 median time).

    python -m bench.nd_s194 run <arm> <out dir> <board package dir> [--gate-c C]
    python -m bench.nd_s194 read <out dir>
"""
from __future__ import annotations

import json
import math
import sys
import time
from collections import Counter
from pathlib import Path

from bench.nd_s172 import record
from bench.nd_s185 import ARMS, FMT, REPEAT_MAX, SAFE_C, VARIES_MIN, level, parts, varying

MODELS = {"4": "Llama-3.2-1B-Instruct-Q4_0-pure-embq8.gguf", "h": "Llama-3.2-1B-Instruct-F16-from-q4.gguf"}
PROMPTS = "reports/data/nd_stress_ids.json"
N_PROMPTS, REPS, WARMUP = 12, 10, 2
HOT_C = 65.5           # registered: lower median H-block start of M9-S130 / S150 on the 8 Gen 3
COOL_C = 35.1          # registered: this board's cool gate
THREADS, LAYERS = 4, 17
HEAT_MAX_S = 900
FIX_ENV = "ND_HMX_NHVX=1"
CAP_LINE = "nd hmxcap: HMX matmuls use 1 HVX threads"
assert (VARIES_MIN, REPEAT_MAX) == (3, 1)   # S185's registered levels, reused unchanged
# per-chip constants: sm8650 = M9-S194; sm8750 = M9-S199 (hot 74.5 C = M9-S185's, cool 42.0 C = COOL_C_SM8750, 6 threads)
CHIPS = {"sm8650": {"hot_c": 65.5, "cool_c": 35.1, "threads": 4},
         "sm8750": {"hot_c": 74.5, "cool_c": 42.0, "threads": 6}}


def token_record(r: dict) -> str | None:
    """Token ids only (log-probabilities ignored): a call whose tokens match counts as unchanged for the reply."""
    if r.get("status") != "ok" or not r.get("tokens"):
        return None
    return json.dumps([t.get("id") for t in r["tokens"]])


def varying_tokens(rows: list[dict]) -> int:
    recs: dict = {}
    for r in rows:
        recs.setdefault(r["id"], set()).add(token_record(r))
    return sum(len(v) > 1 for v in recs.values())


def fix_agrees(rows_a: list[dict], rows_b: list[dict], n_prompts: int = N_PROMPTS, rec=record) -> tuple[dict, bool]:
    ref: dict = {}
    for r in rows_a + rows_b:
        k = rec(r)
        if k is not None:
            ref.setdefault(r["id"], set()).add(k)
    ok = len(ref) == n_prompts and all(len(v) == 1 for v in ref.values())
    return {i: next(iter(v)) for i, v in ref.items() if len(v) == 1}, ok


def lane_ok(lane: str, threads: int = THREADS, layers: int = LAYERS) -> bool:
    from bench.nd_g5 import lane_ok as g5_lane_ok
    r = g5_lane_ok("D_x", lane, layers, threads)       # D_x: no cap line required; only threads and layers are used here
    return bool(r["threads"] and r["all_layers_on_npu"])


def complete(rows: list[dict], n_prompts: int = N_PROMPTS, reps: int = REPS) -> bool:
    c = Counter(r["id"] for r in rows if record(r) is not None)
    return len(rows) == n_prompts * reps and len(c) == n_prompts and set(c.values()) == {reps}


def score(rows: dict, lanes: dict, starts: dict, *, hot_c: float = HOT_C, cool_c: float = COOL_C,
          threads: int = THREADS, layers: int = LAYERS, n_prompts: int = N_PROMPTS, reps: int = REPS, rules: str = "s194") -> dict:
    """rules "s194": as registered. rules "s194r" (amendment M9-S194r): V1 compares the C arms by token ids only (log-probabilities
    ignored, Shubham's 27 Nov rule), and V3 for a hot arm reads the top-up's own end reading (the one that ended the top-up)."""
    assert rules in ("s194", "s194r")
    rec = token_record if rules == "s194r" else record
    out: dict = {"arms": {}, "rules": rules}
    refs, v1 = {}, True
    for f in ("4", "h"):
        refs[f], ok = fix_agrees(rows[f"C{f}_a"], rows[f"C{f}_b"], n_prompts, rec)
        v1 &= ok
    v3 = True
    for a in ARMS:
        _, _, cond, _ = parts(a)
        st = starts.get(a) or {}
        if cond == "hot":
            t = (st.get("heat_topup") or {}).get("end_c") if rules == "s194r" else st.get("cpu_max_c")
            v3 &= t is not None and math.isfinite(t) and hot_c <= t < SAFE_C
        elif cond == "cool":
            g = st.get("gate_c")
            v3 &= g is not None and math.isfinite(g) and g <= cool_c
    val = {"V1_fix_records_agree": v1,
           "V2_threads_and_npu": all(lane_ok(lanes[a], threads, layers) for a in ARMS),
           "V3_start_temperatures": v3,
           "V4_complete_records": all(complete(rows[a], n_prompts, reps) for a in ARMS)}
    out["validity"] = val
    out["reported_cap_line"] = {a: (CAP_LINE in lanes[a]) for a in ARMS}   # expected: C arms True, D arms False
    for a in ARMS:
        k, f, cond, _ = parts(a)
        rs = rows[a]
        lat = sorted(r["latency_ms"] for r in rs if r.get("latency_ms"))
        st = starts.get(a) or {}
        out["arms"][a] = {"varying": varying(rs), "varying_tokens": varying_tokens(rs), "calls": len(rs),
                          "gate_c": st.get("gate_c"), "start_c": st.get("cpu_max_c"),
                          "changed": sum(rec(r) != refs[f].get(r["id"]) for r in rs) if k == "D" else None,
                          "topup_end_c": (st.get("heat_topup") or {}).get("end_c"),
                          "median_s": round(lat[len(lat) // 2] / 1000, 3) if lat else None}
    if not all(val.values()):
        out["reading"] = "no reading: invalid (" + ", ".join(x for x, ok in val.items() if not ok) + ")"
        return out
    lv = {}
    for f in ("4", "h"):
        for cond, suff in (("cool", "c"), ("hot", "h")):
            lv[(f, cond)] = level(out["arms"][f"D{f}{suff}_a"]["varying"], out["arms"][f"D{f}{suff}_b"]["varying"])
    out["levels"] = {f"{FMT[f]} {c}": v for (f, c), v in lv.items()}
    if lv[("4", "hot")] != "varies":
        out["R1_control"] = "no reading: the control did not vary"
        out["R2_F16_hot"] = out["R1_control"]
    else:
        out["R1_control"] = "the control varies"
        out["R2_F16_hot"] = {"varies": "F16 varies when hot", "repeats": "F16 repeats when hot", "partly": "partly"}[lv[("h", "hot")]]
    m4, mh = out["arms"]["D4c_a"]["median_s"], out["arms"]["Dhc_a"]["median_s"]
    out["R3_reported"] = {"F16 cool": lv[("h", "cool")], "Q4_0 cool": lv[("4", "cool")],
                          "token_only_varying": {a: out["arms"][a]["varying_tokens"] for a in ARMS if a.startswith("D")},
                          "median_s_F16_over_Q4_0": round(mh / m4, 2) if m4 and mh else None}
    out["reading"] = f"{out['R1_control']}; {out['R2_F16_hot']}"
    return out


def read_dir(d: Path, **kw) -> dict:
    def load(p: Path) -> list[dict]:
        return [json.loads(x) for x in open(p) if x.strip()] if p.exists() else []
    rows = {a: load(d / f"{a}.jsonl") for a in ARMS}
    lanes = {a: (d / f"{a}.lane.log").read_text(errors="replace") if (d / f"{a}.lane.log").exists() else "" for a in ARMS}
    starts = {a: json.loads((d / f"{a}.start.json").read_text()) if (d / f"{a}.start.json").exists() else {} for a in ARMS}
    return score(rows, lanes, starts, **kw)


# ---------- runner ----------

def heat_topup(ops, block, hot_c: float = HOT_C, max_s: float = HEAT_MAX_S, clock=time.monotonic) -> dict:
    """Uncounted passes on the arm's own server until cpu_max_c >= hot_c, max_s, or the safety limit (S185 r3's rule)."""
    start, passes = clock(), 0
    t = t0 = ops.temp()
    while t is not None and t < hot_c and t < SAFE_C and clock() - start < max_s:
        block(ops.url, "heat", passes)
        passes += 1
        t = ops.temp()
    return {"start_c": t0, "end_c": t, "passes": passes, "seconds": round(clock() - start, 1), "reached": bool(t is not None and t >= hot_c)}


def run_arm(arm: str, out: Path, ops, block, warm, *, gate_c: float | None, topup=heat_topup, hot_c: float = HOT_C) -> dict:
    kind, fmt, cond, _ = parts(arm)
    out.mkdir(parents=True, exist_ok=True)
    rows_path = out / f"{arm}.jsonl"
    if rows_path.exists() or (out / f"{arm}.done").exists():
        raise RuntimeError(f"{arm} exists: an arm is never overwritten")
    t = ops.temp()
    if t is None or not math.isfinite(t) or t >= SAFE_C:
        raise RuntimeError(f"missing or unsafe CPU temperature before start: {t}")
    ops.start(MODELS[fmt], [FIX_ENV] if kind == "C" else [])
    try:
        for _ in range(WARMUP):
            warm(ops.url)
        heat = topup(ops, block, hot_c) if cond == "hot" else None
        start = {"gate_c": gate_c, "cpu_max_c": ops.temp(), "heat_topup": heat, "laptop_time": time.strftime("%F %T")}
        (out / f"{arm}.start.json").write_text(json.dumps(start))
        rows = block(ops.url, arm, 0)
        rows_path.write_text("".join(json.dumps(r) + "\n" for r in rows))
        (out / f"{arm}.lane.log").write_text(ops.log())
    finally:
        ops.stop()
    (out / f"{arm}.done").write_text("done\n")
    return {"arm": arm, "rows": len(rows), "gate_c": gate_c, "start_c": start["cpu_max_c"], "heat": heat}


def stress_block(doc: dict, out: Path):
    from bench import nd_stress

    def block(url: str, arm: str, k: int) -> list[dict]:
        reps = REPS if arm != "heat" else 1
        tmp = out / f".tmp_{arm}_{k}.jsonl"
        nd_stress.run(doc, url, arm, reps, str(tmp), "npu")
        rows = [json.loads(x) for x in open(tmp) if x.strip()]
        temps = Path(str(tmp).replace(".jsonl", ".temps.jsonl"))
        if arm != "heat" and temps.exists():
            temps.rename(out / f"{arm}.temps.jsonl")
        tmp.unlink()
        temps.unlink(missing_ok=True)
        return rows
    return block


def main(argv=None) -> int:
    import argparse
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("run"); r.add_argument("arm", choices=ARMS); r.add_argument("out", type=Path); r.add_argument("pkg")
    r.add_argument("--gate-c", type=float); r.add_argument("--chip", choices=CHIPS, default="sm8650")
    rd = sub.add_parser("read"); rd.add_argument("out", type=Path); rd.add_argument("--chip", choices=CHIPS, default="sm8650")
    rd.add_argument("--rules", choices=("s194", "s194r"), default="s194")
    a = ap.parse_args(argv)
    if a.cmd == "read":
        print(json.dumps(read_dir(a.out, **CHIPS[a.chip], rules=a.rules), indent=1))
        return 0
    from bench.nd_s185_run import BoardOps
    from bench.nd_shape_run import call
    doc = json.load(open(PROMPTS))
    assert len(doc["requests"]) == N_PROMPTS
    ops = BoardOps(a.pkg)
    try:
        res = run_arm(a.arm, a.out, ops, stress_block(doc, a.out), lambda url: call(url, doc["requests"][0]["ids"]), gate_c=a.gate_c,
                      hot_c=CHIPS[a.chip]["hot_c"])
    except Exception as e:
        print(json.dumps({"arm": a.arm, "fatal": f"{type(e).__name__}: {e}"}))
        return 2
    print(json.dumps(res))
    return 0


if __name__ == "__main__":
    sys.exit(main())
