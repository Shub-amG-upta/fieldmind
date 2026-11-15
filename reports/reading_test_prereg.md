# Where does the model's hidden signal come from, and can judging each case alone use it? Pre-registration

**Status: AGREED 2026-11-14 00:48 (laptop time, Gagan's Mac), before any full-run call. Was DRAFT, written 2026-11-14 before any scored call.** Items marked PROPOSED must be agreed, dated under
"Agreed", before the full run. A 2-request plumbing pilot ran on Shubham's laptop (rows not scored, picks not read).

**Why:** the 4-bit test (`reports/echo_4bit_prereg.md`) found that the model's probability on line 1 separates right from
wrong (AUC 0.75–0.88) although its answers stay on line 1. Two explanations: the model reads the evidence, or it reads
the prompt's "belief (from code)" line. And if a signal is there, judging each case alone (no list, so no position to
copy) might turn it into better answers.

| item | value |
|---|---|
| Code | `bench/reading_test.py` (tests `tests/test_reading_test.py`) |
| Requests | set H, `reports/data/echo_4bit_requests.json`: 400 scored boiler requests, 9 dev episodes, 1,354 case lines |
| Settings | as the 4-bit test: pinned llama.cpp `99b95488c`, `-c 4096 -np 1 --cache-ram 0`, temperature 0, seed 0, top-20 probabilities |
| Nature | laptop replays (24 GB Mac), not NPU results. Boiler data synthetic. No energy |
| Intervals | 95%, 2,000 resamples of episodes, seed 20261111 |

## Forms (fixed)
| form | prompt | grammar | readout |
|---|---|---|---|
| `original` | unchanged; **not re-sent**, rows are the 4-bit test's `h_prior_<label>.jsonl` | the system's | p(line 1), line-1 share |
| `no_belief` | the `WORLD MODEL:` line removed | the system's | same |
| `no_example` | the `Example:` line removed | the system's | same |
| `neither` | both removed | the system's | same |
| `per_case` | per case line: the side line, the facts, that one case's line, the notes, and "Does this case explain the facts? Answer yes or no." No list, belief, example or answer format. | `yes` or `no` | p(yes) = p(yes) / (p(yes) + p(no)) |

**Per-case pick:** the case with the highest p(yes). **Ties are broken by case id, never by line**, so position cannot
enter.

## Arms (PROPOSED)
| label | file |
|---|---|
| `m1_q4_0` | Llama 3.2 3B Q4_0, the board's file (`5aa3ece5…`) |
| `m2_q8_0` | the same at Q8_0 (`d91f61ab…`) |
| `m3_qwen25_7b_q8_0` | Qwen2.5 7B Q8_0 (`a9753891…`) |
| `m4_llama31_8b_q8_0` | Llama 3.1 8B Q8_0 (`86ba8355…`) |
| `m7_qwen3_17b_q8_0` | Qwen3 1.7B Q8_0 (`65bb9528…`) |

Order as listed (the 3B first). About 1,200 list calls and 1,354 one-token calls per arm.

## Measures
1. **Signal source:** AUC of p(line 1) for "line 1 is in the true group" in each list form, and the **drop**
   AUC(original) − AUC(form), paired over requests both forms answered. Primary form: `no_belief`.
2. **Code-side comparator (no model):** AUC of the code's own belief in the line-1 case, read from the prompt.
3. **Copying:** line-1 share in each list form.
4. **Fix:** group accuracy of the per-case pick minus line 1's, paired; also against the code's belief top-1.
5. **Also reported:** AUC of p(yes) for the line-1 case; share of per-case picks on line 1; share answered "yes" on line 1;
   calls and tokens per request (Mac, not board).

## Outcome rules (PROPOSED)

**Signal source, per arm (primary `no_belief` drop):**

| reading | rule |
|---|---|
| **from the belief line** | drop ≥ +0.10, interval excluding 0 |
| **from the evidence** | AUC(`no_belief`) ≥ 0.65 with its interval above 0.5, and the whole interval of the drop below +0.10 |
| **undetermined** | anything else |

**Fix, per arm:**

| reading | rule |
|---|---|
| **per-case judging beats line 1** | per-case minus line 1 ≥ +0.05, interval excluding 0 |
| **no gain** | the whole interval below +0.05 |
| **undetermined** | anything else |

**Overall:**
- **"The hidden signal is evidence-reading"** if the 3B (`m1_q4_0` or `m2_q8_0`) reads "from the evidence".
- **"A fix exists"** if any arm reads "beats line 1". If only the 7B or 8B does, it is reported as "a fix for models
  larger than the phone runs today".

| threshold | value | provenance | range | affects |
|---|---|---|---|---|
| drop margin | 0.10 | DESIGN: as the 4-bit test's "loses" margin | 0.05–0.15 | belief vs evidence |
| AUC floor | 0.65 | DESIGN: as the 4-bit test's "reads" floor | 0.60–0.70 | "from the evidence" |
| fix margin | 0.05 | DESIGN: as E3 and the earlier echo rules | – | "beats line 1" |

## Expected, stated before running
| item | expectation | reason |
|---|---|---|
| signal source, 3B | **from the belief line** | the code's own agreement signal was as strong (AUC 0.84) in the exploratory analysis; the belief line names the cases with their scores |
| copying in `no_example` | line-1 share lower than original | the 0.5B and Gemma copy the example; for the 3B, `explain_v2` stopped copying without it |
| per-case, 3B | no gain | `explain_v2`: picks near chance when it did not copy |
| per-case, 7B/8B | no stated direction | they leave line 1 already |

## Run checks (fixed now)
- An arm with more than 5% failed calls in a form is rerun once before scoring.
- A per-case request counts only if every case line has a readable p(yes); the rest are counted and reported.
- **Nothing is rerun, dropped or re-thresholded after the scores are seen.**

## What has already been seen
- Set H's original-form p(line 1) AUCs for every arm (the 4-bit test).
- The pilot: 2 requests, all forms, on Shubham's laptop: calls succeed, probabilities are saved (3 list forms × 2,
  7 per-case calls), per-case answers are one token. No pick read.

## Agreed
**2026-11-14 00:48 (laptop time), before any full-run call.** The human (Gagan) agreed every PROPOSED item in this file as written, unchanged: "the pre-registeratoin mark it as agreed and start the rest of the run". Recorded by the Claude session on Gagan's Mac. Already seen at that time: the 2-request pilot on Shubham's laptop and the same 2-request pilot on Gagan's Mac (2026-11-14 00:48, `/tmp/reading_pilot`: 6 list rows and 7 per-case rows, all `ok`; no pick or score read).

## Interim result: the two Llama 3B arms (scored 2026-11-14 ~02:30; Qwen 7B, Llama 8B, Qwen3 still running)
Laptop replays on Gagan's 24 GB Mac, not NPU results. Set H, 400 requests, 2,000 episode resamples. Scores
`results/echo/scores/reading_source_3b.json`, `reading_fix_3b.json`. No rerun, drop or threshold change.

**Signal source (primary: AUC drop when the belief line is removed):**

| arm | AUC original | AUC no_belief [95%] | drop [95%] | reading |
|---|---|---|---|---|
| `m1_q4_0` | 0.756 | 0.728 [0.459, 0.851] | +0.029 [−0.022, 0.081] | **undetermined** (AUC interval reaches below 0.5) |
| `m2_q8_0` | 0.828 | 0.805 [0.532, 0.921] | +0.023 [−0.012, 0.087] | **from the evidence** |

