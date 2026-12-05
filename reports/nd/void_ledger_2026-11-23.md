# 11.32 void and interrupted runs ledger (for the paper) — report

## Status
DONE as a first full pass (2026-11-23). Built by searching every report under `reports/nd/` and the log in `paper_nd/TASKS.md` for
void, stopped, interrupted, aborted, rerun and withdrawn runs, then reading each entry's context. Every void or partial run stays in
the repository; none is dropped from the record. Entries marked "to confirm" could not be closed from the text found. **Updated 2026-11-24 18:28 laptop clock (section at the end); every row above is kept unchanged.**

## A. Registered runs that gave no reading, or an arm that is void
| run | board | what happened | reading | what replaced it |
|---|---|---|---|---|
| M9-45 (#31) | SM8750 | stopped by its 98 °C safety stop (100.8 °C at call 146 of arm F_c) | not available; partial rows post hoc only | parked (Shubham, 17 Nov); heat as a cause answered by the randomised M9-S125 (v79) and M9-S130 (v75) |
| M9-S98 | SM8750 | its CPU heater spiked the cores to 85 °C within seconds; passes started at the same 46–84 °C as the comparison arm | void | M9-S98c, then the randomised designs M9-S125 / M9-S130 |
| M9-S98c | SM8750 | stopped after 2 passes (G note 2): the NPU zone spikes and drops within seconds of load | no reading | M9-S125 / M9-S130 |
| M9-S106 | SM8650 | v75 twin of the two-slot test M9-S101g; every call timed out | void | open as 11.17 (longer client timeout) |
| M9-S124 (SM8650 part) | SM8650 | the 95 °C watchdog stopped D2 after 36 s and F2 after about 3 min; 3 and 10–11 calls per client | no valid two-server reading | the SM8750 part of M9-S124 (valid); the two-process question on LiteRT answered by M9-S119 / M9-S132 |
| ST-2 arm A (cap200) | SM8650 (Genie) | design error: 1,900 + 200 tokens exceed Genie's 2,048 context; 50 / 50 failed | arm void | a re-registered ST-2 arm (amendment in `m9_cause_prereg.md`) |
| ST-1i2, arm H | Intel laptop | the watchdog stopped the stress load in the preheat, so arm H was not hot | hot arm void | ST-1i3 (101 °C reached; 0 of 3,900 vary) |
| M9-S132, arm A3 | SM8750 | watchdog at 105.0 °C after 2.6 min: 33 calls | driver read "holds"; G recommends not counting it | A1 / A2 carry the reading ("two processes at once") |
| M9-S118 | SM8750 | LITE done; in MEDIUM the NPU server stopped answering after 49 calls (right after a 103.1 °C peak), later calls timed out | no reading for MEDIUM onwards | to confirm: replacement not found in the reports read |
| M9-S133 | SM8750 | USB drop at 16:19 during arm H_a (9 / 18 episodes), then a JSON parse crash after the reconnect | no reading (needs H_a and H_b) | rerun queued on the SM8750 (11.12) |
| M9-S39 | SM8650 | withdrawn before any call (driver stopped while waiting) | – | the SM8750 run M9-39 |

## B. Interrupted, resumed or partly set aside (the reading stands on the remaining calls)
| run | board | what happened | what was done |
|---|---|---|---|
| M9-3, M9-5 | SM8650 | the queue stops on any client failure: M9-3 stopped after arm L-B0, M9-5 during its first arm | re-run under the registered design (see `m9_cause_prereg.md`) |
| M9-33 | SM8650 | calls aborted mid-arm | restarted from UB1_a, nothing else changed; aborted calls not used |
| M9-S93 | SM8750 | stopped mid-F_a | 4 / 18 episodes set aside (`m9s93_F_a…`), rerun |
| M9-S95 | SM8750 | stopped by an unplug in D_a, and at 21:05 in F_b | F_b's 6 / 18 episodes set aside unscored (note 1); resumed |
| M9-S102 | phone | stopped at 19:35 when the phone was unplugged | F_b_M partial (31 / 100) set aside as `F_b.interrupted_1935` |
| M9-S130 | SM8650 | power cut at about 16:19 in block 25; the board rebooted | the hang guard restarted it; 3 calls failed; the reading uses the completed blocks (160 / 178 vs 147 / 177) |
| M9-S141, arm D_b | SM8750 | 17 garbage-rejected calls, then the NPU server aborted (`dspqueue_read` 0x2e); 20 calls had no server | the reading uses the 61 calls that returned a record (20 / 20 prompts still varying) |
| M9-S66 (first attempt) | SM8750 | stopped at the GPU smoke call: the LiteRT runner did not link on Android | no counted call; rerun after the fix |

## C. Stopped before making any call (operational, listed for completeness)
M9-S44 and M9-S45b (stopped while waiting), M9-S67 (board free space below the push check), M9-S100 (an inherited cut-off; fixed and
restarted), M9-S105 / M9-S108 / M9-S109 waiting instances (chain restarts), M9-S116's follower (killed at its "board process running"
check), the M9-S118 driver (stopped at 00:16), and the 22 Nov energy chain (replaced by chain v2 for M9-S152). None made a call.

