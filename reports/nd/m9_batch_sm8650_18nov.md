# SM8650 runs of 18 Nov (and #59 SM8750): scores — report

## Status
DONE — scored #54 (M9-S63), #59 (M9-S64, both chips), #62 (M9-S65), M9-S67 on the SM8650 from raw rows; readings as pre-registered.
#45 (M9-S58) reading quoted from its driver (`m9_distinct_sm8650/m9.log`, 03:11): T1 "the safe thread count holds on long prompts", W100 "partial".

## Results
| run | arm | result |
|---|---|---|
| #54 M9-S63 SM8650 | D_a / S_a / S_b / D_b | changed 3 / 0 / 0 / 1 of 200; flipped 2 / 0 / 0 / 1; failed 0 everywhere; accuracy 0.6371 / 0.6405 / 0.6405 / 0.6388. **Reading: "rare"** (as on the SM8750: 0 / 4) |
| #59 M9-S64 SM8650 | GPU G_a G_b, CPU C_a C_b | share 1.0 in all four; 0 / 20 prompts varying; 0 odd; 0 failed: **repeatable** |
| #59 M9-S64 SM8750 (G's raw) | GPU G_a G_b, CPU C_a C_b | share 1.0 in all four; 0 / 20 varying; 0 odd; 0 failed: **repeatable** |
| #62 M9-S65 SM8650 | D_s1 D_s2 T_s1 T_s2 | differing questions 1 / 0 / 0 / 0 of 300; accuracy 0.5333 every pass; 0 failed. **Reading: "the fix makes MMLU repeatable"** |
| M9-S67 SM8650 | D_a LS_a LS_b D_b | share 0.002 / 0.0018 / 0.0053 / 0.000; reply text varying 10 / 6 / 5 / 8 of 20 (records vary in 20 / 20); odd 74 / 72 / 54 / 69; failed 0. **The per-layer sync in llama-server does not remove it** (as on the SM8750) |

## Verification
| step | result |
|---|---|
| ran the scorers | `bench.nd_probs analyse` (share), `bench.nd_tune.odd_calls`, `bench.nd_diag score --reading`, on the raw jsonl; first 2 calls set aside |
| self-tests | scorers' own suites unchanged (`tests/test_nd_diag.py` 7, `tests/test_nd_evalcb.py` 17; not re-run for this report) |
| independent re-derivation | #54: changed recounted from the first ranked line of each raw reply: 3 / 1 = scorer 3 / 1 (0 % diff). #62: differing questions recounted from the first character of each raw reply: 1 / 0 / 0 / 0 = driver. M9-S67 and #59: prompts varying recounted from distinct raw reply strings = scorer counts |
| mutation check | not repeated (scorers unchanged since their mutation checks) |

## What I could not verify
#45's numbers beyond the driver's reading line (not re-scored here). M9-S67's "records vary in 20 / 20" is the driver's measure; reply text varies in fewer prompts.