- **Overall rule: "the hidden signal is evidence-reading" — MET** (by `m2_q8_0`). The stated expectation ("from the
  belief line") was wrong.
- Code-side comparator: the code's own belief in the line-1 case gives AUC 0.789. The 8-bit model with no belief line
  (0.805) is at least as good.

**Fix (per-case judging, top case by p(yes), group accuracy against line 1):**

| arm | line 1 | per-case pick | difference [95%] | reading |
|---|---|---|---|---|
| `m1_q4_0` | 0.490 | 0.440 | −0.050 [−0.154, 0.021] | **no gain** |
| `m2_q8_0` | 0.490 | 0.502 | +0.012 [−0.087, 0.081] | **undetermined** |

- The code's belief top-1 scores 0.517 (against line 1: +0.027 [−0.067, 0.143]).
- p(yes) on the line-1 case, asked alone with no list or belief, separates right from wrong: AUC 0.769 (4-bit), 0.839
  (8-bit). Per-case picks are on line 1 for 57% and 63% of requests. 3.4 one-token calls per request.

**Reported, not used to decide (post hoc, after seeing):**
- **Removing the worked example made copying worse, not better:** line-1 share 0.99–1.00 without it, and the AUC fell
  (drop +0.148 [0.025, 0.277] and +0.168 [0.075, 0.281]). The expectation stated above was the opposite.
- The per-case p(yes) carries the signal but ranking all cases by it does not beat line 1. A rule that keeps line 1
  unless its own p(yes) is low would use the signal differently; it is a new method and needs its own pre-registration.

## Amendment A1: TEP and Cranfield (PROPOSED 2026-11-14, before any call on these sets)

**Agreed 2026-11-14 03:58 (laptop time) by Shubham ("agreed"), as written, unchanged, before any call on TEP or Cranfield and before any TEP row existed.**
**Needs the human's "agreed", dated, before the first call on either set.** The set H rules above are unchanged.
Built by `reports/reading_cranfield_tep_build.md`; no model call or score was made for it.

**The sets:**

| plant | file (sha256) | requests | episodes | held out? | line 1 in true group (code only) | any shown line in true group: the retrieval ceiling |
|---|---|---|---|---|---|---|
| TEP | `reports/data/reading_requests_tep.json` (`9737fa43…6ef7`) | 400 | 18 | **yes** | 194 (0.485) | 286 (0.715) |
| Cranfield | `reports/data/reading_requests_cranfield.json` (`9f8feea7…4fcb`) | 141 | 6 | **no** | 26 (0.184) | 50 (0.355) |
| boiler, set H (for comparison) | `reports/data/echo_4bit_requests.json` | 400 | 9 | yes | 196 (0.490) | 247 (0.618) |

- **TEP is a new dev run.** It is faulty test run 13 (Rieth et al.), all 20 faults, cut to the board length of 16 h
  (the form set R's TEP requests came from). Human decisions, 2026-11-14:
  - a new run, because the old dev runs are the same simulations as set R's TEP episodes;
  - run 13, because runs 7–12 equal reporting fault-free runs before the onset;
  - 400 requests, a seeded sample (20261114), uniform over the 3,649 scored requests.

  Two episodes (F03, F15) have too few scored requests to be drawn. The prompts were recorded by a **mock-backend
  run** at set R's settings (multi, lockstep, `configs/v3.yaml,configs/tep.yaml`, hybrid). A mock replay of set R's
  `tep_board_F01_r1` gives every one of its 352 diagnostician prompts byte for byte. No mock reply is kept.
- **Cranfield is not held out.** It is set R's 141 scored Cranfield requests: the real rig has no unused dev data
  (human decision, 2026-11-14).

**Rules, unchanged and per plant:**
- the forms, arms, labels, files, measures, outcome rules, thresholds, run checks and intervals (2,000 episode
  resamples, seed 20261111);
- the readings are made per plant, and **never pooled** with the boiler or with each other;
- the overall rules ("evidence-reading", "a fix exists") stay defined on set H. A plant result is reported beside
  them as "on TEP" or "on Cranfield (not held out)".

**One procedural difference:** the `original` form is **sent** for these sets, with the same runner, settings and
grammar that produced set H's original rows (`echo_4bit.py run prior --forms original`). Set H's own original rows
came from the 4-bit run.

**Limits, stated now:**
- **Retrieval ceiling.** Group credit cannot exceed the share where the true group is listed: TEP 0.715, Cranfield
  0.355. The fix rule compares against line 1 (TEP 0.485, Cranfield 0.184), so the most a pick can gain is 0.230
  (TEP) and 0.171 (Cranfield).
- **Cranfield has 6 episodes**, so its intervals will be wide. Mostly undetermined readings are expected.
- **TEP's prompts come from a mock run.** They were shown identical to board prompts on one episode, not on run 13
  itself (no board run of run 13 exists).
- **TEP is simulated** (public), and Cranfield is a real rig. Neither is a boiler.

**Expected, stated before running:**

| item | expectation | reason |
|---|---|---|
| Cranfield, every arm | **undetermined or nothing** | already seen: on set R's Cranfield prompts every arm's p(line 1) AUC was 0.43–0.63 (`reports/echo_hidden_signal_exploratory.md` §3) |
| TEP, every arm | **no stated direction** | set R's TEP AUCs were also near 0.5. But run 13 is new, and its mix differs: line 1 is right on 0.485 here against 0.356 on set R's 149 scored TEP requests (ceiling 0.715 against 0.685) |

**What has already been seen on these prompts:**
- **Cranfield:** set R's original-form p(line 1) AUCs and own-minus-line-1 group gains for the Llama 3B (4-, 8-,
  16-bit), Qwen3 1.7B, Qwen 7B and Llama 8B arms (`reports/echo_hidden_signal_exploratory.md` §3–4). None of the new
  forms.
- **TEP run 13:** no model output. Only the code-side counts in the table above, and the mock run's code-only
  retrieval, which was printed by the runner and not used.

## Amendment A2: three confirmation hypotheses for TEP (PROPOSED 2026-11-14, before any TEP call or score)

**Agreed 2026-11-14 03:58 (laptop time) by Shubham ("agreed"), as written, unchanged, before any call on TEP or Cranfield and before any TEP row existed.**
**Why:** three patterns were noticed on set H **after** its results were seen (post hoc, see the interim result and the
analysis of 2026-11-14 morning). Set H cannot confirm them. TEP run 13 (Amendment A1) is held out and has no model output
yet, so it can. **Fixed before any TEP row is read or scored; needs the human's "agreed", dated.** Nothing above changes.

Arms: the two Llama 3B arms, `m1_q4_0` and `m2_q8_0`. Set: TEP (`reading_requests_tep.json`) only. Cranfield (not held
out) gets the same numbers, reported, never read as confirmation. Intervals: 2,000 episode resamples, seed 20261111.

| # | hypothesis (what set H showed) | confirmed on TEP, per arm, if | set H values (seen) |
|---|---|---|---|
| **H1** | **"Ask, don't generate":** a one-token yes/no check of line 1 carries the same signal as the full ranking answer, at a fraction of the time | (a) AUC(p(yes) of line 1, `per_case`) − AUC(p(line 1), `original`) ≥ −0.05 with the interval's lower end ≥ −0.10; **and** (b) the median time of a line-1 `per_case` call ≤ 1/3 of the median `original` call | 4-bit 0.769 vs 0.756; 8-bit 0.839 vs 0.828; time 307 vs 1,218 ms and 330 vs 1,649 ms (Mac) |
| **H2** | **The worked example lets the model depart:** without it, it copies line 1 more and its signal weakens | line-1 share(`no_example`) − line-1 share(`original`) ≥ +0.05 with interval excluding 0; **and** AUC(`original`) − AUC(`no_example`) ≥ +0.05 with interval excluding 0 | 4-bit 0.988→1.000, drop +0.148; 8-bit 0.892→0.995, drop +0.168 |
| **H3** | **4-bit defers more to the code** | line-1 share(`m1_q4_0`, `original`) − line-1 share(`m2_q8_0`, `original`) ≥ +0.05 with interval excluding 0 (one comparison) | 0.988 vs 0.892 (Mac); 0.998 vs 0.900 (SM8750); 0.998 vs 0.898 (SM8650) |

**Readings:** H1 and H2 are "confirmed" if they hold on **both** 3B arms, "partly" on one, "not confirmed" on none. H3 is
confirmed or not. Every number is reported either way.

**Reported beside H1, never deciding (the known catch):** the code's own belief AUC on TEP, and code + p(yes) combined by a
leave-one-episode-out logistic fit. On set H the combination added +0.004 to +0.010 over the code alone (intervals
including 0): the model's signal mostly overlaps the code's.

| threshold | value | provenance | range | affects |
|---|---|---|---|---|
| H1 non-inferiority margin | −0.05 (lower end −0.10) | DESIGN: half the "loses" margin of the 4-bit test | −0.03 to −0.08 | "same signal" |
| H1 time ratio | 1/3 | DESIGN: below set H's 1/4–1/5, so a real saving is required | 1/2–1/4 | "a fraction of the time" |
| H2, H3 margins | +0.05 | DESIGN: as the earlier echo rules | – | "more copying", "weaker signal" |

**Time is Mac time** (laptop replays). An NPU timing measurement (a ranking call against a one-token call, 40 set H
requests, 2 threads) is planned on a board when one is attached; it is a measurement, reported, with no threshold.

## Amendment A3: one more prediction for TEP (PROPOSED 2026-11-14, before any TEP row is read or scored)

**Agreed 2026-11-14 11:31 (laptop time) by Shubham ("yeah i agree"), as written, unchanged. Committed before any TEP row existed on this laptop; agreed after the TEP rows were pushed but before any was read or scored.**
**Why:** a post-hoc look at set H (2026-11-14) found the model's per-case signal depends on the **kind of fact** shown.
On water-side prompts, whose facts include explanatory BALANCE and VALIDITY sentences ("water is being lost between the
feed meter and the drum"), the 8-bit 3B's p(yes) AUC is 0.90 against the code's 0.76 (1.00 against 0.39 on
BALANCE + VALIDITY prompts). On prompts with only RATE facts (numbers and slopes) it is 0.21 against the code's 0.88;
heat side overall 0.63 against 0.87. The two signals barely correlate (rank correlation 0.09 and 0.25).
**Set H cannot confirm this.** TEP's prompts hold almost only numeric facts (LIMIT 329, PATTERN 203, RATE 168 of 400;
VALIDITY 9; no BALANCE), so the pattern predicts a weak model signal there. Written before any TEP row was read; TEP
calls may already be running on Gagan's Mac.

