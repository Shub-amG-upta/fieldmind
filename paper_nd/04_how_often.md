# 4 How often (draft)

Every number names its results file. The system requests come from synthetic plant data. Only model calls run on
the board. No energy figures.

## 4.1 The test
Each request is sent 5 times in a row (one pass over all requests, then the next), on one lane, on a freshly
started server ("session"); then the server is stopped, the chip cools to within 3 °C of the day's first reading
(at least 10 min), and a second session repeats it. Two replies to the same request form a pair. Pairs are counted
within a session (restart excluded) and across sessions (restart included). Temperature 0, seed 0, `cache_prompt`
false, `-np 1`, one lane on the board at a time (Section 3).

## 4.2 System requests: NPU replies change, CPU replies do not
Table 1. 100 dev requests, 2 sessions × 5 repeats per lane.

| model | NPU pairs differing | NPU requests varying | NPU rank-1 case differs (pairs) | CPU pairs differing | source |
|---|---|---|---|---|---|
| Llama-3.2-3B | 800 / 4,500 (17.8%) | 47 / 100 | 81 | 0 / 3,509 † | `results/nd/m1_repeat/` |
| Qwen3-1.7B | 482 / 4,500 (10.7%) | 32 / 100 | 34 | 0 / 4,500 | `results/nd/m1b_models/` |
| gemma-3-1b-it-qat | 0 / 4,500 | 0 / 100 | 0 | 0 / 4,500 | `results/nd/m1b_models/` |
| Qwen2.5-0.5B-Instruct | 0 / 4,500 | 0 / 100 | 0 | 0 / 4,500 | `results/nd/m1b_models/` |

† One full CPU session and two cut short by USB resets (887 calls; `results/nd/m1_repeat/README.md`).

- **Same model file, same build, same requests:** the CPU lane never gave a second reply; the NPU lane did for two of
  four models.
- **A restart adds nothing measurable.** Llama: 18.7% and 16.6% within the two sessions, 17.9% across them.
  Qwen3: 10.0% and 12.2% within, 10.4% across. The variation is per call, not set once per server
  (`reports/nd/m1_repeat.md`, `reports/nd/m1b_models.md`).
- **The two lanes also disagree with each other.** The CPU reply equals the NPU's most common reply on 76 / 100 (Llama),
  75 (Qwen3), 98 (gemma) and 77 (Qwen2.5) requests. Qwen2.5 is stable on the NPU and still differs from the CPU on
  23 requests, so stability and agreement are separate properties.
- **Caveat on gemma:** 8 distinct replies over 100 requests; its zero is weak evidence about the kernels.

## 4.3 Public questions with one-letter answers
Table 2. 300 MMLU test questions (seed 0), grammar `A|B|C|D`, 2 sessions × 5 repeats per lane
(`results/nd/m8_public/`).

| model | lane | pairs with a different letter | questions changing | right↔wrong questions | accuracy per repeat |
|---|---|---|---|---|---|
| Llama-3.2-3B | NPU | 51 / 13,500 (0.38%) | 4 / 300 | 3 | 0.527–0.533 |
| Llama-3.2-3B | CPU | 0 / 13,500 | 0 | 0 | 0.533 |

One-letter answers on the NPU change about 50 times less often per pair than the system's ~31-token replies. That
was the opposite of the expectation stated before the run (`reports/nd/m8_public.md`). Untested explanations:
fewer generated tokens means fewer chances to fall on a near-tie, and the prompts are shorter (median 126.5 against 725
tokens). GSM8K (long replies, Section 4.4) and module 4 (margins) test the first. Qwen3-1.7B answered "A" to 299 / 300
and is excluded as an unusable format.

## 4.4 Long free-form replies (GSM8K)
**Setup:** 100 GSM8K test questions (seed-0 sample), zero-shot, no grammar, answer cap 256 tokens. Llama 3.2 3B, 2 sessions
× 5 repeats per lane (`results/nd/m8b_gsm8k/`, `reports/nd/m8b_gsm8k.md`).

| | NPU | CPU |
|---|---|---|
| pairs with different text | 533 / 4,500 (11.8%) | 198 / 4,500 (4.4%), all from one window early in session 1 |
| pairs with a different final number | 158 / 4,500 (3.5%) | 27 / 4,500 (0.6%) |
| questions that are both right and wrong across runs | 7 | 2 |
| accuracy per pass (10 passes) | 0.69–0.73 | 0.69–0.71 |

**Long replies vary much more than one-letter answers** (11.8% against 0.38% of pairs), consistent with more tokens
meaning more chances to meet a near-tie.

**What this does to a benchmark** (`reports/nd/m10_bench_reliability.md`, post hoc):
- **Same configuration:** two NPU passes of the same configuration differ by up to 4 points, and by 2 or more in 20 of 45
  pairs.
- **Single-pass comparison:** NPU against CPU shows no difference in 29 of 100 pairings and the opposite sign in 6,
  although the 10-pass means differ by 1.2 points.
- **Runs needed:** about 15 passes per configuration to resolve a 1-point difference.

## 4.5 The CPU is fixed per boot, not forever (m1, m4)
- **Within one board boot,** the CPU lane gave bit-identical log-probabilities and replies in every session.
- **Across boots:**
  - after a reboot, 25 of 100 requests gave a different, equally stable reply;
  - a third boot returned exactly the first boot's replies (100 / 100);
  - the CPU's log-probabilities shift by about 0.004 nats between boots, enough to flip near-ties
    (`reports/nd/m1_repeat.md`, `reports/nd/m4_probs.md`).

## 4.6 A second NPU generation (SM8750, v79)
- **Llama 3.2 3B, the same 100 requests:** the default lane varies on every request's log-probabilities and on 22–31
  requests' replies (`reports/nd/m9_llama100_sm8750.md`).
- **Qwen3-1.7B on 20 requests** varies as on v75 (`reports/nd/m9_qwen3_sm8750.md`).
- **Degenerate-token bursts:** 42 of 1,000 default-lane calls failed with a degenerate "@" token, in bursts. Section 6 and
  Section 8 discuss this.

## 4.7 A third device: a phone whose NPU path is broken
- **The device:** an iQOO phone (SM8735, Hexagon v73), running the same build and models.
- **What happens:** its NPU returns prompt-independent output for every model and every llama.cpp version we tried,
  while reporting full offload (`reports/nd/m1c_phone.md`).
- **The cause:** llama.cpp's operation checker shows multi-token matrix multiply and attention returning infinite values,
  and reading the prompt one token at a time restores normal answers. This matches a known upstream report
  [llama.cpp #29473]. It gives no repeatability data, but it is a warning (Section 7).

## Open
- **Thermal:** CPU sensors reached 95 °C during the CPU runs (`results/nd/m1_repeat/board_logcat_usb_thermal.txt`); the
  pass-level readings missed it. CPU timings are throttled timings.
