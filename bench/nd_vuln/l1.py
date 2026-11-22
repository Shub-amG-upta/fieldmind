"""L1 (post hoc): per agent prompt, clean share (record == the HMX-cap fix's) vs prompt length / final micro-batch size.
Default arms with a cap reference in the same run: v75 M9-S135 (D_a, D_b vs C_a, C_b) + M9-S137 (D_a, D_b vs C_a, C_b); v79 M9-S138."""
import json, re, sys, collections, statistics
sys.path.insert(0, '/Users/shubhamgupta/Desktop/field-mind/.worktrees/board')
from bench import nd_clean
from bench.nd_handoff import spearman
RUNS = {'v75': ['/Users/shubhamgupta/Desktop/field-mind/.worktrees/nd-run14/results/nd/m9_s135_sm8650',
                '/Users/shubhamgupta/Desktop/field-mind/.worktrees/nd-run15/results/nd/m9_s137_sm8650'],
        'v79': ['/Users/shubhamgupta/Desktop/field-mind/.worktrees/board/results/nd/m9_s138_sm8750']}
EV = re.compile(r"task\.n_tokens = (\d+)")
L = lambda p: [json.loads(x) for x in open(p)]
out = {}
for chip, dirs in RUNS.items():
    clean = collections.defaultdict(lambda: [0, 0]); length = {}
    for d in dirs:
        ref = nd_clean.reference([L(f'{d}/C_a.jsonl'), L(f'{d}/C_b.jsonl')])
        for arm in ('D_a', 'D_b'):
            rows = L(f'{d}/{arm}.jsonl')
            toks = [int(x) for x in EV.findall(open(f'{d}/{arm}.lane.log', errors='replace').read())]
            assert len(toks) >= len(rows), (d, arm, len(toks), len(rows))
            toks = toks[-len(rows):]                       # the last len(rows) prompts are the counted calls, in order
            for r, t in zip(rows, toks):
                length.setdefault(r['id'], set()).add(t)
            for r in rows[2:]:
                if r.get('status') == 'ok' and r.get('tokens') and r['id'] in ref:
                    c = clean[r['id']]; c[1] += 1; c[0] += nd_clean.record(r) == ref[r['id']]
    bad = {k: v for k, v in length.items() if len(v) != 1}
    ids = sorted(clean, key=lambda k: min(length[k]))
    L_ = [min(length[k]) for k in ids]; rem = [l - 512 for l in L_]; share = [clean[k][0] / clean[k][1] for k in ids]
    print(f'{chip}: prompts {len(ids)}, length ambiguities {len(bad)}; pooled clean {sum(c[0] for c in clean.values())}/{sum(c[1] for c in clean.values())}')
    for k, l, s in zip(ids, L_, share):
        print(f'   prompt {k:>3}  tokens {l}  final chunk {l-512:3d}  clean {clean[k][0]:2d}/{clean[k][1]}  {s:.2f}')
    print(f'   Spearman(final chunk size, clean share) = {spearman(rem, share):+.3f}   (H1 predicts +, the length law predicts -)')
    out[chip] = {'ids': ids, 'tokens': L_, 'clean': [clean[k] for k in ids]}
json.dump(out, open('/private/tmp/claude-501/-Users-shubhamgupta-Desktop-field-mind/4c5c72b7-0d30-466c-b3eb-26c6df296e4f/scratchpad/vul/l1.json', 'w'))