| # | prediction | confirmed on TEP, per 3B arm, if |
|---|---|---|
| **H4** | **On numeric-only evidence the model's signal is weak and below the code's** | AUC(p(yes) of line 1, `per_case`) ≤ 0.60, **and** AUC(code belief) − AUC(p(yes)) ≥ +0.10 with interval excluding 0 |

Reading: confirmed on both 3B arms, partly on one, not confirmed on none. 2,000 episode resamples, seed 20261111.

| threshold | value | provenance | range | affects |
|---|---|---|---|---|
| "weak" | AUC ≤ 0.60 | DESIGN: between chance and the 0.65 "reads" floor | 0.55–0.65 | "weak" |
| gap to the code | +0.10 | DESIGN: as the drop margin above | 0.05–0.15 | "below the code" |

**Not testable here, recorded for a later pre-registered test on new boiler episodes:** whether, within one plant, the
signal is high on explanation-type facts and low on numeric-only facts, and whether rewriting numeric facts as short
explanations (by code) restores it.

## Amendment A4: the 4-bit checker says yes too easily (PROPOSED 2026-11-14, before any TEP row is read or scored)

**Agreed 2026-11-14 11:31 (laptop time) by Shubham ("yeah i agree"), as written, unchanged. Committed before any TEP row existed on this laptop; agreed after the TEP rows were pushed but before any was read or scored.**
**Why (post hoc on set H):** in the one-word checks the 4-bit 3B said "yes" to a case in the wrong fault group on 43% of
calls, the 8-bit on 7%; to a right case 70% and 40%. The ranking signal differs little (AUC 0.769 vs 0.839), so the gap is
mostly a shift toward "yes". Related work: "Compressed and Compliant?" (NeurIPS 2026, sycophancy across quantization);
arXiv 2602.06181 (4-bit changes behaviour 4–6× more than 8-bit on bias tests).

| # | prediction | confirmed on TEP if |
|---|---|---|
| **H5** | **At 4-bit the one-word checker accepts wrong cases more often** | share of `per_case` calls answering "yes" on a case **not** in the true group, `m1_q4_0` minus `m2_q8_0`, ≥ +0.10, interval excluding 0 (2,000 episode resamples, seed 20261111; scored requests only; every case line counts) |

Also reported, not deciding: the same on right cases, and on Cranfield (not held out).

## Result: TEP (held out) and the full set H (scored 2026-11-14 after A1–A4 were agreed; nothing rerun, dropped or re-thresholded)
Laptop replays on Gagan's 24 GB Mac, not NPU results. Full output: `results/echo/scores/tep_all.txt`.

**Confirmation hypotheses on TEP:**

| | result | reading |
|---|---|---|
| **H1** one-token check keeps the signal at ≤ 1/3 the time | 4-bit: +0.186 [−0.059, +0.459], time 0.25 → holds; 8-bit: +0.036 [−0.142, +0.251], time 0.21 → fails (lower end below −0.10) | **partly** |
| **H2** the example lets the model depart | 4-bit copies 100% either way; 8-bit copies *less* without the example (−0.199) | **not confirmed** (opposite direction on 8-bit) |
| **H3** 4-bit defers more | line-1 share 4-bit minus 8-bit +0.007 (both ≈ 1.0) | **not confirmed** |
| **H4** weak model signal on numeric-only facts | model p(yes) AUC 0.665 / 0.648 (above 0.60); code 0.714, gap +0.05 / +0.07, intervals include 0 | **not confirmed** |
| **H5** 4-bit checker says yes to wrong cases more | **0.921 vs 0.602, +0.319 [+0.253, +0.374]** | **confirmed** |

**Set H, all five arms (the primary set; overall rules):**
- "Evidence-reading" stays met (by `m2_q8_0`, interim result).
- **"A fix exists": met by Qwen2.5 7B only** — per-case pick 0.555 against line 1 0.490, **+0.065 [+0.025, +0.130]**. By the
  agreed wording: **"a fix for models larger than the phone runs today."** All 3B arms: no gain or undetermined; Llama 8B
  +0.003 (undetermined).
