# nd module 2 / which setting moves the NPU jitter: report

## Status
DONE — 8 arms on the board on the night of 2026-11-11/12 (23:47–04:30, laptop time), one change each, as pre-registered in
`reports/nd/m2_settings_prereg.md` (committed before any run; arm A2b added post hoc as Amendment M2-1, before it ran).
All prompts come from synthetic plant data, except GSM8K (public). Only model calls run on the board. No energy figures.
Data: `results/nd/m2_settings/` (`summary.json`, one JSONL per arm, start, temperature and lane log per arm).

## Results
Llama 3.2 3B on the NPU lane, pinned build, board boot 3. "Jitter" = the spread of the chosen token's log-probability across
calls, at positions where every call has produced the same tokens so far (`bench.nd_probs`).

| arm | change | calls | reply pairs differing | identical-prefix positions | bit-identical | jitter median (when non-zero) | p90 | far-off calls |
|---|---|---|---|---|---|---|---|---|
| A0 | baseline (Q4_0, agent prompts, grammar on) | 500 | 195 / 1,000 | 2,749 | 0.11% | 0.01046 | 0.053 | 4 |
| A1 | grammar off | 500 | 345 / 1,000 | 2,803 | 0.25% | 0.01014 | 0.046 | 4 |
| A2 | short prompts (GSM8K, median 349 characters, grammar off) | 500 | 32 / 1,000 | 5,674 | **61.6%** | **0.00038** | 0.010 | 0 |
| A2b | A2 padded to agent length with neutral filler (post hoc) | 500 | 180 / 1,000 | 4,763 | 3.0% | 0.00111 | 0.027 | 0 |
| A3 | 8-bit model (Q8_0, same weights; 197 Q8_0 tensors, 29/29 on HTP0) | 500 | 215 / 1,000 | 2,812 | 0.18% | 0.01128 | 0.062 | 3 |
| A4 cool | first 50 prompts, 2 passes, chip 39.5 then 64.3 °C | 100 | 9 / 50 | 1,549 | 3.0% | 0.00232 | 0.027 | 2 |
| A4 hot | the same, after 3 warm-up passes, chip 70.5 and 71.3 °C | 100 | 8 / 50 | 1,579 | 1.0% | 0.00286 | 0.035 | 2 |
| A0b | baseline again, end of night | 500 | 222 / 1,000 | 2,718 | 0.07% | 0.00973 | 0.055 | 2 |

**Night drift** |A0 − A0b| = 0.00073 (7% of A0), so the rule's threshold is 0.00146 and 20%.

| factor | comparison | jitter median | rule |
|---|---|---|---|
| grammar off | A1 vs A0 | 0.0105 → 0.0101 (−3%) | does not move it |
| short prompts (length and content) | A2 vs A1 | 0.0101 → 0.0004 (−96%) | **moves it** |
| length only | A2b vs A2 | 0.0004 → 0.0011 (+196%) | does not move it (absolute change 0.00074 < 0.00146) |
| 8-bit | A3 vs A0 | 0.0105 → 0.0113 (+8%) | does not move it |
| hot vs cool | A4 hot vs A4 cool | 0.0023 → 0.0029 (+23%) | does not move it |

## What it means, in plain words
1. **Short prompts nearly remove the jitter:** 62% of positions are bit-identical, and the replies hardly differ (32 / 1,000).
2. **Length is part of it.** Padding the same short questions to agent length brings back most of the variation:
   bit-identical positions fall from 62% to 3%, and differing replies rise from 32 to 180. The jitter's size stays far
   below the agent prompts' (0.0011 vs 0.0101), so content (or something correlated with it) matters too. The
   pre-registered reading for A2b is "in between: both".
3. **Neither the grammar nor the 4-bit compression is the source.** The arithmetic wobble is the same with the grammar off
   and with an 8-bit model. The grammar changes how often the wobble flips a reply (195 → 345 pairs without it), not the
   wobble.
4. **Heat made at most a small difference.** That test was weak (see below).

