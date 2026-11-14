# Findings map: what the agent's LLM does on the phone NPU (Shubham's half)

*As of 2026-11-14 19:00, branch `fe-baseline`. Same layout as Gagan's `paper_nd/FINDINGS_MAP.md` (nd-paper `284f13a`).*

**The paper:** merged with Gagan's "Same Prompt, Different Answer" for MobiSys 2027 (abstract 27 Nov, paper 4 Dec).
This file covers the agent-LLM half: copying, 4-bit, evidence-reading, cost, outside system, energy.

- Every row points to the report or score file that holds its numbers.
- **Data:** the boiler is synthetic, TEP is simulated (Tennessee Eastman), and Cranfield is a real test rig.
- **Where it ran:** "Mac" means laptop replays on Gagan's 24 GB Mac, not NPU results. "NPU" means the QIDK boards
  (SM8650 v75, SM8750 v79), pinned llama.cpp `99b95488c`.
- The run index is `paper_echo/RUN_INDEX.md`.

---

## 0. How to read this

**Type:** **Finding** (what happens), **Cause** (why, including causes ruled out), **Fix** (how to switch it off),
**Method** (how to measure it), **Negative** (pre-registered and did not hold), **Hypothesis** (not tested; never a claim).

**Strength:**

| label | meaning |
|---|---|
| **Strong** | pre-registered and held, and repeated (two platforms, two sets, or two models) |
| **Moderate** | pre-registered once, or post hoc but repeated on new data |
| **Weak** | one observation, post hoc only, or computed in a session without a report |
| **Not known** | not tested |

**Novelty:**
- **New:** no prior report found.
- **Partly known:** the effect is known in general; what we add is the setting, the measurement, or the scale.
- **Known:** cited, not claimed.

**Importance:** for the merged paper's main claims, High / Medium / Low.

---

## 1. The story in four lines

1. In a monitoring agent on a phone NPU, the small LLM **copies the code's top answer** (91–99%) and adds no accuracy.
2. **4-bit, which the NPU needs, makes its yes/no check a yes-man.** It accepts wrong answers 23–38 points more often
   than 8-bit. This was pre-registered and confirmed on the Mac and on the SM8650 NPU.
3. Its ability to tell right from wrong falls about a quarter at 4-bit (AUC 0.83 → 0.75, the same on three platforms),
   but **only for Llama 3B**. Three other models keep it.
4. The model's own evidence-reading is real only on the synthetic boiler. **On TEP and Cranfield it is weak or at
   chance**, and judging cases one by one does not help.

---

## 2. Findings