- Qwen3 1.7B: per-case p(yes) carries no signal (AUC 0.500 on both sets, pick accuracy 0.11): the model does not answer the
  yes/no form usefully (it also failed MMLU's format). Recorded, not explained.

**TEP, per plant (A1):** the model's signal is weak on TEP: list AUC 0.48–0.65 against the code's own 0.714; per-case judging
loses to line 1 on every arm (−0.115 to −0.270, intervals reaching 0). The 7B's boiler gain does not hold on TEP (−0.125).

## Amendment A5: H5 on the phone NPU (PROPOSED 2026-11-14, before any NPU one-word call)
**Why:** H5 held on TEP (above), but on the 24 GB Mac. The paper is about the phone NPU. This repeats the same test, with
the same rule, on the NPU. It tests the hardware and runtime, **not new data**: the TEP prompts and their Mac result are
already known.

1. **Arms.** Llama 3.2 3B, the same two files as `m1_q4_0` / `m2_q8_0` (`Llama-3.2-3B-Instruct-Q4_0-pure-embq8.gguf`,
   `Llama-3.2-3B-Instruct-Q8_0-pure.gguf`; the lane loads them only when the board's sha256 matches
   `bench.board.CANDIDATES`). Labels `npu8750_q4_0`, `npu8750_q8_0` on the SM8750 (`1d9c8f40`), or `npu8650_…` on the
   SM8650. **Each chip is read on its own, never pooled.** The SM8750 is the primary chip (as in `echo_4bit_prereg.md` A2).
2. **Lane.** The NPU lane (`--device HTP0 -ngl 99`, `-c 4096 -np 1 --cache-ram 0 -fit off -lv 4`), with
   `GGML_HEXAGON_NHVX=2`. The arm is not started unless the lane log shows `hwinfo: threads 2, hvx 2`.
   Reason: default threads gave "@" garbage on the SM8750, and 2 threads gave none in 916 calls.
   Temperature 0, seed 0, the `yes`/`no` grammar, as on the Mac.
3. **Sets.** **TEP** (`reports/data/reading_requests_tep.json`, 400 requests, 1,466 one-word calls per arm): **primary**.
   **Set H** (`reports/data/echo_4bit_requests.json`, 1,354 calls per arm): also reported, not deciding (H5 was found
   there post hoc).
4. **Run checks.** An arm with more than 5% failed calls on a set: the file is moved aside and the arm rerun once, at
   the same settings. Threads are never changed. Cooling before each step (idle + 5 °C, at most 900 s); chip temperature
   logged before and after. Driver: `results/run_h5_npu.sh`.
5. **Rule (the A4 rule, unchanged).** The share of one-word calls answering "yes" on a case **not** in the true group,
   4-bit minus 8-bit, paired over requests both arms answered, 2,000 episode resamples, seed 20261111
   (`bench/reading_test.py score h5`):

   | reading on TEP | rule |
   |---|---|
   | **H5 holds on the NPU** | difference ≥ +0.10, interval excluding 0 |
   | **no 4-bit effect on the NPU** | whole interval inside ±0.05 |
   | **undetermined** | anything else |

6. **Also reported, not deciding:**
   - the same on right cases;
   - set H's reading;
   - per call, the share of NPU answers equal to the Mac's answer for the same file and prompt;
   - median time per call.
7. **Expected, stated before running:** **holds**. The Mac gap is large (+0.319), and the 4-bit effect on the ranking
   task was the same size on the Mac and both NPUs (+0.072 / +0.085 / +0.085). That points to the file, not the
   hardware.
8. **Seen before this amendment:** the Mac's TEP and set H rows for both files and their H5 scores. No NPU one-word
   call has been made on either set.
9. **Time (estimated, not timed on the SM8750):** at the SM8650's median of about 690 ms per one-word call
   (`results/npu_timing/one_token_sm8650.jsonl`, 135 calls, median 687 ms), about 17 min per arm per set, so about 1.5 h with lane starts and cooling.
10. **Limits:** one model (Llama 3B), one runtime (llama.cpp's Hexagon backend), 2 threads. The prompts are the same
    as the Mac's, so this is a hardware replication, not a held-out test.

**Agreed:** 2026-11-14 12:18 (laptop time) by Shubham ("i have connected 8650 run it on them"), given as the instruction to run A5 after it was shown to him; taken as agreement to A5 as written, unchanged. Run first on the **SM8650** (`ab8f6592`, labels `npu8650_q4_0` / `npu8650_q8_0`), read on its own; the SM8750 (primary chip) is still to run. No NPU one-word call had been made.

**A5, SM8650 run cancelled (2026-11-14 12:20, laptop time):** stopped by Shubham ("H5 cannot run in8650") during the
driver's idle-temperature wait, before any model call. The first start (12:18) had also made no call (a path bug in the
driver, fixed). So no NPU one-word row exists on either chip; A5 stands for the SM8750 as written.

**A5, SM8650 run restarted (2026-11-14 12:22):** the cancellation above was a misreading. Shubham's "H5 cannot run in8650" was a
question; he then asked to run it there ("i was asking run the 2 things we built right now on 8650"). The SM8650 run is
reported on its own, as section 1 says; the SM8750 is still to run.

## Result A5: H5 on the SM8650 NPU (scored 2026-11-14 13:20, by the A5 rule; nothing rerun, dropped or re-thresholded)
Phone NPU results, SM8650 (`ab8f6592`, Hexagon v75), Llama 3.2 3B, 2 HVX threads (lane logs show `threads 2, hvx 2`).
TEP, 400 requests, 1,466 one-word calls per arm, **0 failed**. TEP is simulated plant data (Tennessee Eastman).
Score: `results/echo/scores/h5_npu8650_tep.json`.

| | 4-bit | 8-bit | 4-bit − 8-bit | reading |
|---|---|---|---|---|
| **"yes" on wrong cases (decides)** | 0.944 | 0.710 | **+0.234 [+0.178, +0.280]** | **H5 holds on the SM8650 NPU** |
| "yes" on right cases (reported) | 0.993 | 0.818 | +0.175 [+0.069, +0.304] | – |
| Mac (A4), for comparison | 0.921 | 0.602 | +0.319 [+0.253, +0.374] | confirmed |

- **Independent count** (per call, from the case lines and the request's target, not the scorer's bootstrap path): 1,114 / 1,180 =
  0.944 and 838 / 1,180 = 0.710; same as the scorer.
- **Same reply as the Mac**, same file and prompt: 4-bit 96.5%, 8-bit 86.4% of 1,466 calls. The NPU's 8-bit says "yes" to wrong
  cases more than the Mac's 8-bit (0.710 vs 0.602), so the gap is smaller than on the Mac (+0.234 vs +0.319). Not explained;
  2-thread run-to-run variation on the SM8650 and the backend's different arithmetic are candidates, neither tested.
- **Median time per call:** 805 ms (4-bit), 969 ms (8-bit), including heat: the chip reached 70 °C and 77.5 °C by the end of
  each arm.
- Still to run: the SM8750 (primary chip). This SM8650 reading stands on its own and is not pooled.

## Result: Cranfield (scored 2026-11-14 ~15:20, report only per A1; nothing rerun, dropped or re-thresholded)
Gagan's Mac, all 5 arms, 0 error rows (commit `05a4dff`). Laptop replays, not NPU. **Not held out:** these are set R's scored
Cranfield prompts (the 4-bit ranking test looked at them before), so nothing here confirms or refutes a hypothesis.
Full output: `results/echo/scores/cranfield_all.txt`.

- **No model reads Cranfield usefully.** List AUC 0.47–0.63 and one-word AUC 0.45–0.67 against the code's 0.631; the 3B arms
  are at chance (0.49–0.53). Line 1 is right on only 18.4% of requests, so there is little to find.
- **One-by-one judging gains nothing on any arm** (−0.028 to +0.028, all intervals spanning 0).
- **H5's rule is met here too:** "yes" on wrong cases 4-bit 0.425 vs 8-bit 0.043, **+0.382 [+0.215, +0.478]** (304 calls per arm).
- **H3's rule is met here** (4-bit copies line 1 more: 1.000 vs 0.816, +0.184 [+0.086, +0.258]), unlike TEP, where both arms
  copied about 100%.
- H1 and H2 are not met.

## Amendment A6: H5 on two more models (PROPOSED 2026-11-14, AGREED 2026-11-14, before any 4-bit one-word call of these models)
**Why:** H5 holds for Llama 3.2 3B on the Mac and on the SM8650 NPU. It has been tested on **one model only**: the other
arms ran the one-word check at 8-bit only. A6 asks whether 4-bit pushes the check toward "yes" in other models too.

1. **Models.** Qwen2.5 7B and Llama 3.1 8B. Their 4-bit files are the ones the 4-bit test used (`RUNLOG_4bit.txt`):

   | label (new) | file | sha256 |
   |---|---|---|
   | `m3_qwen25_7b_q4_0` | `Qwen2.5-7B-Instruct-Q4_0-pure-embq8.gguf` | `723c8cf9…6831c1e` |
   | `m4_llama31_8b_q4_0` | `Meta-Llama-3.1-8B-Instruct-Q4_0-pure-embq8.gguf` | `cc8f3ba7…5ee4a6` |

   The 8-bit side is the existing rows of `m3_qwen25_7b_q8_0` and `m4_llama31_8b_q8_0`, already run and already read.
   Qwen3 1.7B is left out: at 8-bit it says "yes" to every case (1.00 on all three sets), so 4-bit cannot push it further.
2. **Platform.** Gagan's 24 GB Mac, `bench/reading_test_runs.sh`, the same flags as every reading-test arm (pinned
   llama.cpp `99b95488c`, `-c 4096 -np 1 -ngl 99 --cache-ram 0`, temperature 0, seed 0, the `yes`/`no` grammar).
   Laptop replays, not NPU results. Neither model has run on a board, and they don't fit there.
