# M9-S108 (perplexity: NPU default vs fix vs CPU) — report, filled per cell

## Phone cell (SM8550 / v73, Llama 3.2 1B) — DONE 21 Nov 00:05–00:59
**Registered reading 2, "the race does not move perplexity"** on this cell: all four NPU runs (default 4 threads ×2, fix 1 thread ×2)
print the **same per-chunk sequence** (sha of the 100 running values 77744e05…), final PPL **17.6165**; board CPU 17.6574 (+0.23 %
over the NPU). Validity met: F_a = F_b; C finite; `offloaded 17/17 layers`, HTP0 buffer 788 MiB, `hwinfo: threads 4` (D) / 1 (F).
Matches the guess (v73 + 1B rarely races; M9-S96, M9-S97). Note 1: `llama-perplexity` pushed to the phone (sha eb5a8838…, libs equal
to the SM8750 stock package).

| run | NPU threads | PPL | chunk sequence | non-finite | cpu °C after |
|---|---|---|---|---|---|
| D_a | 4 | 17.6165 | 77744e05 | 0 | 49.3 |
| F_a | 1 | 17.6165 | 77744e05 | 0 | 49.7 |
| C (CPU, 6 thr) | – | 17.6574 | 8079f7dd | 0 | 58.9 |
| F_b | 1 | 17.6165 | 77744e05 | 0 | 47.9 |
| D_b | 4 | 17.6165 | 77744e05 | 0 | 48.3 |

## Mac cell (M5, host build 99b95488c) — DONE 21 Nov 00:53–01:25 (note 2; note 3: first start ran nothing, flag bug)
**Reading "repeatable"**: each pair (a, b) prints the same per-chunk sequence (hashes below, recomputed from the raw logs).

| model | Metal PPL | Mac CPU PPL | Metal a = b | CPU a = b |
|---|---|---|---|---|
| 3B | 11.8378 | 11.8389 | yes (83a0ce74) | yes (d03cba93) |
| 1B | 17.6267 | 17.6505 | yes (15d9cbff) | yes (efa9ab7c) |

1B reference values: Mac Metal 17.6267, Mac CPU 17.6505, phone NPU 17.6165, phone CPU 17.6574 (all within 0.23 %).

## SM8750 cell (3B, 1B) — queued after M9-S105. SM8650 cell (Phi-3.5, 3B) — S's addendum.

## Verification (phone cell)
| step | result |
|---|---|
| ran the module | `results/nd/run_m9_s108.sh sm8550` to "M9-S108 done (sm8550)" (00:59:24) |
| self-tests | `tests/test_nd_probs.py` + `tests/test_board_env.py` 28 passed (20 Nov 20:2x); the driver's parser checked on a sample with a nan chunk (22:2x) |
| independent re-derivation | per-chunk sequences hashed from the raw logs (not the driver's final-PPL parse): four NPU runs identical, CPU different; the final value [100] equals the driver's PPL in every run |
| mutation check | none new (no new code in `bench/`; the driver's identity check is a string compare, shown to report DIFFER on the failed Mac start) |

## Disagreements recorded, not resolved
- NPU (17.6165) is 0.23 % **below** the CPU (17.6574) here; Cai et al. report the NPU 10–42 % above the CPU on other chips / builds.
  Different builds and models; not reconciled.

## What I could not verify
- Phone background services; phone temperature zones named differently from the kits. Laptop times.
