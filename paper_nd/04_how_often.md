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
`[to fill from results/nd/m8b_gsm8k/]`

## Open
- Thermal: CPU sensors reached 95 °C during the CPU runs (`results/nd/m1_repeat/board_logcat_usb_thermal.txt`); the
  pass-level readings missed it. CPU timings are throttled timings.
- Second device (A4): `[to fill]`.
