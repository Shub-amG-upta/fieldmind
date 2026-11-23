# Raw-data review, 23 Nov evening (post hoc, laptop only) — report

## Status
PARTIAL. Post hoc analyses of existing raw data (no board calls), looking for patterns no single report tested. Every result here is
**post hoc** and is a lead, not a registered reading. Scripts in `reports/nd/rawdata_review_2026-11-23/` (`scan.py`, `percall.py`,
`onset.py`, `inblock.py`, `tempcurve2.py`). Synthetic plant data not involved; no energy figures.

Data: every row file of ≥ 40 calls in the laptop worktrees (822 arm files, 263 with only some prompts varying), G's SM8750 rows on
`nd-paper` (M9-S125, S136, S138, S145, S147), and the first pass of M9-S165 (running).

## 1. Onset: a fresh server on a cool chip starts mostly race-free, then the race switches on within ~20–60 calls
Calls equal to the fix's race-free answer (reference: M9-S152 C arms on v75; each run's own C arms on v79), per block of 20 calls:

| run / arm (all start cooled, fresh server) | calls 1–20 | 21–40 | 41–60 | 61–80 | 81–100 |
|---|---|---|---|---|---|
| v75 M9-S165 D_a | 15 | 1 | 0 | 0 | 0 |
| v75 M9-S152 D_a / D_b | 16 / 19 | 0 / 8 | 0 / 2 | 0 / 1 | 2 / 0 |
| v75 M9-S152 W_a / W_b (once-only) | 18 / 20 | 6 / 13 | 3 / 4 | 1 / 0 | 0 / 1 |
| v75 M9-S165 ACT_a / UNL_a | 19 / 18 | 9 / 8 | 3 / 0 | 0 / 0 | 2 / 0 |
| v79 M9-S136 D_a / D_b | 15 / 15 | 7 / 8 | 8 / 9 | 5 / 5 | 8 / 7 |
| v79 M9-S138 D_a / D_b | 15 / 16 | 8 / 10 | 6 / 5 | 5 / 8 | 2 / 4 |

**In plain words:** the first ~20 calls of a session give the race-free answer 75–100 % of the time on both chips; by calls 40–60 almost
none do on v75 and a quarter to a half on v79. **Consequences:** (a) a short test on a cool phone sees almost nothing — this is why the
effect is easy to miss and why reports must state warm-up; (b) M9-S162's canary switched at its 2nd / 3rd check, exactly at this onset;
(c) "cool chip varies too" in the abstract holds (~20 % at the start), but the main effect comes after warm-up.

## 2. The randomised heat tests diluted their own contrast
Odd share (M9-S125 measure) by position inside the 12-call blocks:

| run | C calls 1–4 | H calls 1–4 | one-sided Fisher (post hoc) | C calls 5–12 | H calls 5–12 |
|---|---|---|---|---|---|
| M9-S125 v79 | 31 / 60 = 0.52 | 49 / 58 = 0.84 | p = 0.00012 | 0.84 | 0.85 |
| M9-S130 v75 | 27 / 57 = 0.47 | 48 / 58 = 0.83 | p = 0.00006 | 1.00 | 0.93 |
| M9-S150 v75 | 38 / 60 = 0.63 | 52 / 58 = 0.90 | p = 0.00067 | 1.00 | 0.93 |

ST-1's long prompts heat a "cool" block past the onset within ~4 calls, so 2/3 of every C block is really hot. The registered whole-block
test (M9-S150: p = 0.116, "no heat effect") measured a diluted contrast. Per call, against the CPU temperature at the call (reconstructed
from block start times, latencies and the 30-s temperature log; 355–358 of 360 calls matched): odds × 1.9 (v79), × 2.8 and × 2.4 (v75)
per 10 °C, in line with M9-S103 (× 2 per 13 °C). **Action taken:** M9-S167 (not started) gained a pre-registered secondary on the first 4
calls of each block (prereg "M9-S167 note 1"); its primary is unchanged.
**Independent recount:** M9-S130 first-4 counts recomputed with an own modal per prompt (no `nd_s125_129` code): C 27 / 57, H 48 / 58 —
equal to the scorer-based numbers (relative difference 0).

