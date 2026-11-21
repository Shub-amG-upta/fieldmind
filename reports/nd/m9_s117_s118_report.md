# M9-S117 (LiteRT NPU stress, both chips) and M9-S118 (llama.cpp on the same tiers, SM8650) — report

## Status
PARTIAL. M9-S117 done on both chips; M9-S118 done on the SM8650, running on the SM8750 (G). Both registered before any call
(`m9_cause_prereg.md`: M9-S117 21 Nov 21:42, note 1 22 Nov 00:03; M9-S118 21 Nov 23:41). Gemma 3 1B on both runtimes; synthetic
plant data, public prompts; model calls on the boards, scoring on the laptop.

## Results
Odd calls = calls whose reply text differs from the prompt's most common reply (first 2 calls of each process aside); prompts
varying = prompts with two or more reply texts. `bench.nd_litert_s117 read` on every file; validity (≥ 95 % of calls as rows,
NPU use shown) passed everywhere.

| tier | LiteRT SM8650 (M9-S117) | LiteRT SM8750 (M9-S117, G) | llama.cpp SM8650 (M9-S118) |
|---|---|---|---|
| LITE (≤ 123 tokens, 60 pieces, cool) | holds: 0 / 20, 0 / 298 | holds: 0 / 20, 0 / 298 | holds: 0 / 20, 0 / 298 (probabilities 1 / 20) |
| MEDIUM (≤ 508, 150, cool) | holds: 0 / 20, 0 / 598 | holds: 0 / 20, 0 / 598 | holds: 0 / 20, 0 / 598 (probabilities 0 / 20) |
| **VERY HARD** (≤ 844, 300, hot) | **varies: 11 / 20 and 12 / 20; 22 and 20 odd of 596** (2 processes) | **varies: 14 / 20 and 11 / 20; 20 and 16 odd of 598** (2 processes) | **varies: 1 / 20; 1 odd of 598** (1 process; probabilities 3 / 20) |
| VERY HARD cpu °C, median / hottest | 79.9 / 80.7 | 96.9 / 99.6 (stop 105, note 1) | 76.0 / 89.2 |
| VERY HARD median call | 8.4 s | 8.3 s | 7.3 s |

- **Registered readings.** M9-S117: "LiteRT NPU varies from tier VERY_HARD" on both chips. M9-S118 SM8650: "llama.cpp NPU varies
  from tier VERY_HARD"; matched contrast LITE "no contrast: both hold", MEDIUM "no contrast: both hold", **VERY HARD "both vary"**.
- **Size (not part of the registered reading).** In VERY HARD LiteRT's odd-call rate is 42 / 1,192 = 3.5 % (SM8650) and 36 / 1,196
  = 3.0 % (SM8750); llama.cpp's is 1 / 598 = 0.17 % (Wilson 95 % upper 0.94 %). Fisher exact, SM8650 LiteRT vs llama.cpp: odds
  ratio 21.8, p = 6.4e-7 (per process 22 / 596 vs 1 / 598: 22.9, p = 2.4e-6).
- **Both LiteRT processes agree on the modal reply** for 20 / 20 prompts on both chips: the changes are scattered odd calls, not a
  second stable answer.
- **llama.cpp's one change** (call 116, prompt 16, rep 5): the replies part at character 809 of 905 ("…10$ dollars.\nThe change…"
  vs "…10$ dollars left.\nVioletta needs…"), a single near-tie late in a 300-token answer.

