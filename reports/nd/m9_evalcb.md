# M9-S61 (#49): where do two runs first split? A sync only between layers — both chips — report

## Status
DONE on both chips. Amendment M9-S61 (`reports/nd/m9_cause_prereg.md`, fixed by commit before any run). SM8750: G ran,
2026-11-17 22:19–23:26; SM8650: S ran, 23:47–00:38. **SM8750: reading 1, "a per-layer sync removes it". SM8650: reading
3, "partial"** (1 prompt in one pass).

## Result
`llama-eval-callback` (prompt pass only), the 10 rendered agent prompts (665–738 tokens) × 5 runs per arm, a fresh process
per run. Patched tool (G, `pin-s49cb` `b95c91b20`): sync only after each layer output, a 64-bit hash of every `l_out` and
the output. Stock tool (pinned): sync after every node, float sums only.

| arm | tool, threads | SM8750 prompts varying (of 10) | SM8650 prompts varying (of 10) |
|---|---|---|---|
| P_a | patched, default (6 / 4) | **0** | **1** (prompt 2: one run of 5, first at `l_out-3`) |
| S | stock, default | 1 (first at layer 0; sums only) | 0 (sums only) |
| PS | patched, safe (3 / 1) | 0 | 0 |
| P_b | patched, default | **0** | **0** |

Every run valid: thread count as set, 29/29 layers, input tokens equal to the prompt file, 58 hash lines per patched run
(28 layers × 2 micro-batches + 2 outputs).
- **Why it is meaningful:** without syncs the prompt pass varies at the default: the first generated token's logprob
  differs across repeats in 18 / 19 of 20 prompts on v79 (M9-S59 D_a / D_b) and 20 / 20 on v75 (M9-S62 D_a / D_b); 0 at
  3 threads.
- **Readings:** SM8750 P_a 0, P_b 0, control 0 → **1**. SM8650 P_a 1, P_b 0, control 0 → **3 "partial"**.
- **Where it starts when it does (SM8650 prompt 2, run 3):** `l_out-2` equal in all 5 runs, `l_out-3` different, and the
  output with it: the split begins inside layer 3 (micro-batch 1), not in layer 0.

## In plain words
Making the NPU finish each layer before the next one starts removes almost all of the run-to-run variation in the prompt
pass: all of it on the 8 Elite, all but one run in 100 on the 8 Gen 3. This is the first fix candidate that keeps every
thread and changes only synchronisation. Its cost in a normal server (not the debugging tool) is not measured yet; that
is the next step for #57 and for a possible llama.cpp fix.

## Verification
| step | result |
|---|---|
| ran the module | `bench.nd_evalcb analyse --s61` on both directories (S re-scored G's SM8750 rows) |
| self-tests | `tests/test_nd_evalcb.py` 17 passed; mutations caught when written |
| independent re-derivation | prompts whose last `result_output` hash differs across the 5 runs, counted with `grep`/`sort -u` in the shell: SM8750 P_a 0, P_b 0; SM8650 P_a 1, P_b 0 — equal to the tool; prompt 2 checked by hand (only run 3 differs, from `l_out-3`) |
| validity | as above; the prompt-pass variation without syncs checked on both chips |

## Disagreements recorded, not resolved
- The stock tool (a sync after every node) still varied on 1 of 10 prompts on the SM8750, first at layer 0, and the SM8750
  PS arm took 24 min against 2 min for P_a. Both unexplained (stock compares float sums only).
- v75 keeps a residue a per-layer sync does not remove (1 run in 100), as v75 also kept more in M9-S62.

## What I could not verify
- The prompt pass only (no generation); 10 prompts; one model. A sync's cost and effect inside `llama-server` during
  generation are not measured.
