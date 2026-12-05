# nd module 9, amendment M9-18 / is the cold-start effect real on the SM8750?: report

## Status
DONE. Amendment M9-18 (`reports/nd/m9_cause_prereg.md`, committed `3e27e60` before any run).
- **When:** 2026-11-14, 12:06–13:10 laptop time.
- **Board:** SM8750 `1d9c8f40`; pinned build 99b95488c.

Synthetic plant data; only model calls run on the board; no energy figures. Data: `results/nd/m9_coldstart_sm8750/`.

## Design
- **Settings:** M9-9 U4F's, the arm where the first two calls of a session were the only ones to vary: Llama 3.2 3B Q4_0,
  NPU lane, `-ub 4 -fa off`, default 6 HVX threads.
- **Sessions:** 5 fresh server sessions, each with `reports/data/nd_m9_first3.json` × 3 passes (9 calls). Cooling
  36.0 °C and ≥ 10 min between sessions.
- **45 calls in all, 0 failed.**

## Results
| session | call 1 (prompt 0, pass 0) | call 2 (prompt 1, pass 0) | distinct sequences per prompt (0 / 1 / 2) |
|---|---|---|---|
| S1 | not an outlier | not an outlier | 1 / 1 / 1 |
| S2 | not an outlier | not an outlier | 1 / 1 / 1 |
| S3 | not an outlier | not an outlier | 1 / 1 / 1 |
| S4 | not an outlier | not an outlier | 1 / 1 / 1 |
| S5 | not an outlier | not an outlier | 1 / 1 / 1 |

## Pre-registered reading
**"Absent":** no outlier in 0 of 5 sessions.
- **Expected:** no prediction was made.

## Independent check (a different route)
Each call's token-id and log-probability sequence was hashed, and all 45 calls were pooled across sessions, then compared
with M9-9 U4F:
- **Across all 5 sessions:** exactly one sequence per prompt. Every call of every session is bit-identical.
- **Against U4F:** that sequence equals U4F's later calls (passes 1–4) for all three prompts. U4F's two outlier calls
  (prompts 0 and 1, pass 0) have sequences seen nowhere in these 45 calls.

## What it means, in plain words
1. **At these settings, a fresh server start gives the normal answer.** In 5 fresh sessions, every call was identical,
   first calls included.
2. **U4F's cold-start outliers did not come back.** They were a one-off in that session, not a property of every server
   start.
3. **So the cold-start effect on the SM8750 is real but rare:** 1 session in 6 at these settings (U4F plus these 5).
   That is an observation, not a rate.
4. **The rule stays:** set aside the first two calls of each session. It costs little, and it guards against a rare
   effect we cannot yet predict.
5. **The SM8650 cases** (M9-12, Qwen3 at 1 thread; m9 B2) are a different chip and model, and are not tested here.

## Verification
| step | result |
|---|---|
| ran it | 5 sessions, 45 calls, 0 failed |
| self-tests | `analysis.py --selftest` 4 pass |
| independent re-derivation | pooled hashes over all 45 calls: 1 sequence per prompt; equal to U4F's later calls; U4F's outliers absent |
| mutation check | not run for this small analysis. The self-test does include a case that must be read as an outlier, and one that must not (later passes disagreeing) |

## Direction checks
None (no directional claim).

## Disagreements recorded, not resolved
- **U4F (M9-9) against these 5 sessions:** outliers in 1 session against 0 in 5. Why U4F's session started differently
  is not known: the session order, the board's state after the earlier arms, or chance.

## Blocked / needs a decision
None.

## What I could not verify
- **The cause of the cold-start outliers,** and how often they happen at other settings or on the SM8650.