## The reply content differs between the runtimes (a confound, found after the runs)
Given the same raw prompt (no chat template), **LiteRT's Gemma continues the filler** (VERY HARD: filler text in the first 400
characters of 100 % of SM8650 replies and 90 % of SM8750 replies, a digit in 0 %), while **llama.cpp's Gemma answers the maths**
(0 % filler, a digit in 100 %; the same in MEDIUM). The two runtimes use different weight files (Google's q4 litertlm vs our Q4_0
GGUF of the QAT checkpoint). So VERY HARD compares near-tie flips in repeated filler (e.g. "This line\nThis" vs "This line was")
with flips in a worked solution. The 21× difference is real for these prompts, but it is **not yet a clean runtime comparison**.
**M9-S120 does not fix it:** its smoke call with Gemma's chat markers in the raw prompt returned an empty reply (0 pieces,
381 ms), so its arm Q will very likely read "no reading". A replacement (M9-S120b: the LITE prompts, which LiteRT answers as
maths, with 300-piece answers and LiteRT's two processes, plus llama.cpp on the same) is proposed below.

## What else the data say
- **LiteRT's changes do not follow heat** (`bench/nd_hazard/v2/litert_time.py`): odd calls by third of each process 9 / 6 / 7 and
  8 / 8 / 4 (SM8650, flat 79.5–79.7 °C), 10 / 5 / 5 and 8 / 5 / 3 (SM8750, flat 96.6–97.1 °C); the chip 17 °C hotter has the same
  rate. llama.cpp's NPU path doubles its odds every 13 °C on v79; Genie's odd calls sit above 85 °C.
- **The SM8750 runs far hotter on LiteRT** than on llama.cpp: 105 °C within ~90 s of LITE (G's 23:58 flag), against ~80–83 °C in
  llama.cpp NPU runs; on the SM8650 both runtimes stay ≤ 89 °C.
- **M9-S119** (running since 02:34) separates LiteRT's levers: one process, heat held ≤ 50 °C, two processes.

## Verification
| step | result |
|---|---|
| ran the module | M9-S117 drivers to "M9-S117 done" (SM8650 23:55:37, SM8750 G 01:39); M9-S118 SM8650 to "M9-S118 done" 02:33:58 |
| self-tests | `tests/test_nd_litert_s117.py` 5, `tests/test_nd_s118.py` 3, all pass (mutations 2 / 2 and 2 / 2 at registration) |
| independent re-derivation | odd calls recounted from the raw rows by a separate script (`v2/litert_time.py`, modal reply per prompt, by thirds): 22 + 20 (SM8650), 20 + 16 (SM8750), equal to the scorer; G's recount by reply text agrees for the SM8750 |
| mutation check | none new (no new code in this report; registration-time checks above) |

## Direction checks
| claim | expected | measured | |
|---|---|---|---|
| harder tier → more changes (LiteRT) | LITE ≤ MEDIUM ≤ VERY HARD | 0, 0, 3.0–3.5 % | OK |
| harder tier → more changes (llama.cpp) | same | 0, 0, 0.17 % | OK |
| heat → more LiteRT changes | rises | flat by thirds; SM8750 (+17 °C) not higher | **FAIL (not heat-driven)**, recorded |

## Constants introduced
| symbol | value | provenance | range | affects |
|---|---|---|---|---|
| none new | – | tiers, prompts, watchdogs as registered | – | – |

## Numbers that changed
| quantity | before | now |
|---|---|---|
| "LiteRT NPU holds" (M9-S101, ordinary use) | holds | holds in ordinary use and LITE / MEDIUM; **varies in VERY HARD on both chips** |

## Disagreements recorded, not resolved
- The registered contrast says "both vary" in VERY HARD; by size LiteRT varies ~21× more. Both are stated; the reading is the
  registered one.
- Reply content differs between runtimes (filler vs maths): the size comparison is confounded until M9-S120b runs.
- LiteRT's VERY HARD rate does not follow temperature (unlike llama.cpp and Genie): cause untested until M9-S119.

## Blocked / needs a decision
- M9-S120 as registered will most likely give no reading (empty replies with chat markers). Proposed: register **M9-S120b**
  (LITE prompts, 300 pieces, LiteRT 2 processes + llama.cpp 1 process, right / wrong scored), SM8650 after M9-S122.

## What I could not verify
- Why the litertlm returns an empty reply when Gemma's chat markers are in the raw prompt (runtime tokenizer or an implicit template).
- M9-S118 on the SM8750 (running, G).
- NPU temperature (CPU zones only).
