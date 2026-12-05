"""Figure data for the guard timeline (paper Fig. 8): changed calls per block of 20, unguarded default vs guarded arms.

Uses the registered scorer's own functions (bench.nd_s183: fix_reference, is_changed) on the committed rows of M9-S183 (8 Gen 3)
and M9-S184 (8 Elite). A changed call = its token record differs from the fix record of its prompt (C_a / C_b). Presentation only:
the per-block counts are not a registered measure; the registered readings are in each run's reading.json.

    python paper_nd/figures/nd24/fig_guard.py      # writes paper_nd/figures/nd24/guard.dat and prints the switch checks
"""
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
from bench import nd_s183 as S  # noqa: E402

RUNS = {"v75": ROOT / "results/nd/m9_s183_sm8650", "v79": ROOT / "results/nd/m9_s184_sm8750"}
ARMS = ["D_a", "D_b", "G1_a", "G1_b", "G3_a", "G3_b"]


def per_block(d: Path) -> tuple[dict, dict]:
    ref, ok = S.fix_reference(S.load(d / "C_a.jsonl"), S.load(d / "C_b.jsonl"))
    assert ok, f"{d}: fix references disagree"
    counts, switch = {}, {}
    for a in ARMS:
        rows = S.load(d / f"{a}.jsonl")
        c = [0] * 5
        for r in rows:
            if S.is_changed(r, ref):
                c[int(r["block"])] += 1
        counts[a] = c
        ev = [json.loads(ln) for ln in open(d / f"{a}.events.jsonl")] if (d / f"{a}.events.jsonl").exists() else []
        switch[a] = next((e["block"] + 1 for e in ev if e.get("switched")), None)
    return counts, switch


def main() -> None:
    out = ROOT / "paper_nd/figures/nd24/guard.dat"
    cols, data, sw_all = ["block"], {}, {}
    for chip, d in RUNS.items():
        counts, sw = per_block(d)
        for a in ARMS:
            cols.append(f"{chip}_{a}")
            data[f"{chip}_{a}"] = counts[a]
        sw_all[chip] = sw
    with open(out, "w") as f:
        f.write(" ".join(cols) + "\n")
        for b in range(5):
            f.write(" ".join([str(b + 1)] + [str(data[c][b]) for c in cols[1:]]) + "\n")
    print(open(out).read())
    print(json.dumps(sw_all))


if __name__ == "__main__":
    main()