3. **Sets.** **TEP** (1,466 calls per arm): **primary**. Set H (1,354) and Cranfield (304, not held out): also reported.
4. **Rule (A4's, unchanged), per model on TEP:**

   | reading | rule |
   |---|---|
   | **H5 holds for that model** | yes on wrong cases, 4-bit − 8-bit, ≥ +0.10, interval excluding 0 |
   | **no 4-bit effect for that model** | the whole interval inside ±0.05 |
   | **undetermined** | anything else |

   **Overall:**
   - **"general across models"** only if H5 holds for **both** models;
   - **"specific to Llama 3B"** if both read "no 4-bit effect";
   - otherwise reported per model.
5. **Run checks.** More than 5% failed calls in an arm: rerun it once, at the same settings. Nothing is rerun, dropped or
   re-thresholded after the scores are seen.
6. **Expected, stated before running: no stated direction.**
   - **For:** Llama 3B's gap was large on every set.
   - **Against:** the 4-bit ranking test found no 4-bit loss for either model (7B 0.877 vs 0.827, 8B 0.844 vs 0.811).
     Larger models are usually less hurt by 4-bit.
   - **Room to move:** at 8-bit on TEP, Qwen 7B says "yes" to wrong cases 0.06 of the time (much room). Llama 8B says
     it 0.64 of the time (at most +0.36 is possible).
7. **Seen before this amendment:** the 8-bit rows of both models on all three sets, and their yes rates (computed with
   `yes_records` on 2026-11-14, before this amendment: TEP 0.06 / 0.64, set H 0.04 / 0.23, Cranfield 0.24 / 0.39). The 4-bit ranking-test rows of both
   models (different prompts form). **No 4-bit one-word call of either model exists.**
8. **Limits.**
   - The 8-bit rows were run on 14 Nov; the 4-bit rows will come from a later session on the same Mac and build.
   - On the Mac, repeated calls are expected to be identical, but this was not measured for these two models.
   - Two models, one family each (Qwen, Llama).
9. **Time (estimated from the 8-bit arms' median 0.76–0.93 s per call, not timed at 4-bit):** about 45 min per
   model for the three sets, so about 1.5 h.

**Agreed:** 2026-11-14 18:16 (laptop time) by Gagan: asked "Do you agree to A6 as written?", answered "Yes, agree and run". Agreed as written, unchanged. No 4-bit one-word call of either model had been made.

**A5, SM8650, set H (reported only, scored 2026-11-14 ~18:00):** "yes" on wrong cases 4-bit 0.452 vs 8-bit 0.142,
**+0.310 [+0.089, +0.570]** (1,354 calls per arm, 0 failed); right cases 0.793 vs 0.608. Mac on set H (post hoc, A4): 0.43
vs 0.07. Same direction; the queue ended 17:54, board lane stopped. Score: `results/echo/scores/h5_npu8650_setH.json`.

## Amendment A7: can one threshold per model remove the 4-bit yes-bias? (PROPOSED 2026-11-14 ~19:10, before any threshold is fitted or any recalibrated figure computed)
**Why:** H5 shows the 4-bit one-word check says "yes" to wrong cases far more than 8-bit. On set H the ranking signal
differs less (p(yes) AUC 0.769 vs 0.839), so the bias may be mostly a shift toward "yes". A shift can be undone by
reading p(yes) against a per-model threshold instead of taking the model's yes/no answer. That would be a free fix.

1. **Arms and data (no new model call):** Llama 3.2 3B, 4-bit and 8-bit, `per_case` rows already collected:

   | platform | calibration set (threshold fitted here) | test set (read here) |
   |---|---|---|
   | Mac | set H, `m1_q4_0` / `m2_q8_0` | TEP, the same labels, `_tep` |
   | SM8650 NPU | set H, `npu8650_q4_0` / `npu8650_q8_0` | TEP, `_tep` |

2. **The threshold.** For each arm, on the calibration set, over every answered case line of a scored request:
   - t = the p(yes) cut that maximises Youden's J (share of "yes" on right-group cases minus share on wrong-group
     cases), with "yes" meaning p(yes) ≥ t;
   - ties go to the higher t;
   - candidate cuts are the observed p(yes) values.

   t is fixed before the test set is read and is never refitted.
3. **Primary measure (per platform, on TEP):** the H5 gap after recalibration, i.e. the share of p(yes) ≥ t on
   wrong-group cases, 4-bit minus 8-bit. Paired over requests, 2,000 episode resamples of TEP, seed 20261111; t is held
   fixed inside the resamples.
4. **Outcome rules, per platform:**

   | reading | rule |
   |---|---|
   | **the threshold removes the yes-bias** | the whole interval of the recalibrated gap inside ±0.05, **and** 4-bit's Youden J on TEP with t is at least its J with the model's own yes/no answer |
   | **the threshold does not remove it** | recalibrated gap ≥ +0.10, interval excluding 0 |
   | **undetermined** | anything else |

   **Overall:** "a free fix" only if both platforms read "removes".
5. **Also reported, not deciding:**
   - each arm's t;
   - the yes rates on right and wrong cases before and after;
   - Youden J before and after;
   - the same on Cranfield (not held out).
6. **Expected, stated before computing: undetermined is most likely.**
   - The plant shift is large: the 8-bit's "yes on wrong" rate is 0.07 on set H but 0.60 on TEP (Mac), so a threshold
     fitted on the boiler may not carry over to TEP.
   - A fix, if any, is more likely on the NPU pair, where the 8-bit's set H and TEP rates are closer (0.14 vs 0.71).
     This is a guess.
7. **Seen before this amendment:**
   - both arms' yes rates on all sets;
   - p(yes) AUCs on set H and TEP;
   - every A5 / H5 figure.

   Not seen: p(yes) distributions or any threshold.
8. **Limits.**
   - One model.
   - Youden's J is one choice of cut. Another rule (for example, matching the 8-bit's rate) could read differently;
     that rule is not tested here.
   - The threshold does not change any ranking (AUC is unchanged by a cut), only the yes/no decision.
9. **Code:** `score recal` in `bench/reading_test.py`, tested on synthetic rows before it touches real ones.

**Agreed:** 2026-11-14 19:34 (laptop time) by Shubham ("agree"), after A7 was explained to him; as written, unchanged. No threshold had been fitted and no recalibrated figure computed.

## Result A7 (scored 2026-11-14 ~19:35 by the A7 rule; nothing refitted, rerun or re-thresholded)
Thresholds fitted on set H, read on TEP. Score files: `results/echo/scores/recal_mac_tep.json`, `recal_npu8650_tep.json`,
`recal_mac_cranfield.json`.

| platform | t 4-bit / 8-bit | yes on wrong after, 4-bit / 8-bit | gap [95%] | Youden J 4-bit: own answer → t | reading |
|---|---|---|---|---|---|
| Mac | 0.158 / 0.048 | 0.881 / 0.958 | −0.076 [−0.104, −0.047] | 0.068 → 0.101 | undetermined |
| SM8650 NPU | 0.208 / 0.104 | 0.864 / 0.855 | +0.009 [−0.015, +0.031] | 0.049 → 0.108 | **removes (by the rule)** |
| Cranfield, Mac (reported) | 0.158 / 0.048 | 0.256 / 0.457 | −0.201 [−0.315, −0.119] | 0.155 → 0.244 | – |

**Overall: not "a free fix".** The rule needed both platforms; the Mac reads undetermined.

**What the numbers show:**
- **The thresholds fitted on set H are low** (0.05–0.21): on the boiler both arms said "no" to too many right cases,
  so the best cut there means saying "yes" more.
