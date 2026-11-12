# nd module 8b / GSM8K repeat test (long maths replies) — report

## Status
DONE. GSM8K repeat test, Llama 3.2 3B (`Llama-3.2-3B-Instruct-Q4_0-pure-embq8.gguf`, sha256 `5aa3ece5…`), pinned build
`99b95488c`, NPU and CPU lanes, 100 questions × 5 repeats × 2 sessions per lane: 2,000 / 2,000 calls ok. Public questions,
not plant data. No energy figures. Data are in `results/nd/m8b_gsm8k/`, and the commands are in `commands.txt` there. This report
was written 2026-11-12 from the existing data; nothing was rerun.

## Setup
- **Questions:** GSM8K test split (openai/grade-school-math, MIT), `test.jsonl` sha256 `3730d312…`. Seed-0 sample of 300
  from 1,319 (`bench/nd_gsm8k.py select`). The first 100 (ids 0–99) were chosen on cost alone after a 3-call NPU timing pilot
  (about 6 s per call), before any scored run (`reports/data/nd_gsm8k100_requests.json`, field `subset`).
- **Prompt:** zero-shot, asking for the final line `#### <number>`. No grammar. Temperature 0, seed 0, `cache_prompt` false,
  answer cap 256 tokens (`ANSWER_CAP`, DESIGN, range 128–512).
- **Lanes:** standard lanes (`-c 4096 -np 1 -fit off --cache-ram 0 -lv 4`; NPU `--device HTP0 -ngl 99`, CPU `--device none
  -ngl 0 -t 6`). One lane at a time.
- **Sessions (laptop time):** NPU s1 2026-11-10 11:46–12:51, s2 13:03–14:06; CPU s1 2026-11-10 20:09–21:24, s2 2026-11-11
  08:02–09:16. A session is one lane start, then 5 passes over the 100 questions.

## Results
`bench.nd_gsm8k score`, all four files together (pairs = all 45 pairs of the 10 calls per question, within and across
sessions).

| | NPU | CPU |
|---|---|---|
| pairs with different text | 533 / 4,500 (11.8%) | 198 / 4,500 (4.4%), all from one window, see below |
| within s1 / within s2 | 125 / 1,000, 120 / 1,000 | 88 / 1,000, 0 / 1,000 |
| questions with more than one reply | 28 / 100 | 22 / 100 |
| pairs with a different final number | 158 / 4,500 (3.5%) | 27 / 4,500 (0.6%) |
| within s1 / within s2 | 35 / 1,000, 34 / 1,000 | 12 / 1,000, 0 / 1,000 |
| questions whose final number changes | 9 | 3 |
| questions both right and wrong | 7 | 2 |
| consecutive right→wrong / wrong→right (run order) | 11 / 15 | 2 / 0 |
| accuracy per pass (10 passes) | 0.69–0.73 | 0.69–0.71 (0.71 on s1 pass 0, 0.69 on the other 9) |
| median reply length (chars) | 462 | 441 |
| median first differing character | 241 (0.45 of the reply) | 182 (0.36) |
| replies cut at the 256-token cap | 19 / 1,000 | 10 / 1,000 |
| replies without a `####` line | 94 / 1,000 | 89 / 1,000 |
| accuracy with the last number in the reply as the answer | 0.779 | 0.761 |

Every text-differing pair whose final number differs is counted in both rows, and no pair has the same text but a different
number. Full output is in `bench.nd_gsm8k score` (rerun command in Verification).

- **NPU, the 9 questions whose final number changes** (10 calls in run order, R = right, W = wrong; `?` = no `####` line):

  | id | gold | run order | final numbers |
  |---|---|---|---|
  | 3 | 36 | WRWWWWWWWR | 40 ×8, 36 ×2 |
  | 8 | 540 | WWRWRWRWWR | ? ×6, 540 ×4 |
  | 22 | 4 | WWWWWWWWWW | 0 ×6, ? ×3, 10 ×1 |
  | 28 | 860 | WRRRRRWRRR | 860 ×8, ? ×2 |
  | 33 | 594 | RRRRRRRRWR | 594 ×9, ? ×1 |
  | 68 | 192 | WWWWWWWWWW | 3216 ×9, 16 ×1 |
  | 74 | 560 | RRRRRRWWRR | 560 ×8, 280 ×2 |
  | 75 | 240 | WWRWWRRWRR | 600 ×5, 240 ×5 |
  | 89 | 25 | RWRWRRRRRR | 25 ×8, ? ×2 |

  4 of the 9 (8, 28, 33, 89) change only between a number and no final line. On these 9 questions, 14 calls have no final
  line: 9 hit the 256-token cap and 5 stopped early without one. So part of the "answer change" rate is a format change
  (working that runs past the cap), not a different number. Counting only changes between two numbers gives 5 questions
  (3, 22, 68, 74, 75).
- **NPU across sessions:** within-session rates are the same in both sessions (125 and 120 / 1,000; 25 and 24 questions), and
  differences are spread over every pass. Cross-session pairs differ at 288 / 2,500 (11.5%) against 245 / 2,000 (12.3%)
  within a session (from the table: 533 − 125 − 120), so restarting the lane adds nothing visible, as in m1.
