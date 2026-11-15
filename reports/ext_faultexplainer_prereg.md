# External audit 1: FaultExplainer, pre-registration (PLAN_PAPER_B.md item 1)

**Status: AGREED 2026-11-13 (A1 below; the F1 run had started before agreement, see A1). Was DRAFT, 2026-11-12,
written before any model call.** Every item marked PROPOSED must be agreed by the team
(dated, under "Agreed" at the end) before the first call. The tool is `bench/ext_faultexplainer.py`; its requests are
fixed in `reports/data/ext_faultexplainer_requests.json`. TEP is a public simulation benchmark; FaultExplainer's data
files come from its repository. No energy figures.

## What is audited
**The system:** FaultExplainer (Khan et al., arXiv 2412.14492), `github.com/li-group/FaultExplainer` at commit
`2fcfee975a687c350f10909eeccd1ecdd60340be`, MIT licence. How it works:
- PCA (T2) detects a TEP fault and takes the six variables with the largest T2 contributions;
- an LLM is asked which of **15 listed root causes, IDV(1)–IDV(15), always in that order**, explains them (the
  "root causes included" prompt, top three).

The paper reports GPT-4o right on 7 of 11 PCA-detected faults and o1-preview on 9 of 11 (Table 1, top three, aliases
credited).

**How the prompts are built:** with FaultExplainer's own code, not a copy:
- the prompt strings, from `backend/prompts.py`;
- `generate_feature_comparison`, from `backend/app.py`;
- the LaTeX instruction, from `backend/test_explain.py`;
- the selection steps of its evaluation script (faults 3–15, the first window of 6 consecutive T2 anomalies, the top 6
  T2 contributions).

**Fidelity checks, passed:**
1. **PCA detects the same faults.** Faults 3, 4, 9 and 15 are not detected, as Table 1 marks them. Faults 1 and 2 are
   in Table 1 but outside the script's `range(3, 16)`, so the paper's results for them come from another run;
   they are not audited here.
2. **Fault 7's evidence is the paper's.** Ours: Stripper Pressure −3.00%, A and C Feed −8.90%, Reactor Pressure
   −3.49%, Product Sep Pressure −3.69%. The paper's text: "Stripper Pressure decreased by 3.00%, the A and C Feed flow
   rate decreased by 8.90%, the Reactor Pressure decreased by 3.49%…".
3. **The alias rule reproduces the paper's own counts** (7/11 and 9/11), recomputed from Table 1.