## What it means, in plain words
- **Ten registered runs or arms gave no reading, and one was withdrawn before any call (M9-S39).** Reasons: heat watchdogs or safety
  stops (4: M9-45, M9-S124 SM8650, M9-S132 A3, ST-1i2 H), a USB drop (1: M9-S133), a server hang (1: M9-S118), and our own design or
  setup errors (4: M9-S98 heater, M9-S98c sensor dynamics, M9-S106 client timeout, ST-2 A context). Each is either replaced by a valid
  run or listed as open.
- **Two of the hardware failures resemble what the paper studies**: the M9-S118 hang and the M9-S141 0x2e abort are the kind of
  failure that the work-queue double run (PR #29606, M9-S152) can cause; this is not shown, only noted.
- **No result in the paper rests on a void arm.**

## What I could not verify
- M9-S118's replacement, and the exact re-run IDs for M9-3 / M9-5 (named only as re-run in the amendments read).
- Runs before module 9 (m1–m8) were not searched in the same way.

---

# Update 2026-11-24 (18:28 laptop clock): runs M9-S156, M9-S163 to M9-S174
Built by reading each run's `m9.log` / `run.log` / driver output in `results/nd/m9_s154..s175*`, every failed-call status in their jsonl
rows, the reports already written (`m9_s165_s171_sm8650.md`, `m9_s166/s169/s170/s171/s173_sm8750.md`, the new M9-S164 / S167 / S168 / S172 / S173 /
S174 reports) and the amendments in `reports/nd/m9_cause_prereg.md`. Nothing above is dropped. Not covered: M9-S175 and M9-S176 (running / not
scored), and G's M9-S172 on the SM8750 (3 arms still to run; I did not read its rows).

## A (update). Registered runs that gave no reading, or an arm that is void
| run | board | what happened | reading | what replaced it |
|---|---|---|---|---|
| **M9-S174**, the `dmsyncht` arm (S) | SM8650 and SM8750 | with `ND_DMSYNC=1` the llama-server aborts on its first prompt (722 tokens): `ggml-hex: dspqueue_read failed: 0x0000002e`, `ggml_abort`, 0 of 100 calls answered. **SM8650: S_a and S_b both void** (D_a, C_a, C_b, D_b ran and were valid: D 20 / 20 varying, C 0 / 0). **SM8750: only a one-arm smoke (S_a, by G, 14:44 to 14:46) ran, void the same way; D, C and S_b were not run** | "void: S" (SM8650 scorer); no reading on either chip. The question (does the missing DMA completion barrier cause the race) was **not tested** | nothing yet. A build that calls QuRT's `qurt_user_dma_dmsyncht()` instead of the bare instruction was offered by G and needs a new registration (S / Shubham); the cause of the abort is not tested (report `m9_s174_sm8650_sm8750.md`) |
| **M9-S164** (hot perplexity, 11.18 redo) | SM8650 | the registered heat phase (generation until cpu max >= 65.5 C or 15 min) ran one pass of 12 prompts (59 to 62 s) before each H / HF run, so the perplexity runs started at 51.2, 55.4 and 55.4 C (end 57.4 to 58.5 C), below the 65.5 C bar; why the loop stopped after one pass is not established. The 5 runs themselves completed (100 chunks each, 0 non-finite; PPL 11.8343 to 11.8344) | "no reading: no H run started hot" (scorer). Hot perplexity remains unmeasured; at 51 to 59 C perplexity equalled the cool runs to 4 decimals | open: a rerun needs a heat step that works and a decision (report `m9_s164_sm8650.md`); paper limitation 5 already says it was never measured hot |

## B (update). Interrupted, resumed or partly set aside
| run | board | what happened | what was done |
|---|---|---|---|
| **M9-S156** | SM8650 | **stopped by us on 2026-11-24 15:33** during arm S1_a (42 rows ran, all ok) to make room for M9-S175 (Shubham: queue new tasks by importance); the driver had been started 4 times since 23 Nov waiting behind other runs | partial rows kept as `results/nd/m9_s156_sm8650/S1_a.void_stopped_1536.*` (4 files), not used for any reading; M9-S156 **will resume**, re-queued after M9-S175 |
| M9-S163 | SM8650 | driver stopped by S on 2026-11-23 18:42 before any server start (queue reordered for the cause-line focus); D_a and P2_a ran on 23 Nov (18:48 to 19:49), the rest of the arms on 24 Nov after the driver restart at 13:49 (arms already done skipped); finished 15:23 | the reading uses all arms ("P1 does not fix it; P2 does not fix it"); the arms of one palindrome are therefore a day apart; no arm set aside |
| M9-S172 | SM8750 (G) | **not scored; recorded from G's TASKS rows and the amendments, not from its rows.** The queue was stopped at an arm boundary 14:43 to 14:45 for the M9-S174 smoke (no server was on the board; G said he would check W30_b against W30_a for anything odd after the DSP abort); W30_b then waited about 3 h 11 min for the board to cool below the registered 36.0 C | the start threshold for W30_b, W0_b and C_b (and every M9-S175 twin arm) was amended to 42.0 C at 18:09, before their calls; W30_b started at 39.9 C under a driver-side 40.0 (covered, per the amendment's record); pass b has two start levels (W100_b, W60_b at 36.0) and the report must say so; the SM8650 M9-S172 had none of this |
| failed calls inside valid arms (SM8750, G's runs) | SM8750 | M9-S166: 8 failed calls of 1,764 (D_a 3, D_b 1, UNL_a 3, UNL_b 1); M9-S169 (`results/nd/m9_s168_sm8750/`): 1 in Granite; M9-S170: 3 (AD_a 2, AD_b 1); M9-S171: 1 (D_a); M9-S173: 5 (all D_a). The reports for S166, S170, S173 say each is the known "Unexpected empty grammar stack ... @ (31)" garbage; the M9-S169 failed call's piece is "-" (`m9_s169_sm8750.md`); M9-S171's cause not checked here | not void arms: the scorers count only answered calls and every validity rule held; listed for completeness |

## C (update). Stopped before making any call (operational)
The M9-S163, M9-S164 and M9-S156 SM8650 drivers were started and left waiting several times on 23 Nov (11:08 to 17:42) behind earlier runs; none made a
call in those waiting instances. M9-S164's driver started its runs at 19:03 on 23 Nov.

## What it means, in plain words (update)
- **Two more registered runs gave no reading: M9-S174 (the S arm void on both chips) and M9-S164 (no H run started hot).** With the ten in section A
  above the total is **twelve**, plus M9-S39 withdrawn. Reasons: a DSP abort when the patched instruction runs (M9-S174, 1) and a heat step that did not
  reach its target (M9-S164, 1: our own driver/setup, cause not established).
- **One run was stopped by us on purpose and will resume (M9-S156);** its 42 partial rows are kept and unused.
- **The M9-S174 abort prints the same message as the earlier M9-S141 abort** (`dspqueue_read` 0x2e, row in section B above); M9-S174's is reproduced
  on demand by one switch on two chips. This is a note, not a shown common cause.
- **No result in the paper rests on a void arm.** `05_why.md` states M9-S174 as "not testable", and `08_limits.md` states that perplexity was never measured
  on a hot chip.

## What I could not verify (update)
- Why M9-S164's heat loop stopped after one pass, and why the dmsyncht server aborts: neither was tested.
- G's M9-S172 on the SM8750 (not read here), and whether the 14:43 queue stop or the DSP abort before the resumed arm changed anything (G to check, in his report).
- Folders for S164 to S175 other than those named were scanned by status and by log lines (watchdog, stopped, hung, restart, void); an arm that failed
  without a log line, or a log kept somewhere other than the run folder, would be missed.

