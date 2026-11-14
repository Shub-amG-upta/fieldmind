# Does the model read a conclusion better than a description? Pre-registration

**Status: AGREED 2026-11-14 12:22 (see Agreed); written 2026-11-14 before any model call on this set.** Nothing below is agreed until the human
writes "agreed", dated, under "Agreed". No model call on these prompts has been made.

**Why:** a post-hoc look at set H (`reports/reading_test_prereg.md`, Amendment A3) found the 8-bit Llama 3B's one-word
check strong on prompts whose facts state a conclusion (BALANCE / VALIDITY: AUC 1.00 against the code's 0.39) and worse
than chance on prompts with only trend descriptions (RATE: 0.21 against the code's 0.88).
- Fact type and fault episode are mixed together in set H, so the split is unproven.
- This test holds the episode fixed and changes only how each RATE fact is written.
- Prior work, built on rather than claimed against: ExpliCa (ACL 2025 Findings), "Decodable but Not Faithful" (ICML
  2026), SensorLLM (arXiv 2410.10624), S2S-FDD, TSQueryBench (arXiv 2604.02118).

| item | value |
|---|---|
| Code | `bench/conclusion_rules.py` (the rewrite), `bench/reading_test.py` (`run per_case --form conclusion`, `score conclusion`); tests `tests/test_conclusion_rules.py`, `tests/test_conclusion_set.py` |
| Requests | `reports/data/conclusion_requests_boiler.json`, sha256 `e0e08f14802b4480bebd7591e4fcab53c16ba62994cb3c33856e57b73f5b779d` |
| Settings | pinned llama.cpp `99b95488c`, the board's NPU lane (`--device HTP0 -ngl 99 -c 4096 -np 1 --cache-ram 0 -fit off -lv 4`, `GGML_HEXAGON_NHVX=2`; not started unless the lane log shows `threads 2, hvx 2`), temperature 0, seed 0, top-20 probabilities, grammar `yes` / `no` |
| Nature | **phone NPU results on the SM8650** (QIDK `ab8f6592`, Hexagon v75), changed from the 24 GB Mac before agreement at Shubham's instruction (see Agreed). **Boiler data synthetic.** No energy |
| Intervals | 95%, 2,000 resamples of **episodes**, seed 20261111 |

## Data
- **New dev episodes:** `data/generator/episode_build.py --set conclusion`.
  - The 24 dev fault specs of `dev_catalogue()` (families A–E, the same count per family), with one new seed each
    (reporting seed + 2000), ids `dev2_*`, in `data/episodes_dev2`.
  - Severities are unchanged; no reporting episode is used.
- **Prompts:** recorded by a mock-backend run at set H's prompt settings (`configs/v3.yaml`, multi, lockstep, hybrid).
  On two set H episodes this setting reproduces all 91 of set H's prompts byte for byte. No mock reply is kept.
- **The set:** every scored request (a fault, evidence tick at or after onset), refusing anything in set R or set H,
  seed 20261115.

| | requests | episodes | families | line 1 in the true group (code only) |
|---|---|---|---|---|
| all | 819 | 17 | A 184, B 210, C 245, D 180 | 502 (0.613) |
| **with at least one RATE fact (primary)** | **454** | 13 | A 91, C 192, D 171 | 278 (0.612) |
| without a RATE fact | 365 | – | – | 224 (0.614) |

- Family E has no target case, so no scored request.
- Family B's prompts hold no RATE fact in this set. Its bed falls, and the bed's RATE check fires only on a rise;
  why no pressure RATE fact fired in B was not examined.

**RATE facts in the set, by kind:**

| tag | kind | direction | lines |
|---|---|---|---|
| `drum_pressure` | short | DOWN | 110 |
| `drum_pressure` | long | DOWN | 80 |
| `ms_temperature` | long | UP | 135 |
| `bed_temp_avg` | long | UP | 122 |
| `bed_temp_avg` | short | UP | 75 |
| `drum_level` | short | DOWN | 92 |
| `drum_level` | short | UP | 9 |

These are the only kinds L1 can emit (`configs/base.yaml` `checks.rates` and `rates_long`). `steam_flow` and
`feed_water_flow` have no RATE check.

## Forms (fixed)
| form | prompt | readout |
|---|---|---|
| `per_case` | as the reading test: per case line, the side line, the facts, that one case, the notes, and "Does this case explain the facts? Answer yes or no." | p(yes) = p(yes) / (p(yes) + p(no)) |
| `conclusion` | the same, with **every RATE fact line's text after its `[RATE/…]` tag replaced by its rule sentence** (`bench/conclusion_rules.py`). Every other byte identical (tested) | the same |

**The rule sentences** (one per kind, quoted in full in `bench/conclusion_rules.py`):
- Each states the trend in words, what it means physically, and **every cause the case-study PDF gives** for it, each
  cited to `docs/Boiler_Failure_Case_Studies_RCA.pdf` (section 5 hypotheses).
- **No case id, and no word that appears in only one case's title** (89 such words, computed; tested).
- **Directions are checked against the CLAUDE.md sign list.** Two source claims that fail it are left out:
  - Case 1 H6: load throw-on causes shrink and a level dip;
  - Case 5 s5.1: load rejection causes swell.

  So no drum-level sentence names a load change.

## Arms (PROPOSED)
| label | file |
|---|---|
| `npu8650_q4_0` | Llama 3.2 3B Q4_0, the board's file (`5aa3ece5…`), on the SM8650 NPU |
| `npu8650_q8_0` | the same at Q8_0 (`d91f61ab…`), on the SM8650 NPU |

These are the reading test's files. Both forms are run on all 819 requests: 2,727 one-word calls per form, so 5,454
per arm.

## Measures
1. **Primary:** AUC of p(yes) for the line-1 case, for "line 1 is in the true group".
   - On the **454 prompts with at least one RATE fact**.
   - The difference `conclusion` − `per_case`, paired over the requests both forms answered.
2. **Also reported:**
   - the same on the 365 prompts without a RATE fact. Their two forms are byte-identical, so any difference is
     run-to-run variation;
   - the code's belief AUC on each subset;
   - the top-pick group accuracy (case with the highest p(yes), ties by case id) in each form, and its difference;
   - requests left out (a case line without a readable p(yes)), with the reason.

## Outcome rules (PROPOSED)
**Per arm, on the RATE subset:**

| reading | rule |
|---|---|
| **conclusion form raises the signal** | difference ≥ +0.10, interval excluding 0 |
| **no effect** | the whole interval inside ±0.05 |
| **undetermined** | anything else (a drop included) |

**Overall:** confirmed ("raises" or "no effect") only if **both** arms read the same; otherwise reported per arm.

| threshold | value | provenance | range | affects |
|---|---|---|---|---|
| raise margin | +0.10 | DESIGN: the reading test's drop margin (`reading_test_prereg.md`) | 0.05–0.15 | "raises" |
| null band | ±0.05 | DESIGN: as the earlier echo rules | – | "no effect" |

Where a range was open, the stricter choice was taken (the handoff's rule).

## Expected, stated before running
| item | expectation | reason |
|---|---|---|
| `m2_q8_0`, RATE subset | **raises the signal** | set H post hoc: the 8-bit's AUC was 1.00 on conclusion-type facts and 0.21 on RATE-only prompts |
| `m1_q4_0`, RATE subset | **no stated direction** | A3's figures are for the 8-bit only. A4: the 4-bit says "yes" too easily (43% on wrong cases), which may flatten any change |
| no-RATE subset, both arms | difference near 0 | byte-identical prompts |

## Run checks (fixed now)
- An arm with more than 5% failed calls in a form is rerun once before scoring.
- A request counts only if every case line has a readable p(yes) in **both** forms. The rest are counted and
  reported.
- **Nothing is rerun, dropped or re-thresholded after the scores are seen.** Later analysis is labelled post hoc.

## What has already been seen
- **Set H:** the post-hoc fact-type split above (Amendment A3), and every arm's per-case rows. These are different
  prompts from this set's.
- **This set:** no model output. The mock run printed the code's retrieval figures (not used), and the code-only
  counts above were computed (requests, families, RATE kinds, line-1 correctness). The code's belief AUC on this set
  was **not** computed.

## Limits, stated now
- **Run-to-run noise on the SM8650 at 2 threads:** Llama answers repeat bit for bit on about 85% of calls there
  (Gagan's thread sweep); only 1 thread is fully repeatable. The no-RATE subset, whose two forms are byte-identical,
  measures this noise directly.
- **One plant, synthetic.** The RATE subset comes from families A, C and D only (B and E have no RATE prompts).
- **The rule sentences are written by this project**, from one source document. A sentence can be better or worse
  for reasons other than "conclusion vs description" (length, vocabulary). The test measures this rewrite, not every
  possible one.
- **Gaps in the sentences, recorded:**
  - 24 `bed_temp_avg` short-UP lines come from fuel-loss episodes (RCA-14, RCA-06), probably a recovery after feed
    returns. No PDF cause names a recovery, so that sentence lists only causes of a rise.
  - The drum-level sentences omit load changes (the sign-check finding above).
- **The conclusion replaces the description, so the numbers are gone in that form.** A model that used the
  magnitudes would lose them. The result is "conclusion instead of description", not "conclusion added".
- **The prompts come from a mock run.** They are shown identical to set H's on two episodes, not on these episodes
  themselves.
- **A conclusion prompt is longer:** median +407 characters, at most 2,964 characters per one-word prompt. That is
  within the `-c 4096` context; it was not tokenised here.

## Agreed

**Agreed 2026-11-14 12:22 (laptop time) by Shubham** ("i was asking run the 2 things we built right now on 8650"), given as the
instruction to run this test, after its rules were summarised to him; taken as agreement to the rules as written, with the
platform changed from the 24 GB Mac to the SM8650 NPU (Settings, Nature, Arms and one limit edited for that, at the same
time). No model call on this set had been made. Driver: `CONC=1 results/run_h5_npu.sh`, after H5's TEP steps.

## Result (scored 2026-11-14 ~17:00 by the rule above; nothing rerun, dropped or re-thresholded)
Phone NPU, SM8650 (`ab8f6592`), 2 HVX threads, Llama 3.2 3B. 4 steps × 2,727 one-word calls, **0 failed**. Request file
sha256 matches (`e0e08f14…`). **Boiler data synthetic.** Score: `results/echo/scores/conclusion_npu8650.json`.

**Primary (RATE subset, 454 requests): AUC of line 1's p(yes), conclusion − per_case**

| arm | per_case | conclusion | difference | reading |
|---|---|---|---|---|
| `npu8650_q4_0` | 0.660 | 0.583 | −0.077 [−0.192, +0.034] | undetermined |
| `npu8650_q8_0` | 0.639 | 0.627 | −0.013 [−0.169, +0.103] | undetermined |

**Overall: undetermined on both arms. The expected rise for the 8-bit did not appear** (−0.013, where ≥ +0.10 was
needed); both point estimates are at or below zero. Top-pick accuracy moved +0.015 and −0.035 (intervals include 0).

**Also reported:**
- **No-RATE subset (365 requests, byte-identical prompts in both forms):** difference −0.000 and +0.000, so the SM8650's
  2-thread run-to-run variation is negligible for this measure.
- **The code's belief AUC:** 0.809 on the RATE subset, 0.644 on the no-RATE subset.

**Post hoc, not a tested hypothesis** (`results/echo/scores/conclusion_npu8650_posthoc.txt`). The model's own one-word
signal (per_case form) against the code's belief:

| | code | model 4-bit | model 8-bit | model − code (8-bit) |
|---|---|---|---|---|
| RATE subset | 0.809 | 0.660 | 0.639 | −0.170 [−0.365, +0.001] |
| no-RATE subset | 0.644 | 0.835 | 0.866 | +0.222 [−0.007, +0.380] |

**By family, the split is sharp:**
- **Family B (tube leak, 210 requests, 4 episodes):** model 1.000 / 1.000, code 0.795.
- **Family A (water side):** model better on the no-RATE prompts (0.75 / 0.80 against 0.42).
- **Family C (bed / fuel):** model below chance (0.42–0.49 on RATE prompts, 0.03–0.10 on 53 no-RATE prompts), code
  0.84–0.89.

This repeats the set H post-hoc pattern on new episodes and on the NPU, so the pattern itself held. **What this test
rules out is the explanation**, not the pattern: rewriting trend facts as conclusions did not help. The split follows
the fault family. The few episodes per family (2–6) mean every family figure is fragile.
