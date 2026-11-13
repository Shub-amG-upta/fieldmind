# Description vs conclusion test: build — report

## Status
DONE (build only), following `HANDOFF_CONCLUSION_TEST.md`, on branch `conclusion-test` (from `fe-baseline`).
**No model call on new data, no score, no push.** The run waits for tonight's TEP result and the human's "agreed" on
`reports/conclusion_test_prereg.md` (DRAFT, "Agreed" empty).

| piece | commit | file |
|---|---|---|
| 2. new episodes and request set | `53fa46b` | `data/generator/episode_build.py --set conclusion` (24 episodes, `data/episodes_dev2`, gitignored); `reports/data/conclusion_requests_boiler.json` (sha256 `e0e08f14…b779d`) |
| 1. rewrite rules | `14fd2a7` | `bench/conclusion_rules.py` |
| 3. the `conclusion` form and its score | `0c0b8f6` | `bench/reading_test.py` (`run per_case --form conclusion`, `score conclusion`) |
| 4. pre-registration (DRAFT) | `2bf70fd` | `reports/conclusion_test_prereg.md` |
| 5. Mac run | `b3eaeec`, `37537f4` | `HANDOFF_READING_TEST.md` §6; `bench/reading_test_runs.sh` gains `TESTS` |
| tests | with each piece | `tests/test_conclusion_set.py` (6), `tests/test_conclusion_rules.py` (18) |

**The set:**

| | requests | episodes | families | line 1 in true group (code only) |
|---|---|---|---|---|
| all | 819 | 17 | A 184, B 210, C 245, D 180 | 0.613 |
| with a RATE fact | 454 | 13 | A 91, C 192, D 171 | 0.612 |

RATE kinds: `drum_pressure` short DOWN 110, long DOWN 80; `ms_temperature` long UP 135; `bed_temp_avg` long UP 122,
short UP 75; `drum_level` short DOWN 92, UP 9.

## Decisions taken (by the handoff's defaults table, or as noted)
| question | decision | reason |
|---|---|---|
| **The handoff says set H's settings are `configs/v3.yaml`, but set H's source run (`m6_new_r1`) used `configs/bev_ideas.yaml`** | used `configs/v3.yaml`, multi, lockstep, hybrid | `bev_ideas.yaml` is v3 plus a bev lane with every idea off. A mock v3 replay of two set H episodes reproduces all 91 of their set H prompts byte for byte, so v3 gives set H's prompt form |
| families and episode count | the 24 A–E fault specs of `dev_catalogue()`, one new seed each (reporting seed + 2000); no N | default "all of A–E, the same count per family, one new seed each". No-fault episodes have no scored request |
| new episode ids | `dev2_*` in `data/episodes_dev2`, added to `echo_test.DEV_DIRS`; the runner's `episode_dir` routes `dev2_` there | never `data/episodes` (reporting) and not mixed into `data/episodes_dev` (the keep/revert dev set) |
| `dev2_A06` failed the episode gate at seed 2205 | the builder's existing dev retry: seed 12205 | the dev set's own rule (a new seed, never a changed severity). 12205 is in no other set |
| **mock replies failed `select`'s grammar check (187 of 1,037)** | extended the existing prompts-only path: the mock reply is read with its number lists ascending, the only order the grammar admits; nothing else changed | default "add a prompts-only path that keeps every other rule". All 187 were descending fact lists. Refusing them would drop multi-fact prompts, a selection bias. Replies naming lines that aren't shown are still refused (tested) |
| set size | every scored request (819), no cap | the handoff gives no size, and "scored requests only" |
| **"no word of any single case's title"** | a word (≥4 letters, final plural removed) found in exactly one case's titles (PDF heading, PDF summary row, library title) is banned: 89 words, computed | the strictest reading that still lets shared plant words ("drum", "steam", "coal") through |
| **two source claims fail the CLAUDE.md sign check** (Case 1 H6, load throw-on → shrink, level dip; Case 5 s5.1, load rejection → swell) | left out of the drum-level sentences | default "use the sign list as a check on every direction"; and "if a cause has no source, leave it out" (the sign-correct load causes have no source in the PDF) |
| the long-drift sentences say "at steady steam flow" | the "change in output" / "load increase" hypotheses (Case 7 H3, Case 6 H6 load part) are left out of the long-drift rules only | the fact itself says steady load and is load-normalised |
| the conclusion replaces the description (numbers removed) | as the handoff's spec ("each RATE fact line is replaced") | the alternative, appending the conclusion, is recorded as a limit, not built |
| reading thresholds | +0.10 raise, ±0.05 null band | the handoff's values; "the larger margin, the stricter rule" |
| no-RATE prompts are also sent in both forms | yes (their two forms are byte-identical) | a control for run-to-run variation, as the handoff's "should not move" asks |

