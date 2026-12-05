# Answer length and prompt length vs text changes (S, post hoc, 21 Nov 17:07)

Not registered. Script `bench/nd_length_model.py` (empirical per-token hazard from first-divergence positions in same-session
call pairs, first 2 calls set aside; a mechanistic variant from top-1 / top-2 gaps and per-run gap noise). Data: ST-1 D (v79, v75),
M9-S76 D_a / D_b (v79 agent), M9-41 / M9-S51 GSM8K D sessions, M9-S65 MMLU D sessions.

## Result 1: a single per-token flip rate does NOT predict text changes across tasks (idea rejected)
| task (v79) | median answer tokens | observed pairwise text change | predicted from p = 0.032 |
|---|---|---|---|
| MMLU letter (grammar) | 2 | 0.0046 | 0.064 |
| ST-1 (free text) | 16 | 0.440 | 0.377 |
| agent JSON (grammar) | 31 | 0.149 | 0.658 |
| GSM8K working (free text) | 146 | 0.626 | 0.975 |
| GSM8K (v75) | 130 | 0.087 | 0.889 |

Per-token hazard: ST-1 0.042, agent 0.0048 (9×). The mechanistic variant matches ST-1's mean (0.42 vs 0.44) but not which
prompts diverge (Spearman −0.16, 12 prompts), and over-predicts the grammar-constrained agent (0.45 vs 0.13; the top-20 includes
tokens the grammar forbids, so gaps are understated) and v75 (0.56 vs 0.25).

## Result 2 (descriptive): the per-token flip rate rises with prompt length; long answers compound it
| prompt | v79 hazard | v75 hazard |
|---|---|---|
| ~140 tokens, GSM8K (implied from the observed rate and length) | 0.0067 | 0.0007 |
| 1,400 tokens, ST-1 | 0.0236 | 0.0136 |
| 2,500 tokens, ST-1 | 0.0796 | 0.0266 |

Within ST-1 (the same sources cut at two lengths) the hazard rises 3.4× (v79) and 2.0× (v75) from 1,400 to 2,500 tokens.
Constrained answers flip less (agent ~0.005 at ~700-token prompts; MMLU ~0.002). Extrapolating ST-1's rates to GSM8K's short
prompts misses by ~30×: content and format matter, so this is a description, not a predictive law.

## Limits
Post hoc; tasks differ in content, session temperature and date pinning (within-session pairs only, so the date is constant
within a pair); the GSM8K and MMLU rows carry no token records, so their hazard is implied, not measured; one model (3B).
