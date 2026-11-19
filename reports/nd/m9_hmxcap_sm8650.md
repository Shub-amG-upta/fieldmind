# M9-S85 (1.2, v75): HMX-only HVX thread cap (`pin-hmxcap`, cap 1), SM8650 — report

## Status
DONE. Registered reading **1, "fixes it, faster than 1 thread"**:
- With HMX matmuls (and their output copy) capped at 1 HVX thread and every other op at the default 4, **0 / 20 prompts
  vary in both C passes** (share 1.000 / 1.000).
- The default varies on 20 / 20 prompts (share 0.0019 / 0.0018).
- 1 thread everywhere (the current fix) gives 0 / 0.
- C's median call is 3.149 / 3.157 s against T's 5.990 / 5.939 s, so C is faster in both passes.
- On the SM8650 the race needs only the HMX phase's threads. This is **the opposite of the SM8750** (M9-S83, reading 3,
  18 / 20 varying at cap 3).

Run 19 Nov 06:07–09:04, laptop time. Arms ran palindromic: D_a C_a T_a T_b C_b D_b, 20 agent prompts × 5. T_a and T_b are
1.5 h apart: the laptop battery ran out at 06:59 and the laptop slept until 08:20 (TASKS). Every arm runs its own cooling
step first, so the gap changes nothing in the procedure.

## Results (Llama 3.2 3B Q4_0, NPU lane, 20 prompts × 5, first 2 calls set aside for varying / odd)

| arm | build | HVX threads (HMX / rest) | share bit-identical | prompts varying | odd calls | failed | prompt pass ms / token (median) | reading tok / s (median) | writing tok / s (median) | median call s | cpu °C before / after |
|---|---|---|---|---|---|---|---|---|---|---|---|
| D_a | pinned 99b95488c | 4 / 4 | 0.0019 | 20 | 59 | 0 | 1.09 | 919.5 | 13.66 | 2.983 | 30.1 / 64.3 |
| C_a | pin-hmxcap 29fde96d6 | **1** / 4 | **1.0000** | **0** | 0 | 0 | 1.39 | 720.7 | 13.68 | 3.149 | 29.8 / 64.7 |
| T_a | pinned | 1 / 1 | 1.0000 | 0 | 0 | 0 | 1.86 | 536.7 | 6.39 | 5.990 | 30.2 / 51.9 |
| T_b | pinned | 1 / 1 | 1.0000 | 0 | 0 | 0 | 1.86 | 537.1 | 6.41 | 5.939 | 27.8 / 51.5 |
| C_b | pin-hmxcap | **1** / 4 | **1.0000** | **0** | 0 | 0 | 1.39 | 719.6 | 13.71 | 3.157 | 29.4 / 63.6 |
| D_b | pinned | 4 / 4 | 0.0018 | 20 | 61 | 0 | 1.09 | 919.8 | 13.63 | 2.975 | 29.4 / 65.1 |

- **Cost.** C / D median call = 3.153 / 2.979 = **1.06×**. T / D = 5.965 / 2.979 = **2.00×**.
  - The cap slows only the reading pass, by 22% (720 vs 920 tok / s).
  - Writing is unchanged (13.7 tok / s), where 1 thread everywhere halves it (6.4).
  - The fix's price on v75 falls from 2.0× to 1.06× for these prompts.
- **"@".** No call has a null log-prob, and no grammar rejection appears in any lane log (0 in all six arms). This run is
  silent on "@".
- **Lane-log check.** Both C lane logs print "nd hmxcap: HMX matmuls use 1 HVX threads (session 4, ND_HMX_NHVX=1)". D and
  T print none of these lines. `hwinfo` threads are 4 / 4 / 1 / 1 / 4 / 4, as set.