This fits the phone diagnosis (`results/nd/m1c_phone/README.md`): the faulty path there was the multi-token computation,
which grows with prompt length.

## Verification
| step | result |
|---|---|
| ran the module | 8 arms, 3,300 / 3,300 calls ok; `bench.nd_probs analyse` per arm; `summary.json` |
| self-tests | `tests/test_nd_probs.py` 7 passed; board tests 23 passed (after the CANDIDATES addition) |
| independent re-derivation | A0's jitter numbers match the m4 probe of the pinned build on another boot (0.0105 vs 0.0103, 0.11% vs 0.14% bit-identical): a consistency check across days, not a pre-registered comparison |
| mutation check | no new analysis code (the m4 tool, mutation-checked there); the new `bench.board.CANDIDATES` entry was exercised by the A3 start (sha256 refused unless equal) |

## Direction checks (stated before running)
| factor | expected | measured | |
|---|---|---|---|
| grammar off | no change in jitter | −3% | OK |
| hot vs cool | no change | +23%, below the rule's threshold | OK (weak test) |
| shorter prompts | no stated direction | −96% | – |
| 8-bit | no stated direction | +8% | – |

## Constants introduced
| symbol | value | provenance | range | affects |
|---|---|---|---|---|
| decision rule | 2 × night drift and 20% | DESIGN, pre-registered | – | which factors "move" the jitter |
| A2b filler | a neutral sentence repeated to 2,468 characters | DESIGN (post hoc arm) | – | A2b only |

## Numbers that changed
None.

## Disagreements recorded, not resolved
- **The rule's absolute threshold is on the baseline's scale.** A2b vs A2 tripled the jitter (+196%) and changed the
  bit-identical share from 62% to 3%, yet the rule says "does not move it": the absolute change (0.00074) is below
  2 × night drift (0.00146), which was measured at A0's 25× larger scale. Reported as the rule gives it, not re-tuned.
- **A4's "cool" condition was not cool for both passes:** the chip rose from 39.5 to 64.3 °C during the first cool pass.
  A4 also uses 2 calls per prompt, against 5 elsewhere, and the max − min spread grows with the number of calls. So A4's
  numbers compare only with each other, not with the other arms. A proper cool arm would pause between calls.

## Blocked / needs a decision
None.

## What I could not verify
- **Which operation carries the length effect** (attention over a longer context, or larger multi-token matrix
  multiplies). `test-backend-ops` on the board's v75 NPU, which ran only on the phone, would show whether v75's multi-token
  results are near-exact or slightly off.
- **Whether content or prompt length beyond the filler explains A2b's remaining gap** to the agent prompts.
- **Laptop-side latency** was not analysed. The echo replay ran on the Mac at the same time; it cannot affect the
  board's numbers.

## Addendum, 2026-11-12 14:22: llama.cpp's operation checker on the board's v75 NPU
`bin/test-backend-ops test -b HTP0 -o <op>`, pinned build, board idle (`results/nd/m2_settings/test_backend_ops_v75_*.txt`).
It compares each operation on the NPU with the CPU.

| op | v75 board: ok / fail | v73 phone: ok / fail |
|---|---|---|
| MUL_MAT | 790 / **0** | 688 / 103 (error = inf) |
| FLASH_ATTN_EXT | 2,544 / **53** (error 0.0007–0.0010 > 0.0005, e.g. kv = 113 and 512) | 722 / 1,875 (error = inf) |
| RMS_NORM, ROPE, SOFT_MAX, MUL, CPY, GET_ROWS, SET_ROWS | all pass | all pass |
| ADD | 76 / 4 (error about 1e-7) | 77 / 3 (same size) |

The v75 NPU computes every operation within tolerance except a few attention cases, which are slightly outside it, not
broken. That is a plausible source of the prompt-length effect, since attention covers more positions as prompts grow.
**Not tested:** this tool measures the distance from the CPU, not run-to-run variation, so the link to the jitter is a
hypothesis.
