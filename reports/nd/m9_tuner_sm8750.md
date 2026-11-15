# nd module 9, amendment M9-35 / the load-time tuner on the board, v79: report

## Status
DONE. Amendment M9-35 (`reports/nd/m9_cause_prereg.md`, fixed before any run), tuner `bench/nd_tune.py` (`7d9559d`).
- **When:** 2026-11-15 22:26 to 2026-11-16 00:23, laptop time. **Board:** SM8750 `1d9c8f40`, pinned 99b95488c.
- **Readings:** Llama 3.2 3B **"the tuner works"** (reading 1). Qwen3 1.7B **"partial"** (reading 3): validation share
  0.978, under the 0.99 bar, from **one call of 500**.

Synthetic plant data. Data: `results/nd/m9_tuner_sm8750/` (`tune_<model>/tune.json` and `calls.jsonl`; `V_<model>` =
validation, `R_<model>` = reference).

## Results

**Tuning (100 identical calls to accept; the first difference rejects):**

| model | 6 threads | 5 threads | 4 threads | 3 threads | chosen | tuning wall time |
|---|---|---|---|---|---|---|
| Llama 3.2 3B | differs at call 21 | differs at call 22 | differs at call 43 | **100 identical** | **3** | 556 s |
| Qwen3 1.7B | differs at call 25 | differs at call 29 | **100 identical** | – | **4** | 258 s |

**Validation at the chosen count (500 calls) and reference at the default (6 threads, 100 calls):**

| | Llama V (3 thr.) | Llama R (6 thr.) | Qwen3 V (4 thr.) | Qwen3 R (6 thr.) |
|---|---|---|---|---|
| lane log `hwinfo` | threads 3, hvx 3 | threads 6, hvx 6 | threads 4, hvx 4 | threads 6, hvx 6 |
| bit-identical share (primary) | **1.000** | 0.051 | **0.978** | 0.066 |
| prompts varying | 0 / 20 | 19 / 20 | **1 / 20** | 20 / 20 |
| reply pairs differing | 0 / 5,952 | 11 / 192 | 0 / 5,952 | 12 / 185 |
| failed ("@") calls | 0 | 0 | 0 | 2 |
| median call | 2.85 s | 2.36 s | 1.68 s | 1.43 s |
| chip °C, before → after | 35.7 → 83.8 | 34.9 → 85.3 | 35.3 → 90.7 | 34.2 → 82.2 |

## Reading (as registered)
- **Llama: reading 1, "the tuner works".** Chosen 3 (≥ 2), share 1.000 (≥ 0.99), 0 failed calls.
- **Qwen3: reading 3, "partial".** Chosen 4, 0 failed calls, but share 0.978 < 0.99. It is not reading 2
  (share ≥ 0.95).
- **Expected:** Llama 3 or 4 (got 3), Qwen3 4 (got 4); both reading 1 (Qwen3 missed); cost within 1.1× (see below).

## What it means, in plain words
1. **The tuner picks the counts we expected** on both models, from the board alone, in 4–9 minutes.
2. **Llama at the chosen count gave 500 calls with no bit of difference.**
3. **Qwen3 at the chosen count gave 499 of 500 calls matching**; one call (index 438, prompt 18) differed from the
   other 24 calls to that prompt in its probabilities, not its reply. The calls after it (458, 478, 498) match the
   first reply again, so it was a **one-off call, not a lasting shift** (unlike the late-session shifts of M9-22 Wf_a and
   M9-33 UB1_b, which persisted). The rule counts it, and the reading stays "partial".
4. **100 calls cannot certify a rate below about 3%** (rule of three). One odd call in 500 (0.2%) is under that, so a
   100-call tuner is not expected to catch it. A stricter tuner (more calls) would cost more time; not tested.

## Post hoc, labelled
- **Cost.** Full-run medians give 1.21× (Llama) and 1.18× (Qwen3) of the default, above the expected 1.1×. The
  validation ran 500 calls, the reference 100, and the chip ended hotter in the validation. **Over the validation's
  first 100 calls only** (the same length as the reference): Llama 2.58 s against 2.36 s (**1.09×**), Qwen3 1.47 s
  against 1.43 s (**1.03×**). That suggests the gap comes from session length and heat, but it is chosen after the
  fact. The fair cost figures are M9-34/M9-36's equal-length arms: 3 threads 1.07–1.09×, 4 threads 1.02×.
- **Llama at 4 threads was rejected at call 43** here, while M9-36's N4 arm (60 calls) was 1.000 and M9-8 read
  96 / 100%. Four threads is borderline for Llama on this chip, so rejecting it is the conservative result.

## Verification
| step | result |
|---|---|
| ran it | 2 tunings (7 server starts), 2 × 500 validation and 2 × 100 reference calls, 0 failed in the validations |
| self-tests | `tests/test_nd_tune.py`: 9 passed (unchanged since `7d9559d`) |
| independent re-derivation | prompts varying counted by hashing each call's full token record per prompt (not `nd_probs.analyse`): Llama V 0 / 20, Qwen3 V 1 / 20 (only call 438); agrees with the share reading (1.000 and < 1) |
| mutation check | not repeated: no new code (4 / 4 mutations caught at `7d9559d`) |

## Disagreements recorded, not resolved
- **Cost: expected within 1.1×, measured 1.21× / 1.18× over the full runs.** The post-hoc first-100 figures (1.09×,
  1.03×) are within it. Both are recorded; the registered comparison is the full run.
- **Qwen3 expected reading 1, got "partial" from one call.** Not re-tested or re-scored.

## Blocked / needs a decision
- **Whether to register a longer tuner probe** (for example 300 calls) or a validation rule that tolerates one odd call.
  Either would be a new amendment, fixed before a run. This run cannot be re-read under a new rule.

## What I could not verify
- **Why call 438 differed.** It could be the thread race at a low rate or something else; one event cannot tell.
- **Whether the cost gap is heat.** Chip temperature per call was not logged.
