"""Gate stage 1 (reports/gate_stage1_prereg.md), primary rule: does the gate keep accuracy?

    python bench/gate_stage1.py --runs results/benchmarks [--out results/gate/stage1_primary.json]

Reads the board runs of arms A (always ask the model) and C (the gate, `unsure_only`) in
`gate1_{A,C}_{boiler,cf,tep}`. Per scored tick (fault onset onward, hypotheses present; `gate_stage0.tick_records`),
group top-1 = 1 if the published rank-1 case is in the true case's look-alike group.

Primary: C - A, group top-1, mean over the scored ticks of the paired episodes (episodes with a finished run in both
arms); 95% interval from 2,000 resamples of episodes, seed 20261111. Reading: lower end >= -0.02 "the gate keeps
accuracy"; upper end < -0.02 "the gate costs accuracy"; else "undetermined".
Reported beside it: calls removed 1 - calls(C)/calls(A) (diagnostician calls, NPU lane; verifier calls apart),
wall time and NPU server CPU time saved, energy = (NPU calls A - C) x J per call (registered 0.1755 J: M9-S34's pinned
default-thread arms, fuel-gauge reading as read). Synthetic plants.
"""
from __future__ import annotations

import argparse
import collections
import gzip
import json
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from bench.gate_stage0 import tick_records  # noqa: E402

PLANTS = ("boiler", "cf", "tep")
KEEP = -0.02                 # DESIGN, reports/gate_stage1_prereg.md: the 2-point bar
BOOT, SEED = 2000, 20261111
J_PER_CALL = 0.1755          # registered (gate_step0b_prereg.md): mean gross J per call of M9-S34 N4_a, N4_b


def load_arm(runs: Path, arm: str) -> dict:
    """episode -> {plant, recs, diag, ver, wall, npu_cpu}"""
    out = {}
    for p in PLANTS:
        for f in sorted((runs / f"gate1_{arm}_{p}").glob("*_multi.run.json.gz")):
            r = json.load(gzip.open(f))
            res = f.with_name(f.name.replace(".run.json.gz", ".resources.json"))
            npu = None
            if res.exists():
                npu = (json.load(open(res)).get("processes", {}).get("npu") or {}).get("cpu_s")
            out[r["episode_id"]] = {"plant": p, "recs": tick_records(r), "diag": r.get("diag_calls", 0),
                                    "ver": r.get("ver_calls", 0), "wall": r.get("wall_clock_s", 0.0), "npu_cpu": npu}
    return out


def pooled(eps: list[str], arm: dict) -> float | None:
    rs = [x["agent"] for e in eps for x in arm[e]["recs"]]
    return sum(rs) / len(rs) if rs else None


def diff_ci(a: dict, c: dict, eps: list[str], boot: int = BOOT, seed: int = SEED) -> dict:
    """C - A over the scored ticks of `eps`; 95% interval from resampling episodes (both arms resampled together)."""
    scored = [e for e in eps if a[e]["recs"] or c[e]["recs"]]
    if not scored:
        return {"episodes": 0, "A": None, "C": None, "diff": None, "ci95": None}
    rng = random.Random(seed)
    xs = []
    for _ in range(boot):
        s = [scored[rng.randrange(len(scored))] for _ in scored]
        pa, pc = pooled(s, a), pooled(s, c)
        if pa is not None and pc is not None:
            xs.append(pc - pa)
    xs.sort()
    pa, pc = pooled(scored, a), pooled(scored, c)
    return {"episodes": len(scored), "ticks_A": sum(len(a[e]["recs"]) for e in scored),
            "ticks_C": sum(len(c[e]["recs"]) for e in scored), "A": round(pa, 4), "C": round(pc, 4),
            "diff": round(pc - pa, 4),
            "ci95": [round(xs[int(0.025 * (len(xs) - 1))], 4), round(xs[int(0.975 * (len(xs) - 1))], 4)]}


def reading(ci: list[float] | None) -> str:
    if ci is None:
        return "incomplete"
    if ci[0] >= KEEP:
        return "the gate keeps accuracy"
    if ci[1] < KEEP:
        return "the gate costs accuracy"
    return "undetermined"


def cost(a: dict, c: dict, eps: list[str], j_per_call: float = J_PER_CALL) -> dict:
    s = lambda arm, k: sum(arm[e][k] or 0 for e in eps)   # noqa: E731
    da, dc = s(a, "diag"), s(c, "diag")
    return {"diag_calls_A": da, "diag_calls_C": dc, "calls_removed": round(1 - dc / da, 4) if da else None,
            "ver_calls_A": s(a, "ver"), "ver_calls_C": s(c, "ver"),
            "wall_s_A": round(s(a, "wall"), 1), "wall_s_C": round(s(c, "wall"), 1),
            "wall_saved": round(1 - s(c, "wall") / s(a, "wall"), 4) if s(a, "wall") else None,
            "npu_cpu_s_A": round(s(a, "npu_cpu"), 1), "npu_cpu_s_C": round(s(c, "npu_cpu"), 1),
            "energy_saved_J": round((da - dc) * j_per_call, 1), "j_per_call": j_per_call}


def score(a: dict, c: dict) -> dict:
    paired = sorted(set(a) & set(c))
    unpaired = sorted(set(a) ^ set(c))
    prim = diff_ci(a, c, paired)
    out = {"paired_episodes": len(paired), "unpaired": unpaired, "primary": prim, "reading": reading(prim["ci95"]),
           "cost": cost(a, c, paired), "by_plant": {}}
    for p in PLANTS:
        eps = [e for e in paired if a[e]["plant"] == p]
        if eps:
            d = diff_ci(a, c, eps)
            out["by_plant"][p] = {"diff": d["diff"], "A": d["A"], "C": d["C"], "ci95": d["ci95"],
                                  "episodes": d["episodes"], "cost": cost(a, c, eps)}
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--runs", default="results/benchmarks")
    ap.add_argument("--out", default=None)
    a = ap.parse_args(argv)
    runs = Path(a.runs)
    out = score(load_arm(runs, "A"), load_arm(runs, "C"))
    s = json.dumps(out, indent=1)
    if a.out:
        Path(a.out).write_text(s)
    print(s)
    return 0


if __name__ == "__main__":
    sys.exit(main())