## Verification
| step | result |
|---|---|
| ran the module | **Episodes:** `episode_build --set conclusion`: 24 of 24 written (A 6, B 5, C 6, D 4, E 3), one retry. **Mock prompts:** `benchmark.py conc_boiler_prompts <24> --backend mock --overlay configs/v3.yaml --merge-rule hybrid`: 0 unusable; family E made 0 model calls. **Build:** 1,037 candidates, 0 refused, 218 unscored, 819 scored. **Rules:** `python -m bench.conclusion_rules`: 7 rules, 89 banned words, none used, every cause cited. **Run script:** the guards, and the loop against a fake server with no model (one file per form, right `form` field, no list or original step) |
| self-tests | `tests/test_conclusion_rules.py` 18 passed, `tests/test_conclusion_set.py` 6 passed. With the reading, echo, 4-bit, stage-monitor and benchmark suites: 92 passed after piece 2, and 42 of 42 at the end (conclusion and reading tests) |
| independent re-derivation | (1) **Prompt form:** mock v3 replay of set H's `dev_A03` and `dev_C04`: 37 of 37 and 54 of 54 set H prompts byte-identical. (2) **RATE count and line-1 credit:** a plain `[RATE/` substring test, the episodes' `ground_truth.json` and the raw `case_groups.json` (held-out membership included), without `rate_key`, `_right` or `_groups`: 454 and 278 (0.612), equal to the tools |
| mutation check | **Rules, 4 of 4:** a case id in a cause and a banned word ("load") in a cause (`test_no_rewritten_line_holds_a_case_id…`); a non-RATE byte changed (`test_only_rate_lines_change…`); a tube leak named as a bed-rise cause (`test_directions_agree_with_the_claude_md_sign_list`). **Tool, 6 of 6:** difference reversed; form not applied; RATE subset filter dropped; null band 0.60; raise margin 0.08; interval check dropped. **Two of these survived at first** (null band and raise margin) and were caught only after adding `test_the_reading_rule_at_its_edges` |

## Direction checks
| claim (CLAUDE.md sign list) | expected | measured | |
|---|---|---|---|
| tube leak → bed cools | no bed-rise sentence names a leak | none (test) | OK |
| fuel capped → pressure sags | both pressure-fall sentences name a coal shortfall | both (test) | OK |
| load up → swell, load down → shrink | the source's opposite claims are not used | no drum-level sentence names shrink, swell or a load change (test) | OK |
| rising and falling words match each rule's direction | UP → "rising" / "creeping up"; DOWN → "falling" / "sagging" | all 7 (test) | OK |

## Constants introduced
| symbol | value | provenance | range | affects |
|---|---|---|---|---|
| `CONC_SEED_OFFSET` | 2000 | DESIGN | any offset keeping every seed disjoint (tested) | which simulations |
| request seed | 20261115 | the handoff | – | recorded; no sampling (all scored requests kept) |
| `STOP` (title-word stop list) and the ≥4-letter / plural rule | `bench/conclusion_rules.py` | DESIGN | this list only | which words are banned |
| `CONC_RAISE`, `CONC_NULL` | 0.10, 0.05 | DESIGN (the handoff's), DRAFT pre-registration | 0.05–0.15; – | the readings |

## Numbers that changed
None in the agent, configs, case data or existing results.
- `echo_test._mock_as_grammar_reply` now also sorts number lists (mock runs only). The agreed TEP set was built
  before this and is **not** rebuilt; its 2 refusals had the same cause.
- `reading_test_runs.sh` without `TESTS` runs as before.

## Disagreements recorded, not resolved
1. **Case-study PDF against the CLAUDE.md sign list, on shrink and swell.**
   - Case 1 H6: "load throw-on causing shrink and a transient level dip".
   - Case 5 s5.1: "pressure-induced swell" on load rejection.
   - CLAUDE.md: load up → swell (level rises), load down → shrink.
   - Chosen: CLAUDE.md (it is the project's verified direction list). The PDF claims are left out of the rules. Not
     resolved; the PDF text is unchanged.
2. **The handoff's "set H's settings (configs/v3.yaml…)" against set H's actual overlay (`bev_ideas.yaml`).** The
   prompts are shown identical, so the run setting is immaterial for the prompts. Recorded.
3. **A stale bytecode cache made an existing test fail in this worktree.**
   - The test: `test_confirm_reads_h1_h2_h3_by_the_agreed_rule`.
   - Cause: pytest's compiled copy of `tests/test_reading_test.py` was from an older version with the same size and
     the same timestamp to the second.
   - Shown: the test passes on a clean export of `HEAD`, on that export with these changes, and here with a fresh
     cache (`PYTHONPYCACHEPREFIX`). Every test run in this build used a scratch cache.
   - I did not delete the stale cache.

## Blocked / needs a decision
1. **Agree `reports/conclusion_test_prereg.md`** (arms, the primary measure on the RATE subset, +0.10 / ±0.05,
   "confirmed if both"). Never marked by me.
2. **Push** `conclusion-test` (yours).
3. **The stale cache** `tests/__pycache__/test_reading_test.cpython-313-pytest-9.1.1.pyc` makes one test fail in
   this worktree until it is removed. Deleting files is yours: `rm tests/__pycache__/test_reading_test.cpython-313-pytest-9.1.1.pyc`.
4. **No tag or direction lacked a source.** `steam_flow` and `feed_water_flow` carry no RATE check, so they need no
   rule. Nothing is left as a description for lack of a source.
5. **Carried over:** `data/episodes_tep_dev_r7/` (the superseded TEP run 7) is still on disk, untracked.

## What I could not verify
- **That run 13's prompts and these `dev2_` prompts match a board run.** The identity is shown on set H and set R
  episodes, not on these.
- **That every sentence is physically complete.** The causes are the PDF's hypotheses. Where the PDF misses a
  mechanism, the sentence misses it. Example: 24 `bed_temp_avg` short-UP lines in fuel-loss episodes are probably a
  recovery after feed returns, which no sentence names.
- **The token length of the longest conclusion prompt** (2,964 characters). It was not tokenised; it is far inside
  `-c 4096` by character count.
- **The Mac time** (about 30 min per arm). Scaled from set H's per-case step, not timed.