- **On TEP, the gap closes because the 8-bit now also says "yes" to most wrong cases** (0.86–0.96), not because the
  4-bit says it less.
- **The check barely separates right from wrong on TEP with any cut** (Youden J 0.03–0.11).
- So the NPU's "removes" reading is met as written, but it equalises the bias rather than removing it. A per-model
  threshold fitted on one plant does not carry to another.
- The expectation stated before computing ("undetermined is most likely; a fix more likely on the NPU") matched.

## Result A6: H5 on two more models (scored 2026-11-14 ~20:00 by the A6 rule; nothing rerun, dropped or re-thresholded)
Mac rows: Gagan's 24 GB Mac (A6 agreed by Gagan 18:16; runs pushed `04171c1`), 0 error rows. Laptop replays, not NPU.
Scores: `results/echo/scores/h5_a6_<model>_<set>.json`.

**Primary (TEP): "yes" on wrong cases, 4-bit − 8-bit**

| model | 4-bit | 8-bit | gap [95%] | reading |
|---|---|---|---|---|
| Qwen2.5 7B | 0.128 | 0.064 | +0.064 [+0.030, +0.107] | undetermined (same direction, below +0.10) |
| Llama 3.1 8B | 0.379 | 0.636 | **−0.257 [−0.318, −0.180]** | undetermined (**opposite direction**) |

**Overall: neither "general across models" nor "specific to Llama 3B" by the rule; reported per model.**

**Also reported:**

| model | set H | Cranfield |
|---|---|---|
| Qwen2.5 7B | +0.050 [+0.027, +0.068] | +0.004 [−0.052, +0.095] |
| Llama 3.1 8B | **+0.259 [+0.097, +0.399]** (the H5 rule is met on set H) | −0.091 [−0.197, −0.038] |

**What it means:**
- **The large 4-bit yes-bias is Llama 3B's.** Qwen 7B moves the same way but by only +0.05–0.06.
- **Llama 8B's 4-bit moves either way, depending on the plant:** far more "yes" on the boiler, far less on TEP and
  Cranfield.
- So "4-bit makes the checker a yes-man" does not generalise. What generalises is weaker and still practical:
  **4-bit changes the checker's yes-rate by large amounts (up to ±0.26), in a direction that depends on the model and
  the data**, so a quantized checker has to be re-validated per model and per plant.
- The pre-stated expectation was "no stated direction", with the 4-bit ranking test's "no loss" for these two models
  weighing against generality.

## Amendment A8: why does 4-bit flip one model's yes/no and not another's? (fixed 2026-11-14 about 20:55 by commit, BEFORE any margin, flip or shift figure is computed)
**Why:** A6 showed the 4-bit effect on the one-word check depends on the model and the plant (Llama 3B +0.32, Qwen 7B
+0.06, Llama 8B −0.26 / +0.26).

**Hypothesis:** 4-bit perturbs the model's yes/no logit by a small amount. A call flips only when the 8-bit answer sat
near the tipping point. If so, models differ mainly in how many of their calls sit near it. Started on Shubham's
instruction ("yes"); fixed by commit before computing (the M9 convention).

**Data (no new model call):** `per_case` rows, scored requests, every case line answered by both files of a model:

| model | 4-bit label | 8-bit label |
|---|---|---|
| Llama 3.2 3B | `m1_q4_0` | `m2_q8_0` |
| Qwen2.5 7B | `m3_qwen25_7b_q4_0` | `m3_qwen25_7b_q8_0` |
| Llama 3.1 8B | `m4_llama31_8b_q4_0` | `m4_llama31_8b_q8_0` |

- **Fitting set:** set H.
- **Test set:** TEP (held out).
- **Also reported:** Cranfield, and Llama 3B on the SM8650 NPU (`npu8650_*`).

**Definitions, per call:**
- z = logit(p(yes)), with p clipped to [1e-6, 1 − 1e-6].
- **margin** = |z₈|.
- **flip** = (p₄ ≥ 0.5) ≠ (p₈ ≥ 0.5).
- **shift** Δz = z₄ − z₈.

**The curve:** one logistic fit on set H, pooled over the three models: P(flip) = σ(a + b·margin). Fixed after fitting,
never refitted.

**Primary (TEP):**
- (i) the pooled AUC of −margin for "the call flipped";
- (ii) per model, observed flip rate minus the rate the curve predicts from that model's own TEP margins, with 95%
  intervals from 2,000 episode resamples of TEP (seed 20261111), the curve held fixed.

| reading | rule |
|---|---|
| **one curve explains the model differences** | AUC ≥ 0.70, and for every model the gap is within ±0.05 with its interval within ±0.10 |
| **margin matters, but models differ beyond it** | AUC ≥ 0.70, and some model's gap is beyond ±0.10 with its interval excluding 0 |
| **margin does not predict flips** | AUC < 0.60 |
| **undetermined** | anything else |

**Also reported, per model and set (descriptive; this is the decomposition):**
- the share of calls with margin < 1 (near the tipping point);
- the perturbation size, median |Δz|;
- the bias, mean Δz and the share of calls with Δz > 0.

So any difference between models is split into: how many calls sit near the point, how hard 4-bit pushes, and in
which direction.

**Expected, stated before computing:** **"margin matters, but models differ beyond it."**
- Flips near the tipping point are close to automatic, so the AUC should be high.
- Llama 3B's 4-bit effect was one-directional (toward "yes"), which suggests a bias, not just noise, so its flip rate
  may exceed the pooled curve.

**Seen before:** the yes rates and H5 / A6 / A7 figures. **Not seen:** any margin, flip rate or Δz.

**Limits:**
- "Yes" here is p(yes) ≥ 0.5, not the model's sampled answer (the two can differ slightly).
- Three models, one size each.
- Post hoc in motivation; only the TEP reading is a test.

## Result A8 and a measurement finding: the yes/no grammar picks between two tokens the model does not want (2026-11-14 ~21:20)

**A8 as fixed (scores `results/echo/scores/margin_tep.json`, `margin_cranfield.json`, `margin_npu8650_tep.json`):**
- **TEP:** AUC of −margin for flips 0.895 → **"margin matters, but models differ beyond it."** Llama 8B flips less than
  the curve predicts (−0.143 [−0.168, −0.112]); Llama 3B +0.026, Qwen 7B +0.016.
- **Decomposition (TEP / set H):**
  - Llama 3B: 4-bit pushes the yes/no logit up by about 1 on 100% of calls.
  - Qwen 7B: +0.9 / +1.7 on 78% / 96% of calls, but few of its calls sit near 50/50 (3–4%).
  - Llama 8B: a small push (|Δz| 0.30 on TEP) with no consistent direction on TEP (mean −0.14) but +0.61 on set H;
    63% of its TEP calls sit near 50/50.

**A8 measures p(yes) ≥ 0.5, and that is not the model's grammar answer.** The flip rates here (Llama 3B on TEP: 5.7%)
are far below H5's answer-based gap (+0.32). The same rows show the two disagree:

| set | arm | answer "yes" | p(yes) ≥ 0.5 | agree |
|---|---|---|---|---|
| TEP | Llama 3B 4-bit | 0.935 | 0.057 | **0.122** |
| TEP | Llama 3B 8-bit | 0.626 | 0.000 | 0.374 |
| TEP | Qwen 7B 4-bit / 8-bit | 0.188 / 0.119 | 0.046 / 0.025 | 0.857 / 0.906 |
| TEP | Llama 8B 4-bit / 8-bit | 0.420 / 0.655 | 0.402 / 0.464 | 0.973 / 0.809 |

**Diagnostic probe (not a test; `results/echo/grammar_probe/`, laptop llama-server at the pinned build, 12 TEP
one-word prompts per file):**
- **Without the grammar, Llama 3B answers "No." on 24 of 24 calls** (4-bit and 8-bit).
- Its first token is capitalised: "No" at log-probability −0.03 to −0.58, "Yes" at −0.82 to −3.46.
- **The grammar `root ::= "yes" | "no"` allows only lowercase tokens.** These sit at log-probability −8 to −11, about
  10⁻⁴ to 10⁻⁵.
