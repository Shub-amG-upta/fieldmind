"""M9-S58 (#45): readings from the six pass files (registered rules from bench.nd_length_sweep).
    python results/nd/score_m9_s58.py results/nd/m9_distinct_sm8650
"""
import json, sys
sys.path.insert(0, ".")
from bench import nd_length_sweep as L
D = sys.argv[1]; out = {"passes": {}}
def load(a): return [json.loads(l) | {"_order": i} for i, l in enumerate(open(f"{D}/{a}.jsonl")) if l.strip()]
for a in ["D_LA", "D_LB", "W100_LA", "W100_LB", "T1_LA", "T1_LB"]:
    rows = load(a)
    al, lo = [next(iter(L.varying_cells(rows, min_len=m).values())) for m in (0, L.LONG)]   # one session per file
    assert len({r["session"] for r in rows}) == 1, a
    out["passes"][a] = {"varying": al["varying"], "long_varying": lo["varying"], "first_only": al["first_only"], "failed_calls": al["failed_calls"]}
P = out["passes"]
out["readings"] = {"W100": L.wait_long_reading([P["D_LA"]["long_varying"], P["D_LB"]["long_varying"]], [P["W100_LA"]["long_varying"], P["W100_LB"]["long_varying"]]),
                   "T1": L.fix_long_reading([P["T1_LA"]["varying"], P["T1_LB"]["varying"]], [P["T1_LA"]["long_varying"], P["T1_LB"]["long_varying"]])}
print(json.dumps(out, indent=1))