- **CPU:** one transient window, not steady variation (`results/nd/m8b_gsm8k/NOTE_cpu_varies.md`, rechecked here). Every
  CPU difference is s1 pass 0 against the rest. On 22 questions, ids 5–59 (the first ~8 minutes of s1, about 20:10–20:18), the
  pass-0 reply differs, and passes 1–4 of s1 equal every pass of s2 on all 100 questions. Within s2: 0 / 1,000. The chip was cool
  at the start of both sessions' first pass (first-call cpu_max 36.8 °C and 36.0 °C), so start-up temperature does not separate
  them. **Cause unknown.**
- **CPU against NPU:** first call of each lane (s1 pass 0): same final number on 91 / 100, same text on 68 / 100. Against the
  CPU's steady reply (s2 pass 0): 94 / 100 and 74 / 100.
- **Accuracy spread:** on identical runs of one configuration, the NPU's per-pass accuracy is 0.69–0.73, a 4-point swing on 100
  questions. The CPU gives 0.69 on 9 of 10 passes.

## Verification
| step | result |
|---|---|
| ran the module | `env -u PYTHONPATH .venv/bin/python -m bench.nd_gsm8k score reports/data/nd_gsm8k100_requests.json results/nd/m8b_gsm8k/*_s?.jsonl`: rc 0, output as in the table; per-file runs give the within-session rows |
| self-tests | `tests/test_nd_gsm8k.py`: 7 passed (6 before, plus 1 added in this report, see mutation check) |
| independent re-derivation | pairs with different text, from per-question reply tallies (C(10,2) − Σ C(kᵢ,2)) instead of the tool's pair enumeration in `nd_repeat.summarise`: NPU 533 vs 533, CPU 198 vs 198, relative difference 0. The CPU "only s1 pass 0" claim was rechecked against each question's s2 reply: 22 questions, ids 5–59, all differing calls are (s1, pass 0) |
| mutation check | (A) `w2r += q and not p` → `p and not q` (wrong→right counts right→wrong). **The existing tests passed**: their only flip case runs right, wrong, right, one flip each way, so the swap is invisible. Added `test_score_flip_directions_follow_run_order` (one question wrong→right only, one right→wrong only, rows given out of order); it fails on mutant A. (B) dropped the `(session, rep)` sort: 3 tests fail, including the new one. `__pycache__` cleared between mutate and restore; restored file identical to git (`git diff` empty), 7 passed |

## Direction checks
| claim | measured | |
|---|---|---|
| NPU answer changes rarer than text changes (a text change can keep the number) | 3.5% vs 11.8% of pairs | OK |
| long replies give more changes than one-letter MMLU (m8: 0.38% of Llama NPU pairs) | 3.5% final-answer, 11.8% text | OK |
| CPU identical across repeats | 0 / 1,000 in s2; 88 / 1,000 in s1, all in pass 0 | **FAIL for s1**, recorded below |

The first two were not pre-registered for m8b. They are stated here from m8's result, so treat them as post hoc.

## Constants introduced
None. `ANSWER_CAP` = 256 (DESIGN, range 128–512, affects truncation rate and reply length) and the template were fixed in
`bench/nd_gsm8k.py` before any run.

## Numbers that changed
None. PROGRESS.md's figures (NPU 11.8% text, 3.5% final answer, accuracy 69–73%) are reproduced exactly.

## Disagreements recorded, not resolved
- **CPU s1 pass 0:** the CPU lane is bit-identical within a boot in m1 (0 differing pairs) and in m8 (0 / 54,000 MMLU
  pairs), but here it varied on 22 questions in the first ~8 minutes of one session. Unexplained. This is not the m4 per-boot effect
  (boot 1 = boot 3 ≠ boot 2): that changes a whole boot's answers, not one early window, and both m8b CPU sessions ran in the same
  boot unless the board rebooted overnight. A reboot between 2026-11-10 21:24 and 2026-11-11 08:02 is not recorded. Check the
  board's uptime log if one exists.
- **What counts as an answer change:** 4 of the 9 NPU questions change only between a number and no final line. The headline
  3.5% counts them. With number-to-number changes only, it would be lower. Not recomputed as a pair rate here, because that
  would change the metric after seeing the data; if the paper uses it, label it post hoc.

## Blocked / needs a decision
- **Which GSM8K answer rate the paper quotes:** the pre-defined one (3.5%, counting "no final line" as an answer), or a
  number-only rate as a post-hoc secondary. The human decides.
- **Reboot between CPU s1 and s2:** cannot be settled from the data in `results/nd/m8b_gsm8k/` alone.

## What I could not verify
- **Cause of the CPU s1 burst:** no per-call thread or frequency trace was logged. A repeat with a fresh boot and per-call
  CPU frequency logging would test whether it recurs at boot or at random.
- **Near-tie margins at the split points:** not measured on GSM8K (m4's probe ran on system prompts only).
- **Only Llama 3.2 3B was run** on GSM8K, so model dependence (m1b) is untested here.
