"""nd m10: benchmark reliability from the m8b GSM8K repeats (existing data, no new runs).
Per-pass accuracy (final #### number == gold, bench.nd_gsm8k.final_number), 10 passes per lane x 100 questions."""
import json, glob, itertools, random, statistics as st, collections, sys
sys.path.insert(0, '.')
from bench import nd_gsm8k as G
doc = json.load(open('reports/data/nd_gsm8k100_requests.json'))
ans = {q['id']: q['answer'] for q in doc['requests']}
acc = {}
for lane in ('npu', 'cpu'):
    rows = [json.loads(l) for f in sorted(glob.glob(f'results/nd/m8b_gsm8k/*_{lane}_s*.jsonl')) for l in open(f)]
    by = collections.defaultdict(list)
    for r in rows:
        if r['status'] == 'ok':
            by[(r['session'], r['rep'])].append(G.final_number(r['reply']) == ans[r['id']])
    acc[lane] = [sum(v) / len(v) for k, v in sorted(by.items())]
out = {}
for lane, a in acc.items():
    d = [abs(x - y) for x, y in itertools.combinations(a, 2)]
    out[lane] = {"per_pass": a, "mean": st.mean(a), "sd": st.stdev(a), "min": min(a), "max": max(a),
                 "same_config_pairs": len(d), "pairs_diff_ge_2pt": sum(x >= 0.02 - 1e-9 for x in d),
                 "pairs_diff_ge_3pt": sum(x >= 0.03 - 1e-9 for x in d), "max_diff": max(d)}
n, c = acc['npu'], acc['cpu']
pairs = [(x, y) for x in n for y in c]
out["npu_vs_cpu_single_pass"] = {"pairs": len(pairs), "npu_higher": sum(x > y for x, y in pairs),
                                 "cpu_higher": sum(x < y for x, y in pairs), "tie": sum(x == y for x, y in pairs),
                                 "mean_npu": st.mean(n), "mean_cpu": st.mean(c)}
s = st.stdev(n)
# formula: SE of a difference of two k-pass means = s*sqrt(2/k); need d >= 2 SE  ->  k >= 8 s^2 / d^2
out["passes_needed_formula"] = {f"{int(d*100)}pt": 8 * s * s / (d * d) for d in (0.01, 0.02, 0.03)}
# independent check: resample k passes twice from the NPU passes (same config, null), 2.5/97.5 percentiles of the
# difference of means: the half-width is the smallest difference that k passes per side can tell apart from noise
random.seed(20261113)
chk = {}
for k in (1, 2, 4, 8, 16):
    diffs = sorted(st.mean(random.choices(n, k=k)) - st.mean(random.choices(n, k=k)) for _ in range(20000))
    chk[k] = {"half_width_95": (diffs[int(0.975 * len(diffs))] - diffs[int(0.025 * len(diffs))]) / 2,
              "formula_2se": 2 * s * (2 / k) ** 0.5}
out["resampling_check"] = chk
print(json.dumps(out, indent=1))