## 3. Waits buy a timing margin that heat eats (v75 wait sweep, M9-S42, 17 Nov)
Calls differing from the prompt's first call, by fifth of each 100-call arm (passes A / B):

| wait | fifth 1 | 2 | 3 | 4 | 5 |
|---|---|---|---|---|---|
| 30 µs | 0 / 0 | 9 / 3 | 7 / 11 | 14 / 15 | 16 / 20 |
| 40 µs | 0 / 0 | 2 / 1 | 3 / 6 | 5 / 10 | 16 / 10 |
| 50 µs | 0 / 0 | 1 / 0 | 3 / 4 | 5 / 8 | 9 / 10 |
| 60 µs | 0 / 0 | 0 / 0 | 3 / 2 | 5 / 5 | 5 / 6 |
| 80, 100 µs | 0 | 0 | 0 | 0 | 0 |

The shorter the wait, the earlier the race appears as the chip warms. A logistic in call index and wait fits the warm-up
(logit P = 0.50 + 4.72·call/100 − 9.62·wait/100; leave-one-wait-out predictions 88 vs 95, 68 vs 53, 36 vs 40, 13 vs 26, 5 vs 0, 0.5 vs 0
drift calls) but **fails when extrapolated in call count**: it predicts 100 µs failing by call 300, yet M9-S55 ran 100 µs for 300 calls on
v75 with 0 / 596 odd. So the variable is **temperature**, which rises during warm-up and then plateaus, not call count. The same reading
explains the chips' difference: on v79, which runs hotter, 100 µs failed only after call 100 (M9-44, 71 / 596). **Model to register:**
P(odd) = σ(a + b·T − c·wait), with temperature logged per call.

## 4. M9-S165 first pass (running; a hint, not its reading)
Prompts varying (of 20): D 20, **OUT 0, DMA 1, DEQ 3, HMW 4**, ACT 20, UNL 20. Every 100 µs wait inside the per-chunk loop removes most
of it; the one wait outside the loop (activation, once per row block) and the HMX release (a few µs at most) do nothing. With §3 this
points to a **timing margin inside the pipelined chunk loop**, not a single missing barrier, and suggests a test: force the synchronous
loop (no HMX/HVX overlap) at full threads.

## 5. Smaller observations
- 96–99 % of changed calls differ at the first generated token (both chips): the divergence is in the prompt pass (as known).
- Per-prompt vulnerability across 44 / 41 partial arms: the longest prompt (815 tokens) is among the most vulnerable on both chips, but
  length explains little (Spearman 0.29 on both chips); prompts 0–2 are the least vulnerable on both chips (partly because the first 2
  calls of a session, prompts 0 and 1, are set aside).
- M9-S164 void: its heat phase ran 1 of 12 passes and peaked ~57 °C (< 65.5 °C), so no hot run started hot.

## Verification
| step | result |
|---|---|
| ran the analyses | outputs above (scripts in the folder) |
| self-tests | none (post hoc scripts); the M9-S167 secondary has a test (4 passed) |
| independent re-derivation | M9-S130 first-4 contrast recounted with own code: 27 / 57 vs 48 / 58, identical |
| mutation check | M9-S167 secondary: counting the whole block instead of the first 4 calls fails the new test |

## Disagreements recorded, not resolved
- §3's model in call count contradicts M9-S55 (0 / 596 at 100 µs over 300 calls); recorded as evidence that temperature, not call count,
  is the variable; not tested with per-call temperature.
- §1 reference on v75 comes from M9-S152's C arms (pin-wqonce build); the fix's answer equals the default's race-free answer bit for bit
  (11.21), so the build difference should not matter, but it is a different build.

## What I could not verify
- Per-call temperature was reconstructed from 30-s samples, not measured per call.
- §1 and §3 use different measures of "changed" (equal to the fix vs differs from the first call) because the 17 Nov sweep predates the
  date pin and has no matching fix reference.
