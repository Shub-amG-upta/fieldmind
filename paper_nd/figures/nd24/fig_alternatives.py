"""Figure fig:alternatives (post hoc). Per prompt and chip: calls whose token ids differ from the chip's fix answer, in all default arms
(D_a, D_b, W0_a, W0_b) of reports/nd/rawdata_review_2026-11-24/common.RUNS, split into the prompt's most common alternative and the other
alternatives, and into alternatives that also occur on the other chip (same token-id record for the same prompt) or on this chip only.
Logic copied from reports/nd/rawdata_review_2026-11-24/a2.py (token-id record hash, first 2 calls of each arm set aside, Llama 3.2 3B).
Writes alternatives.dat; prints totals (compare with a2.py: v75 changed/distinct, v79 changed/distinct, shared).
Run: env -u PYTHONPATH .venv/bin/python paper_nd/figures/nd24/fig_alternatives.py"""
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "reports" / "nd" / "rawdata_review_2026-11-24"))
from common import RUNS, arms, chip, rec, rows  # noqa: E402

OUT = Path(__file__).resolve().parent
LL = "Llama-3.2-3B-Instruct-Q4_0-pure-embq8.gguf"
DARMS = ("D_a", "D_b", "W0_a", "W0_b")
ref = {}
for run in RUNS:
    for a, p in arms(run).items():
        if a.startswith("C_"):
            for r in rows(p)[2:]:
                k = rec(r)
                if k and r.get("model") == LL:
                    ref[(chip(run), r["id"])] = k
alt = defaultdict(Counter)
n_calls, n_changed = Counter(), Counter()
for run in RUNS:
    for a, p in arms(run).items():
        if a not in DARMS:
            continue
        for r in rows(p)[2:]:
            if r.get("model") != LL:
                continue
            k, c = rec(r), chip(run)
            if not k or (c, r["id"]) not in ref:
                continue
            n_calls[c] += 1
            if k != ref[(c, r["id"])]:
                n_changed[c] += 1
                alt[(c, r["id"])][k] += 1
recs = {c: {(i, k) for (cc, i), C in alt.items() if cc == c for k in C} for c in ("v75", "v79")}  # (prompt, record): same prompt only
shared = recs["v75"] & recs["v79"]
lines = ["chip c prompt top_both top_only other_both other_only n_changed n_distinct"]
tot = {}
for c in ("v75", "v79"):
    t = Counter()
    for i in range(20):
        C = alt.get((c, i), Counter())
        topk = C.most_common(1)[0][0] if C else None
        v = Counter()
        for k, n in C.items():
            v[("top" if k == topk else "other", "both" if (i, k) in shared else "only")] += n
        lines.append(f"{c} {c[1:]} {i+1} {v['top','both']} {v['top','only']} {v['other','both']} {v['other','only']} {sum(C.values())} {len(C)}")
        t.update(v)
    tot[c] = t
    print(f"{c}: default calls {n_calls[c]}, changed {n_changed[c]}, distinct alternatives {len(recs[c])}, "
          f"changed calls taking each prompt's top alternative {(t['top','both']+t['top','only'])/n_changed[c]:.2f}")
print(f"alternatives seen on both chips: {len(shared & recs['v75'])} of {len(recs['v75'])} v75 distinct "
      f"({len(shared & recs['v79'])} of {len(recs['v79'])} v79 distinct)")
for c in tot:
    print(f"{c} calls by class:", dict(tot[c]))
(OUT / "alternatives.dat").write_text("\n".join(lines) + "\n")
