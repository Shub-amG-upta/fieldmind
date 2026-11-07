# test suite / cut and groups — report

## Status
DONE — the suite went from 681 tests that all ran on every `pytest` (27 min, 4 failing) to 583, split into groups.
Plain `pytest` runs 310 rule and unit tests in about 3 s. Every group passes (579 passed, 4 skipped, 0 failed).
No agent, evaluator, config or simulator code changed; only `tests/`, `CLAUDE.md` and one line of
`HANDOFF_QIDK_BREADTH.md`.

## The process (CLAUDE.md, "Testing"; the table is `tests/conftest.py`)

| when | command | tests | time (this VM) |
|---|---|---|---|
| while editing, any change | `.venv/bin/python -m pytest` | 310 | 2.8 s |
| before every commit to `main` | `--tier full` (quick + slow) | 365 | ~10 min |
| before a board session / after touching the runner, monitor, sampler or lanes | `--tier board` | 78 | 47 s |
| after touching bev code or `configs/bev*.yaml` | `--tier bev` | 139 | 10.6 min |
| everything | `--tier all` | 582 (+1 module skip) | 21.5 min |
| one file or test (the verification protocol's self-tests) | `pytest tests/test_x.py` | — | runs whatever its group |

Group of a test: its file's group if the file is listed; else `slow` if it is named `test_episode_*` or listed by
name; else `quick`. A new file is quick by default. Every listed file and test name must exist, or collection stops
with an error naming it.

## What was cut, and why

| change | tests | reason |
|---|---|---|
| deleted `test_campaign.py`, `tests/fake_board.py` | −43 | the campaign runner (`bench/campaign.py`, Oct 4–5) was replaced by `bench/benchmark.py` (scripts/benchmark.sh, Oct 19+); nothing imports it. Its kill-and-resume test was a known flaky test |
| deleted `test_board_session.py` | −1 | `bench/board_session.sh`, also replaced by `bench/benchmark.py`; the test cannot run without systemd |
| deleted `test_model_choice.py`, `test_belief_saturation.py`, `test_bev_savings_estimate.py` | −20 | one-off analysis scripts whose results are already reported (model chosen in Phase 0b; saturation in Phase 0a; the bev saving estimate has since been measured on the board, and nothing references the script) |
| deleted 3 per-feature single-writer tests (bev, decider, text reader sections) | −3 | `test_every_section_rejects_every_non_owner` already checks every section in `OWNERS`, those six included (checked: all six are in `OWNERS`) |
| `test_every_section_rejects_every_non_owner`: 28 parametrized cases → one test | −27 | same 252 (section, non-owner) pairs × {write, mutable}; the failure names the agent and section; the pair count is asserted |
| `test_verifier_never_reorders`: tiebreak, nudge (`configs/accuracy.yaml`) → hybrid (`configs/v3.yaml`) | −2 | see "Numbers that changed" |
| `test_rule_prompt_identity`: model vs belief_only, tiebreak, nudge → model vs hybrid, under v3 | −2 | same |

The code of the deleted tests' subjects stays in the repo, now untested (`bench/campaign.py`, `bench/board_session.sh`,
`bench/model_choice.py`, `bench/belief_saturation.py`, `bench/bev_savings_estimate.py`). The tests are in git history
(parent of this commit) if any of them is run again.

Not cut: the bev tests (139, 10.6 min) moved to their own group rather than deleted. bev work is still live
(`BEV_BOARD_ANALYSIS.md`: `explain` cut Llama decoding 71% on dev; conformance step 4 pending).

## Flaky tests fixed (the test was wrong, not the code)
1. `test_benchmark.py::test_real_time_answers_get_the_tokens_of_their_own_envelope` (failed about 1 run in 2 here).
   Two separate faults, both in the test: (a) it dropped stale jobs from the job side but kept their envelopes, so any
   run with a stale answer failed (measured: 19 finished jobs, 9,848 tokens = 19 envelopes, 9,848; without the stale job
   9,197); (b) a job that finishes after the last tick is never collected (no verdict, no envelope, `in_tok` None).
   Now compares the jobs the run collected (verdict set). 15/15 passes after the fix.
2. `test_realtime.py`: two tests failed on this VM before and after unrelated changes. Diagnosis calls of 0.15 s had
   0.05 s of headroom in a 0.2 s tick; the overhead here exceeds it. Every time doubled except the diagnosis (0.3 s in
   a 0.4 s tick, verifier/text reader 0.6 s, the slow-diagnosis test 0.9 s): the claims the tests make (a diagnosis
   fits in a tick, a verifier call does not, a slow diagnosis spans two ticks) are unchanged. 16/16 in three runs;
   the file now takes 73 s (was 41 s), in the slow group.
3. `test_board_session.py` (systemd) deleted, above.

