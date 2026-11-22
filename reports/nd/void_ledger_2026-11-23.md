# 11.32 void and interrupted runs ledger (for the paper) — report

## Status
DONE as a first full pass (2026-11-23). Built by searching every report under `reports/nd/` and the log in `paper_nd/TASKS.md` for
void, stopped, interrupted, aborted, rerun and withdrawn runs, then reading each entry's context. Every void or partial run stays in
the repository; none is dropped from the record. Entries marked "to confirm" could not be closed from the text found.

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