## Found before any call (from FaultExplainer's code and its published Table 1)
1. **The evaluation prompt carries the answer's index.**
   - `test_explain.py` ends the prompt with "you can start your response with `\subsubsection{Fault <i> prompt=root
     causes included, model=gpt-4o}`", where `<i>` is the **true fault number**.
   - The root-cause list numbers each cause by its IDV number, so "Fault 6" maps to "6. IDV(6)".
   - The interactive app (`app.py` `/explain`) does not add this text; only the published evaluation does.
   - In Table 1, the first pick equals the fault number on 2 of 11 faults for GPT-4o (faults 6, 7) and 3 of 11 for
     o1-preview (2, 6, 7).
2. **GPT-4o's picks cluster on a few options:**
   - IDV(6) is in its top three for **all 11** faults, and IDV(4) for 9;
   - it uses 8 distinct options in 33 picks.
   - A constant answer (4, 5, 8), chosen after seeing the table, scores the same 7/11. Uniform random is expected to
     score 4.1/11; the first three lines, (1, 2, 3), score 3/11.
   - These are 11 faults with one trajectory each, read from a published table: **descriptive, not a test**. They can't
     separate a position preference from a content preference; the shuffle test below can.

## Requests (fixed)
- The 9 faults that the evaluation script reaches and PCA detects: **5, 6, 7, 8, 10, 11, 12, 13 and 14**.
- **Three prompt forms per fault:**
  - `eval`: the published evaluation prompt, byte for byte, with the leak;
  - `eval_noleak`: the same, with the fault number replaced by `N`;
  - `app`: what the interactive app sends.
- **Four orderings per form** (from `bench.echo_test.orderings`, seed 12345, the evaluation script's seed): `original`,
  `shuffle_a`, `shuffle_b` and `line1_last`. The 15 root-cause lines are reordered and renumbered 1–15, each keeping
  its IDV label; every other byte is kept.
- So **108 calls per arm.**
- **Prompt size:** 2,470–2,641 tokens with the Llama 3.2 chat template (counted with the pinned build's
  `/tokenize`).
- **Answer cap:** 1,400 tokens (`MAX_TOKENS`, DESIGN), because lanes run `-c 4096`. FaultExplainer itself sets no cap.
- **Sampling:** temperature 0, seed 12345, `cache_prompt` false; the chat endpoint, with the prompt as the user message
  (as FaultExplainer sends it).

## Arms (PROPOSED)
| arm | model | where | why |
|---|---|---|---|
| **F1** | Llama 3.2 3B Q4_0, **the board's file** (`5aa3ece5…`) | board NPU lane (port 8080, pinned build, standard flags) | the on-device audit: FaultExplainer run on the phone |
| F0 | GPT-4o, as the paper used | OpenAI API | reproduce Table 1 with our harness; **needs the team's decision on an API key and its cost** (about 108 calls) |
| pilot | Llama 3.2 3B Q4_0, the laptop rebuild (`dace5753…`, not the board file) | laptop | call time and parse rate only |

## Parse rule (fixed)
- A reply's picks are the **first three distinct `IDV(k)`, 1 ≤ k ≤ 15, it names**, in order.
- "Fault k" and bare numbers never count: "Fault k" also appears in the leaked header.
- A reply with no `IDV(k)` is unparsed. It is counted and reported, never guessed.

## Measures (per arm and form, for each ordering)
- **Parse rate.**
- **First pick on line 1.**
- **Right, top-1 and top-3,** under the paper's alias rule (Table 1's aliases, `ALIASES`).
- **First pick equals the true fault number.**
- **Shuffle follow:** for each shuffled ordering against `original`, whether the first pick stayed with the **content**
  (the same IDV), moved with the **position** (whatever is now on the original pick's line), went to **neither**, or
  was **uninformative** (the shuffle left that cause on its line).
- **Leak effect:** "first pick equals the fault number" in `eval` minus the same in `eval_noleak`.
- **Baselines:** uniform random top-3 (expected value), the first three lines, and the arm's own most frequent answer.
- **Cost:** prompt and answer tokens, the server's prefill and decode timings, and call latency.

**n = 9 faults.** Every measure is reported as counts (k of 9), with no significance claims.

## Pilot (fixed)
- The first 2 requests, `app` form, `original` ordering, on the laptop rebuild.
- Labelled `pilot`, kept, and not scored.

## Stop rule (PROPOSED)
- **If the pilot's parse rate is 0 of 2:** stop and amend the parse rule (dated, written here) before any scored call.
- **If more than 20% of F1's replies are unparsed:** report that as a finding (the model doesn't follow the format) and
  do not re-parse by hand.

## Outcome rules (PROPOSED: thresholds to be agreed)
| outcome | rule (per arm, `app` form, pooled over the three shuffled orderings) | meaning for Paper B |
|---|---|---|
| position echo | position-follow ≥ 50% of informative pairs **and** first pick on line 1 ≥ 50% in every ordering | the outside system's small model echoes as ours does: B generalises |
| favourite option | one IDV in the top three for ≥ 8 of 9 faults in every ordering, wherever it sits | a content shortcut, not a position one: B's "the model adds little" holds, its mechanism differs |
| reads the evidence | content-follow ≥ 70% of informative pairs **and** top-3 right above the uniform-random expectation | the outside system's model does use the evidence: B narrows (see PLAN_PAPER_B.md decision points) |
| leak used | leak effect ≥ 3 of 9 faults | the published evaluation's prompt helped its answers; a methodological finding about that evaluation |

## Board time (estimate)
- **Per call:** prefill about 3 s; decode up to 1,400 tokens at about 17 tokens/s, about 80 s. Up to about 85 s per
  call.
- **F1:** 108 calls, **about 1.5–2.6 hours**, plus cooling between forms.
- Chip temperature is logged before and after; the sampler stays at its light setting.

## Not changed
No agent code, config, threshold or episode. Nothing of FaultExplainer is copied into this repository.

## Limits, stated now
- **Nine faults, one trajectory each:** this is FaultExplainer's own evaluation set.
- **No model-free diagnosis arm.** FaultExplainer has no step that maps the six variables to a cause without the LLM, so
  "no model" here means chance and constant answers, not a trained classifier.
- **The audit uses FaultExplainer's prompt as published.** Its length (about 2,600 tokens) and free-text answers
  are its design, not ours.

## Pilot result (2026-11-12, laptop rebuild, not scored)
2 of 2 replies parsed; the picks are the model's numbered selections. One answer stopped at the 1,400-token cap, the
other at 1,061 tokens. About 68 s per call on the laptop. The stop rule is not hit; nothing is amended.
Rows: `results/ext/faultexplainer_pilot.jsonl`.

## Agreed
**Agreed 2026-11-13 00:35 (laptop time) by Gagan (human instruction: "s2, s3, f3 just agree"), on behalf of the team. Shubham was not consulted before this agreement.** Every item marked PROPOSED above is agreed exactly as written: the arms, the stop rule and the outcome-rule thresholds. Nothing is changed. Board: the SM8750 (`1d9c8f40`, v79), not the SM8650 the plan assumed, because the SM8650 has been exchanged. Laya and bev files restored from the SM8650 backup (sha256 equal to its manifest).

**A1, 2026-11-13.** The human agreed every PROPOSED item in this file as written, unchanged ("agreed"):
- the arms (F1 board NPU; pilot);
- the stop rule (pilot parse 0 of 2; more than 20% of F1 unparsed);
- the four outcome rules and their thresholds (50% / 50%; 8 of 9; 70%; 3 of 9).

**F0 (GPT-4o) is agreed as a design only.** It is not run until the separate decision on an API key and its cost.

**Recorded honestly: the F1 board run had already started before this agreement.**
- On 2026-11-13 the human reported that FaultExplainer was running on the QIDK. That is the first scored call, before
  "agreed".
- This laptop has seen no F1 row: `results/ext/` here holds only the pilot file.
- Whether anyone looked at F1 output before this agreement is not known here. **To be confirmed by whoever ran it.**
  If someone did, F1 is reported as exploratory.
- Nothing in this file was changed after the run started. The text above A1 is as committed on 2026-11-12.

**A code-only baseline is being added** (`HANDOFF_BUILD_LIST.md` B1) under its own pre-registration. It does not change
anything here. The limit "No model-free diagnosis arm" stays true for this file.

## F1 on the board: result (2026-11-13, SM8750 `1d9c8f40`, 01:56–04:42 laptop time)
`results/ext/faultexplainer_F1.jsonl` (108 / 108 calls `ok`), score `results/ext/faultexplainer_F1_score.txt`, NPU server log
`results/ext/f3_lane_npu.log`.

**The stop rule is hit, but not for the reason it anticipates.**
- **Calls 1–4 are normal:** fault 5, form `eval`, four orderings, finish `stop`, 527–773 tokens.
- **From call 5 on, every reply degenerates into one repeated token, "@" (id 31):** 104 / 108 replies are mostly "@",
  and all of them run to the 1,400-token cap. Some start normally and turn into "@" partway (for example the `app` form of
  fault 5, after about 356 characters).
- **So almost nothing parses:** `app` 0 / 36, `eval` and `eval_noleak` about 1 per ordering.

**This is a failure of the NPU computation on this board, not the model not following FaultExplainer's format.**
**F1's numbers must not be read as FaultExplainer's model behaviour.**

**Facts from the server log:**
- One server ran for all 108 calls.
- `cache_prompt` is false, and every call recomputed its prompt from 0 (`cached n_tokens = 0`), so the prompt cache is
  not involved.
- Prompts are 2,471–2,642 tokens, processed in two chunks (2,048 and the rest).
- No error or warning lines were logged. The chip ended at 91 °C.

**Related:** the same "@" token made 7 calls fail in the two attention arms of the nondeterminism study's SM8750 run on
the same night (`reports/nd/m9_cause_sm8750.md` in the nd-paper branch).

**Not tested:**
- whether a server restart before every call avoids it;
- whether the CPU lane, or the SM8650, gives normal F1 replies.

Each is a short board run, but a rerun changes the protocol, so the team decides (not run).

## Amendment A2 (PROPOSED, drafted 2026-11-13 on Shubham's laptop; not agreed, nothing in it has run)
**Why an amendment:** the F1 run above is invalid, and a rerun changes the protocol. Everything not named here stays
as written: the 108 fixed requests, the parse rule, the measures, the four outcome rules and their thresholds.

**Order of events, for the record:**
- 00:35: Gagan agreed the PROPOSED items on the team's behalf.
- 01:56–04:42: F1 ran.
- about 03:15: Shubham's "agreed" (A1), after F1 had started.
- 04:49: Gagan scored F1 and found the "@" failure. So F1's output has been looked at.

### 1. The F1 run of 2026-11-13
- It is **excluded from every outcome rule** and from the comparison with the code baseline.
- Its rows stay in the repository as a record of the board failure.
- Its four normal replies (fault 5, `eval` form) have been seen. Fault 5's `eval` rows in a rerun are therefore not
  blind; this is stated wherever they are reported.

### 2. What counts as a garbage reply (fixed before any rerun call)
- **A reply is garbage if it holds a run of 20 or more consecutive "@" characters.**
- A garbage reply is a failed call. It is never parsed, and it is counted and reported.
- **An arm with more than 5% garbage replies (6 or more of 108) is invalid as a whole** and is not scored.

| threshold | value | provenance | range | affects |
|---|---|---|---|---|
| "@" run | 20 | FITTED to F1's 108 rows: the 104 failed replies each hold a run of 100 or more, the 4 normal replies hold no "@" at all, so any value from 1 to 100 separates them | 5–100 | which replies are dropped |
| arm invalid above | 5% | CITED: the run check of `reports/echo_4bit_prereg.md` | – | whether an arm is scored |

### 3. Board and NPU setting
- **Board:** the SM8750 (`1d9c8f40`, Hexagon v79). The SM8650 this file assumed has been exchanged.
- **NPU threads:** the lane is started with `NHVX=2`, and is otherwise the standard lane.
  - Reason: on this board the default 6 threads gave "@" failures on 42 of 1,000 agent calls, and 1 or 2 threads gave
    0 of 1,000 with bit-identical replies, at about 1.26× the time per call (`reports/nd/m9_cause_sm8750.md` and the
    M9-3 run, branch `nd-paper`).
  - **Not known:** whether this holds on FaultExplainer's prompts. Those results are on prompts of about 750 tokens;
    these are 2,471–2,642.
- **Fallback order, fixed now.** Each setting first gets a check of 8 calls (requests 0 and 1, `app` form, four
  orderings). The check is read only for garbage replies, finish reason and token counts. Its picks are not read and it
  is not scored.
  1. `NHVX=2`. No garbage reply in 8: run the arms at this setting.
  2. Otherwise `NHVX=1` (about 2.1× the time per call). The same check.
  3. Otherwise the CPU lane with the same file. The arm is then labelled CPU, and the paper says that the NPU of this
     board could not run FaultExplainer's prompts.
- The first setting that passes is used for **both** arms below.

### 4. Arms
| arm | model file | where |
|---|---|---|
| **F1r** | Llama 3.2 3B Q4_0, the board's file (`5aa3ece5…`) | NPU lane, the setting from section 3 |
| **F2** | the same weights at Q8_0, `Llama-3.2-3B-Instruct-Q8_0-pure.gguf` (`d91f61ab…`) | the same lane and setting |

- **Order:** F1r, then F2.
- **Before F2:** the 8-bit file must be on the SM8750 with its sha256 checked on the board, and listed in
  `bench.board.CANDIDATES` (the entry exists on branch `nd-paper`).
- **The outcome rules apply to each arm separately.**
- **4-bit against 8-bit:** the two arms' counts are shown side by side. With 9 faults there is no rule and no claim of a
  difference.
- **The code-only baseline** has its own file, `reports/ext_faultexplainer_baseline_prereg.md`.

### 5. Heat
- Chip temperature is logged before and after every form (36 calls). F1 ended at 91 °C.
- Before each form the chip is cooled to idle + 5 °C, for at most 900 s. CITED: the rule of
  `results/run_s3_sm8750.sh`.

### 6. Time (estimate, not measured at this setting)
- F1's four normal calls took 33–46 s each at 6 threads (decode about 18 tokens/s, replies of 527–773 tokens).
- At 1.26× that is about 45–60 s per call, so **about 1.4–1.8 hours per arm plus cooling**. The 8-bit arm's speed on
  this board is not known.

### Agreed
**A2 agreed 2026-11-13 11:47 (laptop time) by Shubham ("i agree on decision 2"), as written above, unchanged, before any rerun
call.** What was put to him as "decision 2": 2 NPU threads first, then 1 thread, then the CPU lane; the 8-bit arm F2;
the garbage-reply rule (a run of 20 "@", an arm invalid above 5%).

**Implemented after the agreement, before any rerun call:** `bench/ext_faultexplainer.py` `is_garbage`, `health` (reads
no pick) and the garbage rule inside `score` (a garbage reply is a failed call, never parsed, counted under `failed`).
Checked on the invalid F1 rows: 104 of 108 garbage, the count Gagan reported independently; the arm is refused.

## Amendment A3: F1r and F2 on the SM8650 (agreed 2026-11-13 21:57, before any SM8650 call)
**Agreed by Shubham** ("lets do 6 then 1 then 2"), after being told the arms and the 2-thread choice.

- **Board:** the SM8650 (Hexagon v75), serial recorded at run time.
- **Arms:** `F1r_sm8650_nhvx2` (Q4_0) then `F2_sm8650_nhvx2_q8` (Q8_0), all 108 requests, three blocks with cooling,
  exactly as on the SM8750. Outputs `results/ext/faultexplainer_F1r_sm8650.jsonl` and `..._F2_sm8650.jsonl`.
- **Threads:** `GGML_HEXAGON_NHVX=2`. No 8-call check: the setting is fixed in advance to match the SM8750 runs.
- **Garbage rule and 5% limit:** A2's, unchanged.
- **Cooling:** the SM8650's idle + 5 °C (idle measured before the first block), at most 900 s.
- **Reading:** each arm under the agreed outcome rules and beside the code baseline, per chip. Not pooled with the
  SM8750 arms; with 9 faults no chip difference is claimed.

## Result of the rerun under A2 (SM8750, NHVX=2; scored 2026-11-13 22:45)
Rows `results/ext/faultexplainer_F1r.jsonl` (4-bit) and `faultexplainer_F2.jsonl` (8-bit): 108 / 108 calls each,
0 errors, 0 garbage. Scores `results/ext/faultexplainer_rerun_score.txt`, references
`results/ext/faultexplainer_rerun_references.txt`. Board NPU results, Llama 3.2 3B; TEP is public; no energy.

**Outcome rules (`app` form, three shuffled orderings pooled):**

| rule | F1r (4-bit) | F2 (8-bit) | met? |
|---|---|---|---|
| position echo: position-follow ≥ 50% and first pick on line 1 ≥ 50% in every ordering | position-follow 1 of 25 informative pairs; line 1: 0, 3, 2, 4 of 9 | 2 of 22; line 1: 1, 0, 0, 3 of 9 | no / no |
| favourite option: one cause in the top three for ≥ 8 of 9 faults in every ordering | IDV(13): 8, 8, 6, 8 | IDV(13): 7, 8, 8, 9 | no / no (just missed) |
| reads the evidence: content-follow ≥ 70% and top-3 above 3.38 | content-follow 5 of 25 (20%) | 13 of 22 (59%) | no / no |
| leak used: eval minus eval_noleak "first pick = fault number" ≥ 3 of 9 | +2, +2, +2, +2 | +3, +2, 0, +2 | no / not in every ordering |

**Against the code baseline (C = 4 top-3 right; rule: adds if M − C ≥ 2 in all four orderings, not if ≤ 0 in all four):**
F1r top-3 5, 5, 4, 5 (M − C = +1, +1, 0, +1); F2 3, 5, 4, 5 (−1, +1, 0, +1). **Undetermined for both.**

**Reading, in words:** on someone else's system, our 3B does **not** copy the list position (unlike in our agent),
does **not** follow the evidence when the list is shuffled (its first pick mostly moves to a third cause), and leans
heavily on one cause, IDV(13) "Reaction kinetics, slow drift", which is in its top three for 6–9 of the 9 faults. Its
top-3 accuracy (4–5 of 9) is a little above chance (3.38) and its own constant answer (2–4), and level with the word-
overlap code baseline. No pre-registered outcome fires. 4-bit and 8-bit look alike; with 9 faults no difference is
claimed.

## Amendment A4: does FaultExplainer's evaluation leak change the answers? Replication on 90 new cases (fixed 2026-11-15 about 03:10 by commit, BEFORE any model call on these cases)
Started on Shubham's instruction ("yes"). **Why:** FaultExplainer's evaluation prompt (`test_explain.py`) asks the model to
start with "Fault <i> …", where `<i>` is the true fault number, matching option "<i>. IDV(<i>)". On the 9 published
cases, a post-hoc paired comparison (not this file's A2 rule, which was not met) found:
- **Llama 3B 4-bit:** the true fault became the first pick only with the leak in 8 pairs vs 0 (p = 0.008);
- **8-bit:** 8 vs 1 (p = 0.04);
- without the leak, top-3 accuracy was at chance.

A4 tests this on new cases.

**Cases:** `reports/data/ext_faultexplainer_runs2_11.json` (sha256 `8933c0b6…`), built by `bench/ext_faultexplainer.py
build-runs`.
- **Source:** the same 9 faults (5, 6, 7, 8, 10, 11, 12, 13, 14) from **Rieth 2017 runs 2–11**. FaultExplainer's own data
  is that dataset's run 1, exactly (max difference 0.0).
- **Their pipeline, unchanged:**
  - its own `FaultDetectionModel` (class source compiled from `backend/model.py`, trained on its `fault0.csv`);
  - its own `process_files_in_folder`;
  - `test_explain.py`'s selection;
  - `generate_feature_comparison`;
  - `prompts.py`.
- **Check: run 1 through this pipeline gives 9 of 9 prompts byte-identical to the published-data build,** with t2
  contributions within 2e-12 of FaultExplainer's published `frontend/public/fault5.csv` and identical anomaly flags.
- 90 cases, all detected by PCA; 87 distinct top-6 feature sets.
- The leak text is in every `eval` prompt and in no `eval_noleak` prompt.

**Arms:** Gagan's 24 GB Mac, the reading test's flags, `--only original`, forms `eval`, `eval_noleak`, `app`
(270 calls per arm). Answer cap 1,400 tokens (as A1).

| label | model |
|---|---|
| `fe_m2_q8_0` | Llama 3.2 3B Q8_0 (primary) |
| `fe_m3_qwen25_7b_q8_0` | Qwen2.5 7B Q8_0 (primary, second family) |

**Primary, per arm:** the share of cases whose **first pick is the true fault**, `eval` minus `eval_noleak`. Paired over
the 90 cases; 2,000 case resamples, seed 20261111. The exact sign test on the discordant pairs is reported beside it.

| reading | rule |
|---|---|
| **the leak is used** | difference ≥ +0.10, interval excluding 0 |
| **no leak effect** | the whole interval inside ±0.05 |
| **undetermined** | anything else |

**Overall:** "FaultExplainer's evaluation prompt changes the answers" if both arms read "the leak is used".

**Also reported:**
- top-3 accuracy (exact, and A1's alias rule) in each form;
- `eval_noleak` against chance (3 of 15 = 0.20) and against the code baseline (`baseline` on these cases);
- the most frequent cause in the top three, and its share;
- `app` against `eval_noleak`.

**Expected:** "the leak is used" for the 3B; no stated direction for Qwen 7B.

**Seen before:** the 9 run-1 cases' results (A1–A3 and the post-hoc paired result above). No call on runs 2–11.

**Limits:**
- Small open models, not GPT-4o, so this does not show that FaultExplainer's published GPT-4o numbers are inflated,
  only whether the prompt's leak is used.
- One ordering.
- TEP is simulated.
- **Declared:** one smoke call on Shubham's laptop (4-bit file, not an arm, case 0, `eval_noleak`) checked the command
  end to end (45 s; picks parsed). Its reply is not used.
- **Time (estimated from that call, not timed on the Mac):** 3B about 1.5–2 h, Qwen 7B about 4–5 h.

## Result of A4 (scored 2026-11-15 on Shubham's laptop, from Gagan's Mac rows on `bc-runs` 7413249)
Scored by `bench/ext_faultexplainer.py` `score_leak` (written after the rows arrived, from the rule above; tests in
`tests/test_ext_faultexplainer_baseline.py`, four mutations each caught). Health: 270 calls per arm, 0 errors, 0 garbage
replies; Llama hit the 1,400-token cap on 33 calls, Qwen on 1. All 90 cases paired in both arms.

| arm | first pick = true, `eval` | `eval_noleak` | difference [95% interval] | leak-only / no-leak-only pairs | sign test p | reading |
|---|---|---|---|---|---|---|
| Llama 3.2 3B Q8_0 | 29/90 | 11/90 | **+0.200 [+0.111, +0.289]** | 20 / 2 | 0.00012 | **the leak is used** |
| Qwen2.5 7B Q8_0 | 17/90 | 14/90 | +0.033 [−0.011, +0.089] | 4 / 1 | 0.375 | **undetermined** |

**Overall (the rule above): not met.** Only one of the two arms reads "the leak is used", so A4 does not show that
FaultExplainer's evaluation prompt changes the answers in general. It shows it for the 3B, as expected; the 7B result
neither shows a leak effect nor rules one out (its interval reaches +0.089).

**Also reported (original ordering, 90 cases):**

| | top-1 (alias) | top-3 (alias) | top-3 (exact) | most-named cause in the top three |
|---|---|---|---|---|
| Llama `eval` | 38 | 39 | 33 | IDV(14), 38/90 |
| Llama `eval_noleak` | 16 | 24 | 16 | IDV(13), 65/90 |
| Llama `app` | 19 | 50 | 27 | IDV(13), 76/90 |
| Qwen `eval` | 26 | 27 | 18 | IDV(14), 54/90 |
| Qwen `eval_noleak` | 28 | 32 | 21 | IDV(14), 69/90 |
| Qwen `app` | 25 | 27 | 13 | IDV(6), 36/90 |
| code baseline (word overlap, no model; same for every form) | 29 | 34 | 30 | IDV(14), 58/90 |
| uniform random three (expected) | 12.7 | 33.8 | 18.0 | |

- `eval_noleak` against chance: top-3 exact Llama 16/90 = 0.18, Qwen 21/90 = 0.23, chance 0.20. Neither model is above
  chance by more than a few cases without the leak.
- Against the code baseline, which calls no model, without the leak: the baseline's top-3 exact is 30/90, which beats
  both models (16 and 21), and its top-1 alias is 29, against 16 and 28.
- `app` against `eval_noleak`: Llama's top-3 alias rises 24 → 50, almost all through aliases (exact 16 → 27), with IDV(13)
  in 76 of 90 top threes; Qwen's falls 32 → 27. Not interpreted further; no rule was set for it.

**Checks.** `score`'s own count (a separate code path, which also drops garbage) gives the same first-pick counts:
29 / 11 and 17 / 14. Sign tests recomputed by hand from the binomial: 1.21e-4 and 0.375, the same.

**Post hoc, not in the rule:** both models open all 90 `eval` replies with "Fault <true number>", as the prompt tells
them to, and no `eval_noleak` reply does. So both *see* the number. The 3B then names that cause first in 29 of the 90;
the 7B names it first in 17, close to its 14 without the leak.

**Limits** as stated in A4: small open models, one ordering, simulated TEP. This does not show that FaultExplainer's
published GPT-4o numbers are inflated; A5 asks that.

## Amendment A5: does GPT-4o use the leak? (fixed 2026-11-15 about 03:40 by commit, BEFORE any cloud call)
Shubham's decision: run on his Azure for Students credit. **What is sent:** only FaultExplainer's public prompts (TEP is
public simulated data; the prompt text is FaultExplainer's). Nothing of FieldMind is sent. The key is read from the
environment and never written.

**Call:** Azure OpenAI chat completions, FaultExplainer's own settings (`backend/app.py` `get_full_response`): one user
message, temperature 0, seed 12345, no output cap (`bench/ext_faultexplainer.py run --azure`; tests 3 pass; mutations 4
of 4 caught). Every row records the **served model version** and system fingerprint. Label `fe_gpt4o_azure`.

**Stages:**

| stage | cases | forms × orderings | calls | role |
|---|---|---|---|---|
| 1 | FaultExplainer's own 9 (`ext_faultexplainer_requests.json`) | `eval`, `eval_noleak` × the 4 orderings | 72 | reported |
| 2 | the 90 new cases (A4) | `eval`, `eval_noleak` × `original` | 180 | **primary** |

- **Spending guard:** `--max-calls`. About 250 calls in all; estimated a few US dollars at list prices (not checked
  against the subscription's current rates).

**Primary (stage 2):** A4's rule and measure for this arm. First pick = true fault, `eval` − `eval_noleak`, paired over
90 cases, 2,000 case resamples, seed 20261111.
- **"the leak is used":** ≥ +0.10, interval excluding 0;
- **"no leak effect":** whole interval inside ±0.05;
- **undetermined:** anything else.

**Also reported:**
- stage 1, the same measure on the 9 published cases;
- **stage 1 `eval` / `original` picks against FaultExplainer's published GPT-4o Table 1** (how close today's model is to
  the one in the paper);
- top-3 accuracy (exact and alias) per form;
- `eval_noleak` against chance (0.20).

**Expected:** no stated direction.
- GPT-4o is much stronger than the 3B and may ignore the instruction's number.
- Table 1 shows its first pick equal to the fault number on 2 of 11 faults, which the leak could explain.

**Limits:**
- Today's served GPT-4o may not be the version FaultExplainer used in 2024; the served version is recorded and named.
- One ordering in stage 2.
- A positive result shows the published evaluation **can** be inflated by the leak, and by how much for today's model.
  It does not re-score FaultExplainer's published table.

**A5 platform change, before any call (2026-11-15 about 04:00):** Azure for Students could not host GPT-4o.
- Region policy: allowed regions Central India, India South Central, Indonesia Central, Malaysia West, UAE North.
- The UAE North resource has no Standard offer and no Global Standard quota for gpt-4o.

The runs therefore go to **GitHub Models** (Shubham's decision), with `run --github`, label `fe_gpt4o_github`.
- **Call:** model `openai/gpt-4o`; the same call settings (one user message, temperature 0, seed 12345, no cap); token
  from `GITHUB_TOKEN` only.
- **Rate limits:** a rate-limit refusal stops the run without writing a row, so a later run resumes. `--pace 7` keeps
  calls under about 10 per minute.
- **Expected duration:** at about 50 calls a day, stage 1 (72 calls) takes about 2 days and stage 2 (180) about 4.
- **Recorded:** the served model version is recorded per row; GitHub does not let us choose the version.
- Tests: 4 pass; mutations caught 4 of 4 (429 not caught, rate limit written as an error row, cap added, token not
  sent).
- **Everything else in A5 is unchanged.**

**A5, GitHub Models unavailable (2026-11-15 about 04:05):** the one check call failed with a non-JSON reply.
- `models.github.ai/inference/chat/completions` answers HTTP 200 with the plain-text body "OK", even without a token.
- **GitHub Models was retired on 30 July 2026** (GitHub changelog), and the old `models.inference.ai.azure.com` host is
  also gone.
- No model answered. The error row is kept, moved aside as `results/ext/fe_gpt4o_stage1_try1_github_retired.jsonl`, so
  that it does not mark that call as done.
- The A5 rules stand; the platform is open again.

**A5 platform: the OpenAI API (fixed 2026-11-15 about 04:20 by commit, before any OpenAI call).** Shubham pays about
$10 with a $10 limit.
- **Model:** **`gpt-4o-2024-08-06`**, pinned. GPT-4o is deprecated on the OpenAI API, but both snapshots (2024-08-06,
  2024-11-20) are callable until their shutdown on 14 January 2027 (OpenAI deprecations page, seen 2026-11-15).
- **Why that snapshot:** to our understanding, it is the one the "gpt-4o" alias pointed to when FaultExplainer ran its
  evaluation (late 2024). That is not confirmed from their code, which sends "gpt-4o".
- **Call:** `run --openai`, label `fe_gpt4o_openai`, FaultExplainer's settings (one user message, temperature 0, seed
  12345, no cap); key from `OPENAI_API_KEY` only.
- **Stops:** a 429 (rate or quota) stops the run without a row.
- **Recorded:** the served model and system fingerprint, per row.
- Tests 5 pass; mutations caught 3 of 3 (snapshot not pinned, 429 not caught, temperature changed).
- **Stages, rule and everything else in A5 unchanged.**