## Verification
| step | result |
|---|---|
| ran the module | `pytest --tier all`: 579 passed, 4 skipped, 0 failed, 1288 s. Before: 673 passed, 4 failed, 4 skipped, 1640 s (same VM, same episodes, all 66 matching `episodes.sha256`) |
| self-tests | quick 308 passed, 3 skipped, 2.76 s; `test_realtime.py` 16/16 three times; the fixed benchmark test 15/15 |
| independent re-derivation | test count after: 681 − 64 (deleted files) − 3 − 27 − 2 − 2 = 583, against 583 test cases in the JUnit file of the full run (582 tests + `test_token_count.py`'s module-level skip). Relative difference 0. The four groups' collected counts (310 + 55 + 78 + 139 = 582) also match |
| mutation check | 7 corruptions, 7 caught, 1 bug found in the new conftest (below). M1: a non-owner (`decider`) allowed to write `bev_notes` → `test_every_section_rejects_every_non_owner` fails "decider was allowed to write section 'bev_notes'" (a first attempt let the owner `gate` write it, which breaks nothing; redone). M2: monitor swaps in/out tokens → the fixed benchmark test fails (362 ≠ 11,577). M3: a slow-test name in `conftest.py` misspelt → collection error naming it, also when a single other test is run. M4: a failed verifier check also demotes its hypothesis (`l5_verify.apply`) → `test_verifier_never_reorders[hybrid-…]` fails at dev_B01 tick 51. M5: the merge rule appended to the diagnostician prompt → `test_diagnostician_and_text_reader_prompts_identical_tick_for_tick[hybrid]` fails. M6: diagnosis 0.5 s in the 0.4 s tick → `test_realtime_summary_reports_lanes_and_flags_calls_slower_than_a_tick` fails. All run with `PYTHONDONTWRITEBYTECODE=1`, each restored and the file checked clean |
| bug found by the mutation check | running ONE named test made the table check report the file's other listed tests as missing (it compared against collected items). Fixed: it compares against the test functions the file defines |

## Direction checks
| claim | expected | measured | |
|---|---|---|---|
| plain `pytest` runs fewer, faster tests | fewer, faster | 681 / 1640 s → 310 / 2.8 s | OK |
| no test lost silently from `--tier all` | every kept test in exactly one group | 310 + 55 + 78 + 139 = 582 = `--tier all` | OK |
| the retargeted tests still fail when their rule breaks | fail | M4, M5 caught under hybrid | OK |

## Constants introduced
| symbol | value | provenance | range | affects |
|---|---|---|---|---|
| real-time test tick | 0.4 s | DESIGN (headroom; see flaky 2) | 0.3–1 s | `test_realtime.py` runtime only |
| test call delays | diag 0.3, verifier/text 0.6, slow diag 0.9 s | DESIGN (same ratios to the tick as before, more absolute headroom) | — | `test_realtime.py` only |

No physics constant, threshold, band edge or `configs/` value was touched.

## Numbers that changed
| quantity | old | new | depends on it |
|---|---|---|---|
| tests run by plain `pytest` | 681, 27 min | 310, 2.8 s | the edit loop |
| all tests | 681 (4 failing) | 583 (0 failing) | — |
| `test_verifier_never_reorders` rules | tiebreak, nudge (accuracy.yaml) | hybrid (v3.yaml) | 228 s → 104 s |
| `test_rule_prompt_identity` rules | model vs belief_only, tiebreak, nudge (accuracy.yaml) | model vs hybrid (v3.yaml) | 143 s → 64 s |

## Disagreements recorded, not resolved
1. The two cross-rule guarantees ("a verifier verdict never reorders", "the merge rule never feeds back into the
   prompts") were tested only under tiebreak and nudge, never under hybrid, the rule of v3, bev3 and bev_ideas. They
   now test hybrid only. tiebreak (`configs/accuracy.yaml`) and nudge (`configs/bev.yaml`) are still selectable but no
   longer covered by these two tests. Both pass under hybrid.
2. Five scripts lose their tests (list above). If one is run again, restore its test from git first.

## Blocked / needs a decision
None blocked. Decisions taken without asking (the conservative choice each time):
- bev tests moved to a group, not deleted (live work).
- Legacy runner and one-off analysis CODE kept; only their tests deleted (reports cite the scripts).
- Episode-level rule tests kept in full, as the `slow` group, required before every commit to `main` (CLAUDE.md).

## What I could not verify
- `test_token_count.py` (needs `tokenizers`) and two TEP data tests (need the 1.4 GB TEP data) skip here; they ran
  neither before nor after. A skip is not a pass.
- Group timings are this VM's; the QIDK laptop and the Mac will differ.
- The realtime timing fix is tested on this VM only (3 runs); on a faster machine it has more headroom, not less.
