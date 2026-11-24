"""Figure fig:onset (post hoc). Share of calls equal to the fix's answer per block of 20 calls, fresh sessions on a cooled chip.
Same logic as reports/nd/rawdata_review_2026-11-23/onset.py (full token record with logprobs, md5 of json.dumps(sort_keys=True)),
reading the rows in results/nd directly. Reference: v75 = M9-S152 C_a + C_b; v79 = each run's own C_a + C_b.
Writes onset.dat (one column per arm and per-chip means) and prints the equal-to-fix counts per block (the 23 Nov table).
Run: env -u PYTHONPATH .venv/bin/python paper_nd/figures/nd24/fig_onset.py"""
import collections, hashlib, json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
RES = ROOT / "results" / "nd"
OUT = Path(__file__).resolve().parent
ARMS = [  # (chip, run, arm, column name)
    ("v75", "m9_s165_sm8650", "D_a", "v75_S165_D_a"),
    ("v75", "m9_s152_sm8650", "D_a", "v75_S152_D_a"), ("v75", "m9_s152_sm8650", "D_b", "v75_S152_D_b"),
    ("v75", "m9_s152_sm8650", "W_a", "v75_S152_W_a"), ("v75", "m9_s152_sm8650", "W_b", "v75_S152_W_b"),
    ("v75", "m9_s165_sm8650", "ACT_a", "v75_S165_ACT_a"), ("v75", "m9_s165_sm8650", "UNL_a", "v75_S165_UNL_a"),
    ("v79", "m9_s136_sm8750", "D_a", "v79_S136_D_a"), ("v79", "m9_s136_sm8750", "D_b", "v79_S136_D_b"),
    ("v79", "m9_s138_sm8750", "D_a", "v79_S138_D_a"), ("v79", "m9_s138_sm8750", "D_b", "v79_S138_D_b"),
]


def H(r):
    return hashlib.md5(json.dumps(r["tokens"], sort_keys=True).encode()).hexdigest()


def load(run, arm):
    return [json.loads(x) for x in open(RES / run / f"{arm}.jsonl") if x.strip()]


def ref_of(run):
    ref = {}
    for arm in ("C_a", "C_b"):
        for r in load(run, arm)[2:]:
            if r.get("status") == "ok" and r.get("tokens"):
                ref.setdefault(r["id"], set()).add(H(r))
    return {k: next(iter(v)) for k, v in ref.items() if len(v) == 1}


def blocks(rows, ref, bs=20):
    k, n = collections.Counter(), collections.Counter()
    for i, r in enumerate(rows):
        if r.get("status") != "ok" or r.get("id") not in ref or not r.get("tokens"):
            continue
        q = i // bs
        n[q] += 1
        k[q] += H(r) == ref[r["id"]]
    return [(k[q], n[q]) for q in range(5)]


ref152 = ref_of("m9_s152_sm8650")
res = {}
for chip, run, arm, col in ARMS:
    ref = ref152 if chip == "v75" else ref_of(run)
    res[col] = blocks(load(run, arm), ref)
    print(f"{col:16s} equal-to-fix per 20 calls: " + " ".join(f"{k}/{n}" for k, n in res[col]))
cols = [c for *_, c in ARMS]
mean = {chip: [sum(res[c][q][0] / res[c][q][1] for c in cols if c.startswith(chip)) / sum(c.startswith(chip) for c in cols)
               for q in range(5)] for chip in ("v75", "v79")}
with open(OUT / "onset.dat", "w") as f:
    f.write("block mid " + " ".join(cols) + " mean_v75 mean_v79\n")
    for q in range(5):
        f.write(f"{q+1} {q*20+10} " + " ".join(f"{res[c][q][0]/res[c][q][1]:.4f}" for c in cols)
                + f" {mean['v75'][q]:.4f} {mean['v79'][q]:.4f}\n")
print("mean share equal to fix, per block:")
for chip in mean:
    print(" ", chip, " ".join(f"{m:.3f}" for m in mean[chip]))