- Under the grammar, the reply is decided between two tokens the model essentially never wants; 4-bit tips that choice
  toward "yes". `yes_prob` takes the best of every spelling (`Yes` included), so p(yes) reflects the model's own
  capitalised answer, not the grammar's choice.

**What this changes:**
- **H5 / A5 / A6 measure the grammar-constrained answer.** They hold as measured: that is what the agent receives.
  But the **"4-bit makes the checker a yes-man" reading is withdrawn.**
  - The model's own answer stays "No".
  - The effect is a **grammar–tokenizer mismatch (lowercase-only grammar against a model that answers capitalised)**,
    amplified by quantization.
  - It also explains A6's model- and plant-dependent directions.
- **Not affected:**
  - the p(yes)-based measures (reading-test AUCs, per-case picks, H4, A7, A8, the conclusion test);
  - the list-form tests, whose grammar is ID-based.
- **The obvious check, not yet run:** the same TEP one-word test with a case-insensitive grammar (`"yes" | "no" | "Yes" |
  "No"`). If the 4-bit gap disappears, the mechanism is confirmed. It must be fixed by commit before running.

## Amendment A9: does allowing "Yes" / "No" remove the 4-bit gap? (fixed 2026-11-14 about 21:40 by commit, BEFORE any run of it on the Mac)
**Why:** the probe above showed the one-word grammar allows only lowercase `yes` / `no`, tokens the model almost never
wants, while its own answer is a capitalised "No". **If that mismatch is the mechanism behind H5, a grammar that also
allows the capitalised answer should remove the 4-bit gap.** Started on Shubham's instruction ("lets do it on mac 24gb").

**Change:** a new one-word form `per_case_ci`.
- The prompt is byte-identical to `per_case`.
- The grammar is `root ::= "yes" | "no" | "Yes" | "No"` (`YES_NO_CI_GBNF` in `bench/reading_test.py`).
- "Yes" counts as yes.
- Tests: 28 pass; mutations caught 3 of 3 (grammar not sent, capitals dropped, prompt changed).

**Arms:** Gagan's 24 GB Mac, `bench/reading_test_runs.sh` with `TESTS=per_case_ci`, the same files and flags as A4/A6.

| step | arms | set | calls per arm | role |
|---|---|---|---|---|
| 1 | Llama 3B `m1_q4_0`, `m2_q8_0` | TEP | 1,466 | **primary** |
| 2 | the same | set H | 1,354 | reported |
| 3 | Qwen 7B and Llama 8B, 4-bit and 8-bit | TEP | 1,466 | reported |

**Primary (Llama 3B, TEP):** "yes" on wrong cases (answer-based, as H5), 4-bit − 8-bit, under the new grammar; 2,000
episode resamples, seed 20261111.

| reading | rule |
|---|---|
| **the capital-letter grammar removes the 4-bit gap** | the whole interval inside ±0.05 |
| **the gap remains** | ≥ +0.10, interval excluding 0 |
| **undetermined** | anything else |

**Also reported:**
- the agreement between the answer and p(yes) ≥ 0.5 per arm (expected above 0.9);
- the answer yes rates;
- the A4 gap under the old grammar (+0.319) beside the new one;
- set H;
- the other two models.

**Expected, stated before running: removed.**

**Seen before this amendment:**
- the probe (24 calls without a grammar, all "No.");
- **a 7-call pilot of `per_case_ci` on this laptop** (first 2 TEP requests, 4-bit file), run only to check that the
  server accepts the grammar: all 7 answered "No".

Nothing else under the new grammar.

**Limits:**
- One prompt template.
- Only the case of the first letter changes. Other spellings (" yes", "YES") are still not allowed.

### A9b: the same test on the SM8650 NPU (fixed 2026-11-14 about 21:20 by commit, BEFORE any run)
Added under Shubham's standing instruction to keep idle boards working through the list.
- **Board:** SM8650 (`ab8f6592`), the A5 settings: NPU lane, 2 HVX threads, checked in the lane log.
- **Arms:** Llama 3B `npu8650_q4_0` / `npu8650_q8_0`, form `per_case_ci`.
- **Sets:** TEP (primary for this platform, 1,466 calls per arm), then set H (reported).
- **Driver:** `ONLY_CI=1 results/run_h5_npu.sh`, after the SM8650's #7 and #8 queue.
- **Rule:** A9's, read per platform. The old-grammar NPU gap (+0.234, A5) is shown beside it.
- **Expected:** removed.

## Result A9 (Mac; scored 2026-11-14 ~22:55 by the A9 rule; nothing rerun, dropped or re-thresholded)
Gagan's Mac, steps 1–3 pushed `8c195d8`, `d696811`, `c2fbd8b`; 0 error rows. Laptop replays, not NPU. Scores
`results/echo/scores/a9_*.json`.

**Primary (Llama 3B, TEP): "yes" on wrong cases, 4-bit − 8-bit, case-insensitive grammar**

| grammar | 4-bit | 8-bit | gap [95%] |
|---|---|---|---|
| lowercase only (A4) | 0.921 | 0.602 | +0.319 [+0.253, +0.374] |
| **with "Yes"/"No" (A9)** | **0.040** | **0.000** | **+0.040 [+0.020, +0.073]** |

**Reading by the rule: undetermined.** The interval's upper end (+0.073) is outside ±0.05, so "removed" is not met;
"remains" (≥ +0.10) is not met either. The gap fell from +0.319 to +0.040, **an 87% reduction**.

**Also reported:**

| model / set | gap, lowercase grammar | gap, with "Yes"/"No" | reading |
|---|---|---|---|
| Llama 3B, set H | 0.43 vs 0.07 (post hoc) | +0.003 [+0.000, +0.009] | removed |
| Qwen 7B, TEP | +0.064 [+0.030, +0.107] | +0.008 [+0.002, +0.018] | removed |
| Llama 8B, TEP | −0.257 [−0.318, −0.180] | −0.063 [−0.110, −0.005] | undetermined |

- **The answer now equals the model's own preference on 100% of calls, in all 8 arms** (answer "yes" ⇔ p(yes) ≥
  0.5). Every answer is capitalised ("Yes"/"No").
- Under the old grammar, agreement was 12–97%.
- With the new grammar, the 3B answers "yes" on 5.7% (4-bit) and 0.0% (8-bit) of TEP calls, against 93.5% / 62.6%
  before.

**What it means:**
- **The mechanism is confirmed in substance.** Allowing the model's own spelling makes the answer match its own
  judgement everywhere, and removes most of the 4-bit gap: by the rule on set H and for Qwen 7B, 87% on the primary.
- **What is left is a small real 4-bit effect on the model's own judgement:** +0.04 on TEP for Llama 3B, matching
  A8's p(yes) flips (5.7% vs 0%).
- The expected reading ("removed") was **not** met on the primary, by a margin of 0.023 at the interval's upper end;
  it is recorded as undetermined.

## Amendment A10: does the NPU race change the 4-bit effect? Task #12 on `paper_nd/TASKS.md` (fixed 2026-11-15 about 00:45 by commit, BEFORE any run)
**Why:** the 4-bit H5 runs on the NPU used 2 HVX threads, where the SM8650's race is small. At the default thread count
(4 on the SM8650) the race is large: the pinned build was 0.0–0.18% bit-identical, while the 100 µs wait build was
100% / 99.85% (M9-22, read by G). #12 asks whether the race changes the 4-bit effect on the one-word check.
Started on Shubham's instruction ("lets do 12").

