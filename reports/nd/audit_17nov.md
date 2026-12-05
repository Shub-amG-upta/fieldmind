# nd module 9 / audit of the work so far (17 Nov 2026, S)

## Status
DONE. A check of everything registered and reported so far (both sides), for errors, gaps and risks. Errors found in S's
own reports were corrected in `97307b1`; this report lists what was checked, what was wrong, and what is still missing.

## 1. Errors found and corrected
| where | what was wrong | corrected to | how found |
|---|---|---|---|
| `m9_waitlong_sm8650.md` (#32) | cost of the 100 µs wait "+6–10 %" | **+10–15 %** (1.68 / 1.69 s vs 1.53 / 1.48 s); 80 µs is +7–8 % | medians recomputed from the rows |
| `m9_chain_sm8650.md` (#24) | largest difference "up to 27 %" of an output | **9.9 %** (6,093 of 61,440 bytes) | recomputed from the REPEAT lines |
| `m9_fix_summary.md` | "the wait is the fix up to ~700 tokens", pass A only | up to ~1,400 tokens, both passes (#32) | re-read against the final report |
| `paper_nd/TASKS.md` | #20's SM8650 row still "QUEUED" (done 16 Nov); #22, #34, #39, #30, #10 out of date | updated | row-by-row check |
| upstream draft (#10) | says the 100 µs wait makes calls identical on **both** chips | **not yet edited** (on purpose: rewrite before filing); TASKS #10 says so | compared with #35 and #32 |

Earlier the same day (already fixed when found): several log times written by guess instead of the clock; the 30-minute
sync silently skipped new run folders for ~6 h (sparse checkout, `git add --sparse` now); a queue deadlock (driver name
matched another's wait pattern) caught before any run; two monitor filters that missed lines.

## 2. Checked and fine
- **G's analysis-code change** (`nd_probs.jitter`, null log-probabilities, c45e77f): identical shares and pair counts on 5
  earlier datasets with the code before and after.
- **Every report is in `INDEX.md`.**
- **Registration trail:** every run today was committed before its first call; order changes before any call were
  recorded; M9-48's order changed after its first pass because of a driver bug that made the affected passes run 0 calls
  (recorded by G).
- **Validity in today's runs:** builds checked by `--version` / sha256, thread counts from lane logs, cooling met before
  each server start (the "start" temperatures of ~38 °C are read after the model loads), 0 failed calls except
  M9-S46 SM8750 (5 HTTP 500 at default) and M9-46 SB (81 after a server stop), both recorded.

## 3. Gaps that affect the paper's claims
| gap | why it matters | what would close it |
|---|---|---|
| **SM8650 length results rest on one prompt family** (up to 1,900 tokens each length is one prompt; #32, #39, #26 on the SM8650) | the claim "the wait is clean to 1,400 tokens, 1 thread to 2,500" could depend on that one prompt; M9-46 cleared this for the SM8750 at 6 threads only | the distinct-prompt sources (M9-46's file) on the SM8650: default, 100 µs, 1 thread; ~1.5 h, no build |
| **1-thread first-call quirk on the SM8650** (call 14 in three arms; deterministic, reply text unchanged) | "1 thread is repeatable" must carry a caveat until explained | post-hoc look at existing rows (which position, which token, with / without warm-up); then decide whether to register a test |
| **Heat vs session length vs clock** (#31 parked) | the wait's late failures on the SM8750 (after call 100) are not attributed | M9-S54 shows heat alone does not break 3 threads; for the wait it stays open, stated as a limit |
| **Exact mechanism** (copy step located, not proven; M9-43 found 0 wrong copies) | reviewers will ask "why" | #22 (needs G's zip), #34 (needs G's zip); otherwise stated as open |
| **One metric story** | reports use four measures (bit-identical share, prompts varying, odd calls, varying cells) | in the paper, define one primary (prompts varying / odd-call rate) and map the rest to it |
| **Zero counts need bounds** | "0 of N" is not "never" | give rule-of-three upper bounds everywhere (done in some reports, not all) |
| **Newest llama.cpp** | the bug is confirmed on the 3 Oct pin and on 11 Nov master; 7 Hexagon commits since | short check on the newest master before filing #10 |
| **M9-45 (#31) report** | a stopped run still needs its report (what ran, why it stopped) | G |

## 4. Risks
- **Novelty:** llama.cpp issue #26759 (closed stale) and PR #27042 (a different bug, already in our builds) show others
  near this area; the paper must state what is new (scale, harm, location, per-chip fixes, method).
- **Many tests:** about 50 registered readings; report all of them, including the negatives (#24 rare, M9-43 mixed,
  #31 parked, #32 partial), not only the clean ones.
- **Process:** most errors today were S's (guessed times, two wrong numbers, the sync bug). Every number in the paper
  should be re-read against its report on the day it is written.

## 5. What I could not verify
- G's reports were not re-derived here (only their headline numbers were read); G's own recounts are in them.
- Whether the 1-thread quirk also exists on the SM8750 (not looked for).
