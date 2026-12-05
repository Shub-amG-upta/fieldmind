# nd module 9, amendment M9-43 / tile-level probe of the threaded HMX-output copy, v79: report

## Status
DONE. Amendment M9-43 (`reports/nd/m9_cause_prereg.md`, fixed about 16:20 on 16 Nov, before any run).
- **When:** 2026-11-16, 18:59–20:29 laptop time. **Board:** SM8750 `1d9c8f40`; builds `pin-probe` `5b0004f4b` and
  control `pin-probectl` `797fa6e27`, both on 99b95488c.
- **Reading: 5, "mixed".** The probe found **0 wrong copies in both 6-thread arms** (793,810 chunks checked in each).
  P6_a was repeatable (share 1.000); P6_b was repeatable for 80 calls, then **every call of its 5th pass differed** from
  the earlier passes (share 0.011, 20 / 20 prompts varying). Neither reading 3 (share < 0.95 in both) nor reading 4
  (share ≥ 0.99 in both) holds. Expected 1 or 4: **not met.**

Synthetic prompts (M9-21's 20 agent prompts). Data: `results/nd/m9_probe_sm8750/`.

## Results
Llama 3.2 3B Q4_0, NPU lane, first 2 calls set aside for the share. Validity: every arm has `nd-probe-total` lines with
checked > 0, and `hwinfo` matches the arm (6/6/6, 3 for P3): **pass, 4 / 4. CTL passed** (every checked chunk flagged).

| arm | build, threads | calls | chunks checked | chunks differing | stale / other / no shadow | share | prompts varying | failed | median call | chip °C (NPU) |
|---|---|---|---|---|---|---|---|---|---|---|
| CTL | probectl, 6 | 20 | 158,762 | **158,762** | 0 / 109,897 / 48,865 | – (1 rep) | – | 0 | 9.9 s | 34.3 → 53.2 |
| P6_a | probe, 6 | 100 | 793,810 | **0** | 0 / 0 / 0 | **1.000** | 0 | 0 | 9.9 s | 31.6 → 57.9 |
| P3 | probe, 3 | 100 | 793,810 | 0 | 0 / 0 / 0 | 1.000 | 0 | 0 | 10.1 s | 32.0 → 55.2 |
| P6_b | probe, 6 | 100 | 793,810 | **0** | 0 / 0 / 0 | **0.011** | **20** | 0 | 10.0 s | 31.6 → 57.1 |

**P6_b's calls, in order** (`.` = same token record as the prompt's first call, `x` = different):
`................................................................................xxxxxxxxxxxxxxxxxxxx`.
Calls 1–80 (passes 1–4) were identical; all 20 calls of pass 5 (from call 81) differ. A lasting shift, like M9-33's
UB1_b (one late shift at call 82). 4 of the 20 prompts' reply text changed; the rest differ in probabilities only.
The probe counters kept counting through pass 5 (793,810 = 5 × 158,762) with 0 differing.

**CTL's classes:** the control flips one bit after the copy. "Other" (109,897) and "no shadow" (48,865) are what it should
give; 0 "stale" is also right, since a flipped value is not the buffer's earlier contents. Thread mask 0x1, because the
flipped element is always in thread 0's slice.

## Reading (as registered)
- P3 (negative control): 0 differing, share 1.000, as expected.
- P6_a and P6_b: 0 differing elements in both, so readings 1 and 2 do not apply. P6_a's share 1.000 and P6_b's 0.011
  satisfy neither 3 nor 4. **Reading 5, "mixed".**
- **Expected:** 1 or 4. Not met.

## What it means, in plain words
1. **The probe works**: the control showed it catches a single flipped bit in every copy.
2. **Every one of the 1.6 million copies checked at 6 threads was faithful**: what the HVX threads wrote matched a
   single-thread re-copy of the same VTCM data, done right after the copy returned.
3. **The probe changes the timing a lot.** A call takes about 10 s instead of about 2.4 s (M9-42), the chip stayed near
   57 °C instead of 85 °C, and P6_a did not vary at all, where the plain build varies on most prompts.
4. **Yet P6_b still varied in its last pass, and the copies in that pass were still faithful.** The registered limit
   applies: the check runs after the copy returns, so a value that was wrong while being copied but right by the time of
   the re-copy is not seen, and neither is a difference already in VTCM (HMX's inputs or HMX itself), nor one in
   another output path. So this does **not** show that the copy is innocent, and it does not show stale data either.
5. **The mechanism stays open.** The narrower wording holds: the variation comes from a timing-sensitive step around
   HMX's output when several HVX threads handle it; location, trigger and fixes known; mechanism open.

## Post hoc, labelled
- The probe's 4× slowdown is in the same direction as the wait build (extra time around the copy lowers the rate), and
  P6_a reached 1.000, but P6_b broke anyway after 80 calls. Two 6-thread arms are not enough to give a rate.
- P6_b's shift lasted to the end of the arm; whether it would have reverted is not known (no pass 6).

## Verification
| step | result |
|---|---|
| ran it | 4 arms, 320 calls, 0 failed; both builds pushed by sha256 (26 / 26 files) and `--version` |
| self-tests | `bench.nd_probs` / `bench.nd_tune` unchanged (`tests/test_nd_tune.py` 11 pass at `de1289f`); the probe's own test is CTL (pass) |
| independent re-derivation | (a) prompts varying recounted by comparing the JSON token records as strings, not `record_hash`: CTL 0, P6_a 0, P3 0, P6_b 20, the same as the driver (difference 0). (b) chunks checked: one pass of 20 prompts (CTL) gives 158,762, and five passes give 793,810 = 5 × 158,762 exactly in P6_a, P3 and P6_b, so every pass was checked, pass 5 of P6_b included |
| mutation check | the positive control is the mutation: one flipped bit per copied chunk (`797fa6e27`); the probe counted 158,762 / 158,762. The driver would have stopped before any P arm otherwise |

## Disagreements recorded, not resolved
- **Expected 1 or 4; got 5.** Recorded; not re-read.
- **P6_a 1.000 against P6_b 0.011**, same build and threads, both cooled to ≤ 36 °C. Not explained.
- **Output varies while every checked copy is faithful (P6_b, pass 5).** Within the probe's limits this points away
  from the copy writing wrong values after the fact. It is not shown, and no cause is claimed.

## Blocked / needs a decision
- **#22 (SM8650 twin) was conditional on #21 "reading cleanly".** Reading 5 is not clean. Conservative default: #22 is
  not started. G + S decide whether a v75 twin is still worth running (the builds already hold `libggml-htp-v75.so`, so
  it needs only a zip).
- **Next probe design, if any** (not registered): check VTCM itself across calls (HMX output before the copy), or re-check
  later rather than right after the copy returns. Either needs a new amendment.

## What I could not verify
- Which ops and tiles changed in P6_b's pass 5: the probe compares copy against VTCM, not call against call.
- Whether the probe's timing or the board state (heat stayed low) caused P6_a's full repeatability.
- Anything about the scattered and other HMX output paths (not probed).

## Post hoc note (2026-11-19, S's request, Shubham said yes; reading unchanged)
P6_b's pass-5 shift (calls 78–81) fell at the board's midnight (≈ 20:26–20:27 laptop time), when the date the chat template
inserts changed. The probe build was repeatable in both sessions before it, so "output varies while every copy is
faithful" does not hold; the 0-wrong-copies result stands. Evidence: `reports/nd/review_recheck_2026-11-19.md` §2,
`reports/nd/leads_2026-11-19.md`.