**Arms:**
- **Board:** SM8650 `ab8f6592`, NPU lane, **default HVX threads**.
- **Test:** Llama 3B on TEP (1,466 calls per arm), form `per_case_ci` (A9's grammar).

| label | build | file |
|---|---|---|
| `npu8650d_b0_q4_0` | pinned 99b95488c (race present) | 4-bit |
| `npu8650d_w_q4_0` | wait f7a381369 (race removed) | 4-bit |
| `npu8650d_w_q8_0` | wait | 8-bit |
| `npu8650d_b0_q8_0` | pinned | 8-bit |

- **Order:** as listed (B0 q4, W q4, W q8, B0 q8).
- **Validity:** the lane log must show the arm's build.
- **Cooling:** ≤ 35.1 °C and ≥ 10 min.
- **Driver:** `results/run_12_sm8650.sh`.

**Primary measure:** the 4-bit − 8-bit gap in "yes" on wrong cases (as H5) with the race present (pinned) and removed
(wait). The **interaction** is gap_pinned − gap_wait, paired over requests all four arms answered, with 2,000 episode
resamples (seed 20261111). Scorer: `score race` in `bench/reading_test.py` (tests pass; mutations caught 4 of 4).

| reading | rule |
|---|---|
| **the race changes the 4-bit effect** | \|interaction\| ≥ 0.05, interval excluding 0 |
| **no interaction** | the whole interval inside ±0.05 |
| **undetermined** | anything else |

**Also reported:**
- how often the race alone flips an answer: pinned against wait, same file and prompt, per quantization;
- each gap;
- answer and p(yes) agreement.

**Expected (a guess): no interaction.**
- With A9's grammar the answers sit far from 50/50 (Llama 3B's 8-bit answered "yes" on 0% of TEP calls).
- The race moves log-probabilities by about 0.01 nats (m4), which is too little to flip most answers.

**Limits:**
- One model, one set, one grammar.
- One pass per arm, so run-to-run variation of the pinned build is not separated from its level.

## Result A9b, TEP (SM8650 NPU; scored 2026-11-15 ~01:10 by the A9 rule; set H still running)
SM8650 `ab8f6592`, 2 HVX threads, Llama 3B, `per_case_ci`, 1,466 calls per arm, 0 failed. Score
`results/echo/scores/a9b_npu8650_tep.json`.

| grammar (NPU) | 4-bit | 8-bit | gap [95%] |
|---|---|---|---|
| lowercase only (A5) | 0.944 | 0.710 | +0.234 [+0.178, +0.280] |
| **with "Yes"/"No" (A9b)** | **0.083** | **0.003** | **+0.080 [+0.056, +0.117]** |

- **Reading by the rule: undetermined.** The interval is not inside ±0.05, and the point estimate is below +0.10.
- The gap fell by **66%** (Mac: 87%).
- **The answer equals the model's own p(yes) ≥ 0.5 on 100% of calls in both arms**, as on the Mac.
- **What remains is larger on the NPU than on the Mac:** the 4-bit model answers "Yes" on 10.7% of TEP calls (8-bit:
  0.3%), against 5.7% / 0.0% on the Mac. So the genuine 4-bit shift in the model's own judgement is about twice as
  large on this NPU path as on the Mac's Metal path. Not explained; a candidate is the NPU's different arithmetic,
  untested.

### A9c: is the larger remaining 4-bit shift on the NPU caused by the NPU path? (fixed 2026-11-15 about 01:20 by commit, BEFORE any run)
Shubham's instruction ("queue this also"), after A9b found the 4-bit model answering "Yes" on 10.7% of TEP calls on the
SM8650 NPU against 5.7% on the Mac.
- **Arms:** the SM8650's **CPU lane** (`--device none`, 6 threads), the same two files (`cpu8650_q4_0`,
  `cpu8650_q8_0`), form `per_case_ci`.
- **Set:** the **first 150 TEP requests** (CPU calls are slow).
- **Driver:** `results/run_a9c_cpu.sh`, after #12 and before #6c.
- **Primary:** the 4-bit share of "Yes" answers over every case line, NPU (A9b rows) minus CPU, paired over the same
  requests, 2,000 episode resamples (`score platform`; tests pass; mutations caught 3 of 3).

  | reading | rule |
  |---|---|
  | **the NPU path adds the shift** | NPU − CPU ≥ +0.03, interval excluding 0 |
  | **same on both** | the whole interval inside ±0.02 |
  | **undetermined** | anything else |

- **Also reported:**
  - the Mac (A9) on the same requests;
  - the 8-bit shares;
  - the 4-bit − 8-bit gap per platform.
- **Expected (a guess):** "the NPU path adds the shift", with the CPU close to the Mac.
- **Limits:**
  - 150 requests only;
  - the CPU lane differs from the Mac in arithmetic too, so "same as the Mac" is not exact.

**A9b, set H (SM8650 NPU, reported only; scored ~02:05):** 4-bit 0.028 vs 8-bit 0.000 "yes" on wrong cases, gap
**+0.028 [+0.004, +0.074]**. Under the lowercase grammar it was +0.310 [+0.089, +0.570] (A5), so the drop is 91%; the
upper end lies outside ±0.05 (as on TEP). 1,354 calls per arm, 0 failed. Score `results/echo/scores/a9b_npu8650_setH.json`.

## Result A10 / task #12 (SM8650, default threads; scored 2026-11-15 ~04:15 by the A10 rule; nothing rerun, dropped or re-thresholded)
4 arms × 1,466 calls, 0 failed; the lane logs show the builds (pinned 99b95488c, wait f7a381369) and `threads 4, hvx 4`.
Score `results/echo/scores/race_12_npu8650.json`.

| | 4-bit yes on wrong | 8-bit yes on wrong | 4-bit gap |
|---|---|---|---|
| pinned build (race present) | – | – | **+0.083** |
| wait build (race removed) | – | – | **+0.081** |
| **interaction** (pinned − wait) | | | **+0.003 [−0.004, +0.008]** → **no interaction** |

- **The race alone flips the answer** on 0.75% of 4-bit calls and 0.27% of 8-bit calls (pinned vs wait, same file and
  prompt).
- Answer "yes" shares: 4-bit 0.111 (pinned) / 0.108 (wait), 8-bit 0.005 / 0.003.
- Median call 765 / 902 ms (4-bit) and 859 / 1,058 ms (8-bit): the wait costs about 18–23%, as Gagan measured on the
  SM8750.
- **Meaning:** with A9's grammar, the NPU race does not change the 4-bit effect on the one-word check (the expected
  reading). The race moves answers on under 1% of calls, while 4-bit moves them on about 10%. The two effects are
  independent.

**Result A9c (scored 2026-11-15 ~06:00 by the A9c rule; nothing rerun, dropped or re-thresholded).** SM8650 CPU lane,
first 150 TEP requests, 549 calls per arm, 0 failed. Share of "Yes" answers over every case line, paired over the same
requests:

| comparison | shares | difference [95%] | reading |
|---|---|---|---|
| **4-bit, NPU − CPU (primary)** | 0.102 vs 0.122 | **−0.020 [−0.041, +0.000]** | **undetermined** (the CPU says "Yes" slightly *more*) |
| 4-bit, Mac − CPU (reported) | 0.058 vs 0.122 | −0.064 [−0.099, −0.033] | – |
| 4-bit, NPU − Mac (reported, all 400 requests) | 0.107 vs 0.057 | +0.050 [+0.038, +0.064] | – |
| 8-bit, NPU − CPU (reported) | 0.004 vs 0.004 | +0.000 | same on both |

- **The expected reading ("the NPU path adds the shift") did not hold.** The SM8650's CPU shows the larger 4-bit shift
  too, slightly more than its NPU.
- **What differs is the Mac (Metal) against the board (both its CPU and its NPU):** the same 4-bit file says "Yes" about
  twice as often on the board.
- **Not explained.** Candidates, all untested: different arithmetic or kernels on the board's ARM path against the
  Mac's Metal path.
- **On CPU-only H5:** 4-bit − 8-bit "yes" on wrong cases is +0.091 [+0.047, +0.146] (0.095 vs 0.005), as on the board's
  NPU.
- Scores `results/echo/scores/a9c_*.json`.
