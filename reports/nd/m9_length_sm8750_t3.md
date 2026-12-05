# nd module 9, amendment M9-S45a (#25) / prompt length on the SM8750 at 3 threads (chip at equal threads): report

## Status
DONE (S45a). Amendment M9-S45 (`reports/nd/m9_cause_prereg.md`, fixed `32f74d6` before any run). Driver
`results/nd/run_m9_s45.sh sm8750 3`, run by G unchanged; scored by S. S45b (SM8650, 2 threads) is queued on the SM8650.
- **When:** 2026-11-16, 22:52–23:24 laptop time. **Board:** SM8750 `1d9c8f40`, pinned 99b95488c, 3 HVX threads.
- **Reading (registered analysis): "incomplete"**: the share is 1.000 at every length in both passes, so τ(length, share)
  is undefined (no spread).

Text prompts only (6 FaultExplainer TEP sources cut to 12 lengths, 50–2,500 tokens). Data: `results/nd/length_sm8750_t3/`.

## Validity
| check | result |
|---|---|
| lane logs | `hwinfo: threads 3, hvx 3`, 29/29 layers offloaded, both passes |
| calls | 360 + 360, all ok; 0 failed; 0 "@" replies |

## Results
| tokens | 50 | 75 | 110 | 160 | 230 | 330 | 480 | 700 | 1000 | 1400 | 1900 | 2500 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| share LA / LB | 1 / 1 | 1 / 1 | 1 / 1 | 1 / 1 | 1 / 1 | 1 / 1 | 1 / 1 | 1 / 1 | 1 / 1 | 1 / 1 | 1 / 1 | 1 / 1 |
| sources varying (of 6) | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |

## Reading and the registered comparison
- **Registered analysis: "incomplete"** (no spread, τ undefined). Not one of the four readings.
- **Registered comparison:** "if S45a reads 'less repeatable' like M9-S38, the length effect follows the thread count;
  if 'no trend' like M9-S38b, it follows the chip; anything else is described, not interpreted." **S45a is neither,**
  so it is described only:

| 3 HVX threads | short prompts (≤ 110 tokens) | long prompts (≥ 700 tokens) |
|---|---|---|
| SM8650 (M9-S38) | identical | **vary in every source** |
| SM8750 (M9-S45a) | identical | **identical** |

At the same thread count, the SM8650 varies on long prompts and the SM8750 does not vary at any length up to 2,500 tokens.

## What it means, in plain words
1. **On the SM8750, 3 threads is repeatable even for 2,500-token prompts.** That extends M9-8 (3 threads repeatable on
   ~700-token agent prompts) to long prompts, and supports 3 threads as that chip's fix.
2. **At equal threads the chips differ:** the long-prompt variation seen on the SM8650 at 3 threads does not appear on the
   SM8750 at 3 threads. The length test cannot say more on the SM8750 at this setting, because nothing varies.
3. **Whether the length effect on the SM8650 holds at other thread counts** is what S45b (2 threads) will show.

## Verification
| step | result |
|---|---|
| ran it | 2 passes × 360 calls, 0 failed (G); analysed by S from the pushed rows |
| self-tests | `tests/test_nd_length_sweep.py` unchanged (6 pass; its test "constant share: no tau → incomplete" covers this case) |
| independent re-derivation | sources varying per length counted by comparing token records as JSON strings: 0 at every length in both passes, matching share 1.000 everywhere |
| mutation check | not applicable (no new code) |

## Disagreements recorded, not resolved
- **Correction recorded 2026-11-17 (after the run; found while preparing M9-S52):** the 6 FaultExplainer TEP sources share their first 2,196 tokens (the process description; they differ only in the fault data at the end). So at every length from 50 to 1,900 tokens the 6 "sources" are **one prompt**, asked in 6 interleaved groups of 5 calls; only the 2,500-token cells are 6 different prompts. The measurements stand (each cell is still 5 repeated calls of a prompt), but "sources varying (of 6)" at ≤ 1,900 tokens counts groups of the same prompt, not different prompts, and the length result rests on one prompt per length from one prompt family. Not re-scored; the registration is unchanged. Checked by comparing the token ids of the 6 sources (first difference at index 2,197 for every pair with source 0) and by the source file (8,844 shared leading characters of ~10,330).

## Blocked / needs a decision
- None.

## What I could not verify
- Whether the length effect holds on prompts that differ from their first token (one prompt family here).
- Whether a longer session, or 4 threads, would show a length effect on the SM8750 (not registered).
