# M9-S88 (1.1 / 1.2, v75): reading-pass HVX thread cap (`pin-readcap`, cap 1), SM8650 — report

## Status
DONE (SM8650 half; the SM8750 half is G's, after his breadth items). Registered reading **1, "the reading-pass cap fixes
it, faster than the full cap"**:
- **The cap.** Every op of a reading-pass graph (any matmul of ≥ 5 rows) is capped at 1 HVX thread; writing keeps the
  session's 4.
- **C (the cap): 0 / 20 prompts vary in both passes** (share 1.000 / 1.000).
- **D (default): 20 / 20 vary** (share 0.0034 / 0.0078).
- **T (1 thread everywhere): 0 / 0 vary.**
- **Speed:** C's median call is 3.324 / 3.311 s, against T's 5.996 / 5.954 s.
- **Compared with M9-S85.** On this chip this cap is **slower than the HMX-only cap** that M9-S85 tested (1.11× vs 1.06×
  of the default). Capping the HMX phase alone is enough on v75 and is cheaper. The open question this build was made for
  is v79, where the HMX-only cap failed (M9-S83). That half runs on G's board.

Run 19 Nov 09:07–10:45, laptop time. Arms ran palindromic: D_a C_a T_a T_b C_b D_b, 20 agent prompts × 5, date not
pinned. All arms are on one board date: board midnight is ≈ 20:50 laptop time.

## Results (Llama 3.2 3B Q4_0, NPU lane, 20 prompts × 5, first 2 calls set aside for varying / odd)

| arm | build | HVX threads (reading / writing) | share bit-identical | prompts varying | odd calls | null log-probs | prompt ms / token | reading tok / s | writing tok / s | median call s | cpu °C before / after |
|---|---|---|---|---|---|---|---|---|---|---|---|
| D_a | pinned 99b95488c | 4 / 4 | 0.0034 | 20 | 69 | 0 | 1.125 | 890.5 | 13.63 | 3.027 | 35.1 / 65.5 |
| C_a | pin-readcap 14a6d2363 | **1** / 4 | **1.0000** | **0** | 0 | 0 | 1.68 | 595.1 | 13.75 | 3.324 | 29.4 / 62.8 |
| T_a | pinned | 1 / 1 | 1.0000 | 0 | 0 | 0 | 1.86 | 537.3 | 6.35 | 5.996 | 30.5 / 52.3 |
| T_b | pinned | 1 / 1 | 1.0000 | 0 | 0 | 0 | 1.86 | 536.8 | 6.38 | 5.954 | 29.8 / 52.3 |
| C_b | pin-readcap | **1** / 4 | **1.0000** | **0** | 0 | 0 | 1.68 | 596.6 | 13.75 | 3.311 | 30.1 / 63.2 |
| D_b | pinned | 4 / 4 | 0.0078 | 20 | 63 | 0 | 1.08 | 927.9 | 13.67 | 2.957 | 29.8 / 63.2 |

- **Cost.** Median calls, as fractions of the default (2.992 s):

  | cap | median call | × default | source |
  |---|---|---|---|
  | reading-pass cap (C) | 3.318 s | **1.11×** | this run |
  | 1 thread everywhere (T) | 5.975 s | **2.00×** | this run |
  | HMX-only cap | – | 1.06× | M9-S85, same prompts and board |

- **Reading speed** (median tok / s):

  | arm | reading tok / s | source |
  |---|---|---|
  | default (D) | 909 | this run |
  | HMX-only cap | 720 | M9-S85 |
  | reading-pass cap (C) | 596 | this run |
  | 1 thread everywhere (T) | 537 | this run |

  So the HMX matmuls are most of the cost of a thread cap on v75. Capping the other reading ops as well costs about
  another 17 % of reading speed and buys nothing on this chip.
- **Writing:** C keeps the default's 13.75 tok / s (T 6.4), as built.
- **Lane-log check.** Both C lane logs print "nd readcap: reading-pass graphs use 1 HVX threads (session 4, ND_READ_NHVX=1)";
  D and T print none of these lines.
- **False driver flag, as in M9-S85.** The driver's "thread count not 4 … not valid" lines on T_a and T_b are wrong: T is
  meant to run at 1 thread, and `hwinfo` shows 1. The registered validity rule is "default threads in every arm" for D and
  C; both hold at 4.
- **"@":** no null log-prob and no failed call in any arm.

## Verification
| step | result |
|---|---|
| ran the module | `results/nd/run_m9_s88.sh sm8650 if-ready` (via `chain_sm8650.sh`) ran all six arms to "M9-S88 done (sm8650)" at 10:45:30 |
| self-tests | `tests/test_board_env.py`, `tests/test_nd_probs.py` and `tests/test_nd_tune.py`: 32 passed (19 Nov ≈ 10:52) |
| independent re-derivation | Prompts varying, recounted from raw rows: each call as the tuple of (token id, IEEE-754 bytes of the log-prob), with the first 2 calls per prompt set aside. Result: D_a 20, C_a 0, T_a 0, T_b 0, C_b 0, D_b 20, matching the driver (relative difference 0). |
| mutation check | On a scratch copy of `bench/board.py`, the `ND_READ_NHVX` whitelist was widened from `[1-8]` to `.*`. `test_read_cap_env_allowed_only_as_a_small_integer` FAILED. The real file was not touched. |

## Validity (registered)
- C's lane logs show the cap.
- D and C run at 4 threads (`hwinfo`).
- D varies in both passes (0.0034 / 0.0078 < 0.95).

Validity passes.

## Direction checks
| claim | expected | measured | OK/FAIL |
|---|---|---|---|
| reading-pass cap removes the race on v75 | repeatable | 0 / 0 varying | OK |
| C's writing matches D's | ≈ D | 13.75 vs 13.63–13.67 | OK |
| C's reading matches T's (the registration's "if the cap acts as built") | ≈ T (537) | 596 | **not equal**: C reads 11 % faster than T |
| C faster than T | C < T | 3.32 vs 5.98 s | OK |

## Constants introduced
None. The cap value 1 is the SM8650's established safe count (M9-S39).

## Numbers that changed
None registered. New beside M9-S85: on v75 the reading-pass cap costs 1.11× and the HMX-only cap 1.06×, against 2.00× for
the full fix.

## Disagreements recorded, not resolved
- **C's reading speed is not T's** (596 vs 537 tok / s), although the registration expected it to match "if the cap acts
  as built". The build note names ops the NPU runs with its full pool regardless of the host (`act-ops`, `cpy-ops`). These
  would keep 4 threads in C, which fits C being faster than T. That is not verified: no NPU-side trace shows per-op thread
  counts. Recorded as unexplained.
- **The run does not test what the build was made for.** The build was made for v79, where the HMX-only cap fails. On v75
  both caps fix the race, so this half shows only that the reading cap works and costs more than needed here.

## Blocked / needs a decision
None. The SM8750 half (cap 3) is in G's queue (package AirDropped 19 Nov; G's suggested order puts it after M9-S89 and
M9-S90).

## What I could not verify
- Which ops actually ran at 1 thread in C. This comes from reading the code; no device-side trace was taken.
- The laptop's state during C_b: S's laptop-side M9-S91 server was running and the laptop was swapping (10:13–10:40,
  `m9_cause_prereg.md` run note). The board's work does not depend on the laptop beyond HTTP, and C_b's median (3.311 s)
  equals C_a's (3.324 s), but the client-side latency of C_b was measured on a loaded laptop.