- **False driver flag.** The driver (from G's template) prints "thread count not 4 … not valid" on the T arms. That flag
  is wrong: T is meant to run at 1 thread (`GGML_HEXAGON_NHVX=1`), and `hwinfo` shows 1. The registered validity rule is
  "D varies", which holds (0.0019 / 0.0018 < 0.95).
- **Date.** All arms ran between 06:07 and 09:04 laptop time. The SM8650's board midnight is about 20:50 laptop time, so
  every arm saw the same board date (no date pin, as registered).

## Verification
| step | result |
|---|---|
| ran the module | `results/nd/run_m9_s85.sh if-ready` (through `chain_sm8650.sh`) ran all six arms to "M9-S85 done" (09:04:15). Per arm: `bench.nd_probs analyse` and `bench.nd_tune.odd_calls` |
| self-tests | `tests/test_board_env.py`, `tests/test_nd_probs.py` and `tests/test_nd_tune.py`: 31 passed (≈ 09:50; time corrected, not read from the clock at the time) |
| independent re-derivation | Prompts varying, recounted from the raw rows: for each call, the tuple of (token id, IEEE-754 bytes of the log-prob), with the first 2 calls of each prompt set aside. Result: D_a 20, C_a 0, T_a 0, T_b 0, C_b 0, D_b 20, matching the driver's counts (relative difference 0). Odd calls by majority vote come out at 38 / 40 for D, against the driver's 59 / 61. That is a different definition (`odd_calls` does not use a majority), so the two are not compared. Both give 0 for C and T. |
| mutation check | On a scratch copy of `bench/board.py`, the `ND_HMX_NHVX` whitelist was widened from `[1-8]` to `.*`. `test_hmx_cap_env_allowed_only_as_a_small_integer` FAILED. The real file was not touched. |

## Validity (registered: as M9-S83)
D varies in both passes. C's lane logs show the cap. T arms run at 1 thread. Validity passes.

## Direction checks
| claim | expected (registered guess "1") | measured | OK/FAIL |
|---|---|---|---|
| HMX-only cap removes the race on v75 | repeatable | 0 / 0 varying, share 1.000 / 1.000 | OK |
| cap keeps writing speed | ≈ D | 13.68 / 13.71 vs 13.66 / 13.63 tok / s | OK |
| cap slows reading less than 1 thread | between D and T | 720 vs 920 (D), 537 (T) tok / s | OK |
| C faster than T | C < T | 3.15 vs 5.96 s | OK |

## Constants introduced
None. The cap value 1 is the SM8650's established safe count (M9-S39).

## Numbers that changed
- **Price of the fix on v75**, for these prompts (≈ 720-token prompts, ≈ 33-token answers): 2.00× → 1.06×. This holds
  only on the SM8650. On the SM8750, M9-S83 shows the HMX-only cap does not fix the race.
- The SM8650 reading pass at 1 thread is 537 tok / s, against 920 at 4 threads. The leads table had "safe threads cost
  reading"; this measures it.

## Disagreements recorded, not resolved
- **v75 and v79 disagree.**
  - On v75, capping only the HMX phase removes every difference (40 / 40 prompt-passes repeatable).
  - On v79 (M9-S83), the same cap leaves 18 / 20 varying.
  - The race is therefore confined to the HMX phase on v75, but not on v79. Or the v79 cap of 3 is too high for the HMX
    phase alone; M9-S83 did not test cap 1 or 2 on v79.
  - Not resolved. M9-S88 (`pin-readcap`, every op of a ≥ 5-row batch capped) runs on both chips and tests the second
    half.
- Only two C passes of 100 calls each. Under the registration, a 300-call follow-up is due after reading 1.

## Blocked / needs a decision
None. The 300-call follow-up (registered as "a 300-call follow-up if it reads 1") is not yet scheduled. On the SM8650 it
would go after M9-S88, M9-S84 and M9-S87, or before them if Shubham chooses.

## What I could not verify
- That the HMX output copy, and not only the HMX matmul, ran at 1 thread. This comes from reading the code
  (`kparams->n_threads` → `htp_ops_context_set_n_threads`), not from an NPU-side trace.
- Whether "@" responds to the cap on v75. No "@" occurred in any arm, so this run is silent on it.
- The battery sleep between T_a and T_b. No arm was running during it, and both T passes match, but the board's state
  after 1.5 h idle was not checked beyond the cooling step.