| # | claim | type | strength | novelty | importance | evidence |
|---|---|---|---|---|---|---|
| F1 | **4-bit yes/no checker accepts wrong cases far more (H5).** TEP Mac 0.921 vs 0.602, **+0.319 [+0.253, +0.374]**; TEP SM8650 NPU 0.944 vs 0.710, **+0.234 [+0.178, +0.280]**. Reported only: Cranfield +0.382 [+0.215, +0.478], set H NPU +0.310 [+0.089, +0.570], set H Mac 0.43 vs 0.07 | Finding | **Strong for Llama 3B** (pre-registered A4/A5, 2 platforms). **Not general (A6):** Qwen 7B +0.064 [+0.030, +0.107] on TEP; Llama 8B −0.257 [−0.318, −0.180] on TEP but +0.259 on set H. The general form is "4-bit shifts the yes-rate by up to ±0.26, direction model- and plant-dependent" | Partly known (quantization and compliance, "Compressed and Compliant?" NeurIPS 2026; arXiv 2602.06181); new on an NPU, as a verifier's yes-bias, pre-registered | **High** | `reports/reading_test_prereg.md` (A4, A5, results); `results/echo/scores/tep_all.txt`, `h5_npu8650_tep.json`, `h5_npu8650_setH.json`, `cranfield_all.txt` |
| F2 | **4-bit reads about a quarter less (Llama 3B).** AUC 8-bit minus 4-bit: Mac +0.072 [0.043, 0.128], SM8750 +0.085 [0.055, 0.143], SM8650 +0.085 [0.056, 0.138]; within episode +0.13 | Finding | **Moderate**: every interval above 0, below the pre-registered +0.10, so "not replicated" as a claim; reported as a measured effect | Partly known | High (pairs with F1) | `reports/echo_4bit_prereg.md` (results, all arms); `results/echo/scores/4bit_H*.json` |
| F3 | **The 4-bit ranking loss is model-specific.** Qwen3 1.7B +0.013, Qwen2.5 7B −0.050, Llama 3.1 8B −0.033: all "keeps the reading" | Finding | **Strong** (pre-registered) | – | Medium: limits F2; F1's generality is tested by A6 | `reports/echo_4bit_prereg.md` |
| F4 | **The 3B copies the code's line 1.** Line-1 share 0.991 (4-bit), 0.913 (8-bit), 0.922 (16-bit); still 0.97 / 0.87–0.89 with the list shuffled | Finding | **Strong** | Partly known (position bias and anchoring); new in an on-device agent with a code-written list | **High** | `reports/echo_replay.md`, `reports/echo_saved.md` |
| F5 | **Accuracy with the model equals accuracy without it** on the board: Cranfield 0.524 / 0.524; TEP 0.475 / 0.477 | Finding | **Strong** | New for this setting | **High** | `reports/echo_stage1_sched.md` (lines 90–92; it cites `af_insights.md`, not on this branch); the TEP pair is on the 16 h board subset with the mock as the no-model arm |
| F6 | **No model of 8 beats the code's line 1:** best 0.419 (Qwen3) against 0.401 | Finding | **Strong** | – | High | `reports/echo_causes_e5_e8.md` |
| F7 | **Copying is about our prompt, not a general habit.** On FaultExplainer (someone else's system, where line 1 carries no information) the 3B does not copy line 1. It does not follow the evidence after a shuffle either, and leans on one favourite cause (IDV 13). Top-3 4–5 of 9 vs a word-match baseline 4 and chance 3.38 | Finding | Moderate (9 faults; no pre-registered outcome fired) | New | Medium | `reports/ext_faultexplainer_prereg.md`, `reports/ext_faultexplainer_baseline_*.md`, `results/ext/` |
| F8 | **The model's evidence-reading is boiler-only.** Set H 8-bit without the belief line AUC 0.805 vs the code's 0.789 (pre-registered). TEP list AUC 0.48–0.65 vs the code's 0.714. Cranfield 0.47–0.63 vs 0.631 (3B at chance) | Finding | **Strong** for "boiler-only" (three sets, rules fixed) | New | High: narrows the claim | `reports/reading_test_prereg.md` (interim, TEP, Cranfield results) |
| F9 | **The model's signal splits by fault family, not by how facts are written.** Tube leak (B) 1.000 vs the code's 0.795; bed/fuel (C) below chance vs 0.84–0.89. Seen on set H, then on the new conclusion-test episodes on the NPU | Finding | **Weak–Moderate** (post hoc twice; 2–6 episodes per family) | New | Medium | `reports/conclusion_test_prereg.md` (result, post hoc); `results/echo/scores/conclusion_npu8650_posthoc.txt` |
| F10 | **The code's list caps what any model can add.** Line 1 right 0.401; retrieval ceiling 0.611; on Cranfield the right case is missing from 64.5% of lists; Cranfield line 1 right 18.4% in the reading set | Cause | **Strong** | – | High: explains F5–F6 | `reports/echo_causes_e1_e3.md`, `reports/echo_causes_e5_e8.md` |
| F11 | **Asking yes/no is about 5× cheaper than ranking on the NPU.** SM8650, Llama 3B 4-bit: one-word 687 ms median (401 + 2 tokens), p95 746 ms; ranking 3,825 ms (741 + 32 tokens), p95 5,049 ms. Mac: ratio 0.25 / 0.21 | Finding (cost) | Moderate (one chip, one session, re-derived from the raw files) | Partly known (prefill vs decode cost) | Medium | `results/npu_timing/` (no report yet); Mac `tep_all.txt` H1 |
| F12 | **"@" garbage at default threads on the SM8750:** 104 of 108 long prompts; 0 of 916 at 2 threads. Gagan's M9-20 (post hoc): a 100 µs wait before the output copy gave 0 "@" in 200 calls | Finding + Fix | **Strong** (the fix), cause Moderate | New | Medium (shared with Gagan) | `reports/ext_faultexplainer_prereg.md` (A2); nd-paper `reports/nd/m9_wait_row_sm8750.md` |
| F13 | **The boards' fuel gauge barely follows load.** All-core CPU step +0.030 W (SM8750, noise 0.024 W), +0.0085 W (SM8650); NPU load 1 Hz, no difference (4,803 samples) | Method (negative) | **Strong** (two boards, fixed PASS rule) | New for QIDK | Medium | `reports/power_probe_build.md`, `results/power_probe/`, `NOTE_FOR_TA_FUEL_GAUGE.md` (project root) |
| F14 | **Fuel-gauge power and energy readings (advisor's instruction).** SM8650: NPU 4-bit and 8-bit one-word, 4-bit and 8-bit ranking, CPU 4-bit one-word. SM8750 (Gagan): NPU 6 and 3 threads, CPU | Finding (energy, as read) | *running at the time of writing* | – | High for the venue | `reports/power_fuelgauge_sm8650.md`, `results/power_fg_sm8650/`; nd-paper `reports/nd/energy_fuelgauge_sm8750.md` |

## 3. Fixes tried

| # | fix | result | strength | evidence |
|---|---|---|---|---|
| X1 | **2 HVX threads** for the "@" garbage (SM8750) | 0 of 916 calls; 1.26–1.28× time | Strong | `ext_faultexplainer_prereg.md` A2; Gagan m9 |
| X2 | Voting across samples / orderings | no accuracy gain | Strong (negative) | `results/echo/scores/e2_vote.json`, `e_vote_all.json` |
| X3 | A hint / confidence gate / calibration | no accuracy gain | Strong (negative) | `e3_hint.json`, `e_hint_all.json`, `reports/echo_causes_e1_e3.md` |
| X4 | **Judge each case alone (one-word check)** instead of ranking | 3B: no gain (set H −0.050 / +0.012; TEP −0.155 / −0.185; Cranfield −0.007 / +0.021). Qwen 7B: +0.065 [+0.025, +0.130] on set H only; TEP −0.125 | Strong (negative for the 3B; the 7B gain does not carry over) | `reading_test_prereg.md` |
| X5 | Rewrite trend facts as conclusions | undetermined, both arms (−0.077, −0.013) | Moderate (negative) | `conclusion_test_prereg.md` |
| X6 | Use 8-bit instead of 4-bit | lowers the yes-bias (F1) and recovers part of F2; costs time on the NPU (one-word median 969 vs 805 ms on the SM8650, hot chip) | Moderate | `reading_test_prereg.md` A5 |

## 4. Pre-registered hypotheses that did not hold

| hypothesis | result | file |
|---|---|---|
| 4-bit loses the reading (Llama 3B, ≥ +0.10) | +0.072 / +0.085 / +0.085: **not replicated** | `echo_4bit_prereg.md` |
| H1: the one-word check keeps the signal at ≤ 1/3 the time | TEP: 4-bit yes, 8-bit no ("partly"); Cranfield: no | `reading_test_prereg.md` A2 |
| H2: the worked example lets the model depart | not confirmed (opposite on 8-bit) | A2 |
| H3: 4-bit defers more | TEP not confirmed (+0.007; both ≈ 1.0); Cranfield rule met (+0.184), report only | A2 |
| H4: weak signal on numeric-only facts (TEP) | not confirmed (0.665 / 0.648 vs code 0.714) | A3 |
| Conclusion form raises the signal | undetermined | `conclusion_test_prereg.md` |
| FaultExplainer: position echo / evidence-following | no outcome fired | `ext_faultexplainer_prereg.md` |
| MMLU: 4-bit loses recall; SQuAD: 8-bit follows the passage more | no 4-bit loss; no difference | `echo_4bit_prereg.md` |

## 5. Methods (for the methods section)

| # | method | why it matters | file |
|---|---|---|---|
| M1 | **Pre-registration with dated human "agreed"**, outcome thresholds, a stated expectation, "nothing rerun or re-thresholded after looking" | every confirmed claim above went through it; near-misses are reported, not hidden | `reports/*_prereg.md` |
| M2 | **Held-out request sets** checked by code (`echo_4bit.py held_out`): set H, TEP run 13, conclusion episodes `dev2_*` | the 4-bit exploratory effect (+0.19) shrank to +0.07 on held-out episodes: the reason for M2 | `echo_4bit_prereg.md`, `reading_cranfield_tep_build.md` |
| M3 | **Episode bootstrap** (2,000 resamples, seed 20261111) | requests within an episode are not independent; a one-episode effect gets a wide interval (tested) | `bench/reading_test.py` |
| M4 | **Reading test:** remove the belief line or the worked example; one-word yes/no per case with p(yes) | separates evidence-reading from copying | `bench/reading_test.py`, `tests/test_reading_test.py` |
| M5 | **Code-only baseline for an outside system** (word overlap) | puts FaultExplainer's 4–5 of 9 against 4 and chance 3.38 | `bench/ext_faultexplainer.py` |
| M6 | **Garbage rule** (a run of 20 identical "@" tokens; arm invalid above 5%) | the SM8750's default setting otherwise scores garbage as wrong answers | `bench/ext_faultexplainer.py` |
| M7 | **Validity probe for the fuel gauge** (30 s idle, 30 s all cores, 30 s idle; PASS ≥ 0.5 W and ≥ 5× noise) | any on-board energy number needs it first | `bench/power_probe.py` |
| M8 | Every new scorer re-derives a headline by a second route and is mutation-checked | `score h5` reproduced the Mac TEP result exactly; 5 of 5 mutations caught | test files |

## 6. Hypotheses and open questions (not claims)

| # | question | status |
|---|---|---|
| Q1 | **Is the yes-bias general across models?** | **Answered by A6 (agreed by Gagan 18:16): no.** Large only for Llama 3B; Qwen 7B small, same direction; Llama 8B reverses by plant |
| Q2 | **Does the yes-bias hold on the SM8750?** | A5 driver and handoff ready (`HANDOFF_H5_NPU.md`) |
| Q3 | **Why does the NPU's 8-bit say yes more than the Mac's 8-bit** (0.710 vs 0.602 on TEP)? | unexplained; candidates: 2-thread variation on v75, different arithmetic; untested |
| Q4 | **Is the yes-bias a shift (offset) or a loss of ranking?** Set H: p(yes) AUC 0.769 vs 0.839, so mostly a shift | a threshold-recalibration test would tell; not built |
| Q5 | **Can a model-or-code rule per fault family beat both?** (F9) | not tested; a similar keep-or-switch rule had a best possible gain of +0.027 (session analysis, no report) |
| Q6 | **Does the agent absorb NPU nondeterminism because it copies?** 92.8% of 263 changed NPU replies kept the same first pick (1,827 pairs) | session analysis 14 Nov, **no report**: recompute before citing |
| Q7 | NPU variation as an uncertainty signal | dead (no gap; session analysis, no report) |

## 7. Results that help Gagan's half

- **F4/C4-style link:** copying is why the agent hides the NPU's variation (Q6; Gagan's m5/m6: the diagnosis changed
  on 7 of 3,559 ticks).
- **F12:** the "@" pitfall is measured on our FaultExplainer runs (104 of 108) and explained by his M9-20.
- **F13/F14:** both halves share the energy situation.

## 8. Where the paper stands (honest)

- **Strong and ours:** F1 (yes-man), F4–F6 (copying, no gain), F8 (boiler-only reading), F10 (the list caps it), the
  negative results (section 4), and the methods (section 5).
- **With Gagan's half** (cause found and a test patch, M9-20), the merged paper has two NPU effects:
  - one explained and fixed at code level (his);
  - one confirmed on hardware (ours, F1).
- **Rough odds:** MobiSys about 30–40%; a workshop very likely.
- **Weak spots a reviewer will hit:**
  - F1 is one model so far;
  - no valid energy number (F13; F14 is a reading as instructed);
  - synthetic boiler data.

## 9. What would make it very strong (ranked by value for the time)

1. **A6 scored** (two more models): F1 becomes "general" or "Llama-specific". About 1.5 h of Mac time, already running.
2. **H5 on the SM8750** (Q2): two NPUs. About 1.5 h, ready.
3. **Q4:** is the yes-bias a fixable offset? If one threshold per model removes it, that is a cheap fix to report.
4. A report for F11 (NPU timing) and Q6 (absorption), so neither rests on session analysis.

## 10. Report index

See `paper_echo/RUN_INDEX.md` for every run, its data folder and its status.
