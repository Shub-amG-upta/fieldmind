# Raw-data review, 24 Nov (post hoc, laptop only) — report

## Status
PARTIAL. A second pass over the existing raw rows (no board calls), looking only for questions no earlier report asked. Every result here is
**post hoc**: a lead or a supporting analysis, not a registered reading. Scripts: `reports/nd/rawdata_review_2026-11-24/` (`a1.py` … `a11.py`,
`common.py`; run from that folder). Synthetic prompts; no energy figures.

Data: every run with a fix (C) arm and a default (D or W0) arm on Llama 3.2 3B Q4_0, 20 agent prompts (22 run folders, S135–S174, both
chips; 2,396 + 1,554 default calls). Per-call temperature: M9-S172 (v75, 2-s log), M9-S143 / S146 (v75) and M9-S147 (v79) (12-call log).

Already covered elsewhere and not repeated here: drift size against the backend gap (`m9_reference_sm8750.md`, 0.0027 vs 0.0043 nats),
flip chance against the token margin (`prediction_formulas_2026-11-21.md`), onset and diluted heat tests (`rawdata_review_2026-11-23.md`).

## 1. The race moves the answer among a few repeatable alternatives, and they are shared with the other chip
Token-id records only (what the user sees), default arms, against each chip's fix answer:

| | v75 (8 Gen 3) | v79 (8 Elite) |
|---|---|---|
| calls / answers changed | 2,396 / 379 (16 %) | 1,554 / 109 (7 %) |
| distinct changed answers | **42** | **31** |
| share taken by each prompt's most common alternative | 0.68 | 0.66 |
| the top alternative recurs in | 7–11 separate runs (days) for the main prompts | 3–9 runs |

- The fix's answer is **identical in every run** of a chip (64 prompt × chip references, 0 with two records), and identical **across chips on
  17 of 20 prompts**.
- **16 of the 42 v75 alternatives also occur on v79.** On the 3 prompts where the chips' fix answers differ, the race moves one chip to the
  other chip's answer: p2, all 15 v79 changes give the v75 answer (and 10 v75 changes give the v79 answer); p11, 18 of 65 v75 changes give the v79 answer.
- CPU lane (`m9_reference_sm8750`, older build, so a weaker comparison): its answer is among the race alternatives on 5 of 20 prompts.

**In plain words:** the race does not make random or broken answers. It pushes the model across near-ties to a small set of answers that
the same model also gives on the other chip (or the CPU). **For the paper (#4 "so what", #5):** the variation is bounded and of the same kind
as cross-device variation, which is reassuring for quality but means the answer you get depends on chip temperature at that moment.

## 2. The numbers: every disturbed call is unique, the size is the same on both chips, and the wait shrinks it
- Full records (with logprobs): 82 % (v75) and 60 % (v79) of default calls differ from the fix; **every one of them has a different
  first-token top-20 vector** (1,965 of 1,965; 934 of 934). The disturbance is continuous, not a few discrete outcomes.
- Size (max |Δ logprob| over the first token's top 20): median **0.042 (v75) and 0.042 (v79)**, p10 0.027 on both, p90 0.081 / 0.085.
  The chips differ in how often, not in how much.
- M9-S172 (v75): median size by arm W0 0.044–0.045 → W30 0.040–0.041 → W60 0.036–0.037 → W100 0.036 (both passes). **Within each prompt**
  W60 / W0 = 0.80 (smaller on 18 of 20 prompts); by a second route (mean |Δ logprob| of the chosen token over the first 5 matching tokens)
  W60 / W0 = **0.68, smaller on 18 of 20**. Heat raises size slightly (hotter half 1–9 % larger in every arm).

**In plain words:** a longer wait makes the race hit less often **and** do less when it hits. That fits a consumer that reads a buffer
while part of it is still being written (the wait lets more of it finish), better than a single all-or-nothing missing instruction.
It is a mechanism hint, not a test; a direct test would compare which output elements differ under W0 and W60.

## 3. Changed calls run slower, beyond what heat explains
Same prompt, same token sequence, same arm: changed calls' median latency / race-free calls' = **1.041** (508 of 580 groups > 1; 18 runs, both
chips). Most of that is heat and call position: in M9-S172 with per-call temperature, a fixed-effect regression of log latency on T, call index
and changed gives **changed +1.03 % (se 0.17)**, T +0.17 %/°C, index +0.025 %/call (n = 1,872). As a detector it is weak (AUC 0.56).

**In plain words:** the race happens on calls where something ran a little slower, consistent with a timing race. Not a usable detector.

## 4. #7 prediction: the margin law beats simpler models on the held-out pass (v75)
M9-S172, fit on pass a (1,192 calls), scored on pass b (1,192 calls, 61 % changed):

| model | Brier | log loss | AUC |
|---|---|---|---|
| wait only | 0.131 | 0.422 | 0.846 |
| temperature only | 0.210 | 0.611 | 0.655 |
| **margin law (T + wait)** | **0.106** | **0.347** | **0.918** |
| margin law + prompt identity (19 dummies) | 0.106 | 0.345 | 0.919 |

- Temperature adds clearly beyond the wait (Brier −19 %); **which prompt it is adds nothing**. At the default (no wait) temperature alone
  ranks calls with AUC 0.91 (W0_b); in two more v75 runs AUC 0.93–0.99 (S143, S146 D arms).
- Fitted slope b_T = 2.0 per 10 °C (odds × 7.4) — steeper than the × 2–2.8 of earlier per-call reconstructions (different measure and range;
  recorded, not reconciled).
- Shuffling temperature within each test arm (check that the gain is real): law AUC 0.918 → 0.836, temperature alone 0.655 → 0.509.
- Previous call adds a little beyond the law (W100: after a changed call 0.34 / 0.23 observed vs 0.16 / 0.17 predicted; small counts).

**Cross-chip (v75 law applied to v79, S147, 116 calls):** count roughly right (112 predicted, 99 observed) but ranking poor (AUC 0.63); v79's own
slope is ~6× flatter (0.41 vs 2.4 per 10 °C). CPU and NPU sensor give the same ranking. Small sample; G's M9-S172 (v79, 2-s log) decides.

**In plain words:** on the 8 Gen 3 the chip temperature at the call tells you well whether that call will be changed; the law is not
yet shown to carry to the 8 Elite.

## What this changes in the paper (suggestions, not done)
- §4 / §6: add §1's result — the race's answers are a few repeatable alternatives shared with the other chip (strengthens #4 and #5).
- §5: add §2 (size falls with the wait, same size on both chips) and §3 (slower calls) as mechanism support for the timing-margin reading.
- §4.7: report §4's table (Brier / AUC against baselines) instead of only the count tolerance — removes the "tolerance chosen" objection to #7.
- Limitation: the law is per chip; cross-chip slope differs.

## Verification
| step | result |
|---|---|
| ran the analyses | outputs above (scripts in the folder; re-run from the repo copy: same numbers) |
| self-tests | none (post hoc scripts); sanity: fix arms 0 of 196 calls differ from the reference |
| independent re-derivation | size ratio W60 / W0: max-|Δ| over top-20 = 0.80 vs chosen-token mean |Δ| over 5 tokens = 0.68; both < 1 on 18 / 20 prompts (different measures, same direction; values differ by 15 %, recorded) |
| mutation check | temperature shuffled within each test arm: law AUC 0.918 → 0.836 and T-only 0.655 → 0.509 (the T effect disappears as it should) |

## Disagreements recorded, not resolved
- b_T (×7.4 odds per 10 °C) vs earlier ×2–2.8: different "changed" definition (full record vs odd-share) and temperature range; not tested.
- v79 temperature slope 6× flatter than v75 on 116 calls; may be real or small-sample.
- §1 CPU comparison uses a run from 17 Nov (older build); its 3-thread NPU arm matches today's fix on only 15 of 20 prompts, so prompt
  rendering may differ; treat the CPU line as weak.

## What I could not verify
- Whether the size reduction with the wait (§2) comes from fewer hand-offs losing or from a partly written buffer; needs element-level dumps.
- Whether §3's 1 % latency excess is cause (slow thread → race) or effect (race → extra work).
- Per-call temperature is interpolated (2-s or 12-call logs), not read at the call.

## Correction (same day, ~16:30)
The first version of §1–§3 ran while M9-S163's last default arm (D_b, 15:18–15:23) was still being written, so it missed 98 v75 calls.
Re-run on the complete rows: v75 default calls 2,299 → **2,396**, changed answers 363 → **379** (distinct still 42, top-alternative share
0.68, 16 of 42 shared), disturbed calls with unique vectors 1,887 → **1,965 of 1,965**, latency groups 506 of 578 → **508 of 580** (ratio
1.041 unchanged). Cause verified: M9-S163 D_b alone has 98 calls, 16 changed. Found by the B3 figure script's reproduction check. The frozen
file for M9-S175 (`m9_s175_frozen.json`, written after 15:23) already contains this arm. Paper text (§5.7, §6.7, abstract notes, LaTeX) updated.
