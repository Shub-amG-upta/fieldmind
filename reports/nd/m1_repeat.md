# nd module 1 / repeat test, Llama 3.2 3B, pinned build — report

## Status
PARTIAL — the NPU arm is complete (2 sessions × 500 calls). The CPU arm has one complete session (s1, 500 calls)
and two incomplete ones (s2 313 calls, s3 74 calls), each cut short by a USB link reset between laptop and board.
All prompts come from synthetic plant data. Only the model calls run on the board; no agent code is involved. No energy figures.
Data and run conditions: `results/nd/m1_repeat/` (README.md, commands.txt).

## Results
Same 100 dev requests (`reports/data/nd_requests.json`), temperature 0, seed 0, `cache_prompt` false, grammar on,
answer cap 60, `-np 1`, one lane on the board at a time. Build 99b95488c, model sha256 `5aa3ece5…`.

| | NPU s1 | NPU s2 | CPU s1 | CPU s2 (partial) | CPU s3 (partial) |
|---|---|---|---|---|---|
| calls ok / sent | 500 / 500 | 500 / 500 | 500 / 500 | 313 / 313 | 74 / 74 |
| repeat pairs differing, within session | 187 / 1,000 | 166 / 1,000 | 0 / 1,000 | 0 / 339 | 0 / 0 (one pass) |
| requests with more than one reply | 38 / 100 | 29 / 100 | 0 / 100 | 0 / 100 | – |
| reply rank-1 case differs (pairs) | 28 | 8 | 0 | 0 | – |
| median s per call | 2.6 | 2.6 | 9.0–9.4 | 7.7–8.3 | 9.1 |

- **NPU, across sessions:** 447 / 2,500 cross-session pairs differ (17.9%). All NPU pairs together: 800 / 4,500
  (17.8%), with 47 / 100 requests varying at least once and 81 pairs differing in the rank-1 case. The restart
  adds nothing measurable beyond per-call variation: the within-session rates are 18.7% and 16.6%, and the
  across-session rate is 17.9%.
- **Varying in both sessions:** 20 requests varied in both NPU sessions, against about 11 expected if each
  session's varying requests were independent draws. The most common reply was the same in both sessions for 90 / 100 requests.
- **CPU, all sessions together:** 0 / 3,509 pairs differ (within and across s1–s3), and 0 / 100 requests ever
  give a second reply (887 ok calls).
- **CPU vs NPU:** the CPU's single reply equals the NPU's most common reply on 76 / 100 requests, and appears
  among the NPU's 1,000 replies at all on 89 / 100. So the two lanes also differ from each other. That is a separate effect from
  NPU repeat variation, and its cause is not tested.
- **Replay fidelity (NPU):** 475 / 500 (s1) and 473 / 500 (s2) board replies fall in the request's saved set from the earlier
  system runs, and no request has none, so the replay reproduces what the system saw. On the CPU the figure is
  455 / 500, with 9 requests having none of their replies in the saved set. The saved set holds NPU replies, so
  this is the CPU vs NPU difference, not a replay failure.

## Verification
| step | result |
|---|---|
| ran the module | `bench.nd_repeat run` × 5 sessions, `compare` and `fidelity` on every file; outputs above |
| self-tests | `tests/test_nd_repeat.py`, `test_nd_public.py`, `test_nd_decisions.py`: 34 passed |
| independent re-derivation | requests with more than one distinct reply, counted directly from the raw JSONL with a set per id (not through `summarise`'s pair counting): NPU s1 38 vs tool 38, CPU s1–s3 0 vs tool 0; relative difference 0. NPU s1 pair count, counted pair by pair: 187 = 187 |
| mutation check | no new code this module beyond `fidelity` (commit c56f980: 3 mutations caught); not repeated here |

## Direction checks
| claim, stated before the run | measured | |
|---|---|---|
| CPU lane, `-np 1`, temperature 0: repeats identical | 0 / 3,509 pairs | OK |
| NPU lane: repeats can differ (motivated by m0, 595 / 4,060 in uncontrolled saved runs) | 800 / 4,500 | OK |
| restart adds variation beyond within-session | across 17.9% vs within 16.6–18.7% | not seen |

## Constants introduced
| symbol | value | provenance | range | affects |
|---|---|---|---|---|
| cooling rule | ≥ 10 min and `cpu_max_c` ≤ first reading of the day + 3 °C (35.1) | DESIGN, set before s1 | 1–5 °C margin | when a session may start |
| reps | 5 per session, 2 sessions per lane | DESIGN, from the pre-registered plan (m0 report) | – | pair counts |

## Numbers that changed
None from earlier reports. The m0 motivation figure (595 / 4,060, uncontrolled saved runs) is now backed by a
controlled run: 800 / 4,500.

## Disagreements recorded, not resolved
- **Coolest pair:** the pair counts for consecutive NPU passes range from 10 to 26, and the coolest (passes 0–1 of s1) had 10.
  This could be a temperature effect, but s1's idle gaps came from laptop sleep, so it is not tested.
  Module 2's cool-vs-hot factor is the test.
- **The 20-of-100 overlap** (against about 11 by chance) suggests some requests are reliably near a tie. Module 4 (token
  probabilities at the first differing token) is the test.

## Blocked / needs a decision
- **CPU arm sessions.** Only s1 is complete. Option (a): accept s1 plus the partial s2 and s3 (887 calls, 0 differing).
  Option (b): rerun two full sessions after the USB link is made stable. Not rerun yet. Two resets in 25 min of
  board time, the second on mains power with the laptop awake, mean the link is not reliable now.
- **Module 3** (non-pinned builds: the parent of c479922, and c479922): the precondition (NPU replies change, CPU
  replies don't) is met. Building needs the human's OK.
- **A1** (3 other models) waits on a stable USB link.

## What I could not verify
- **Cause of the USB resets.** The first shows a physical disconnect on the board side (PHY available current
  900 to 100 mA) while the laptop switched to mains power. The second shows `FUNCTIONFS_DISABLE` during sustained
  95 °C CPU events. Neither cause is tested; both are recorded as unknown.
- **CPU throttling.** 4,248 severity-3 (95 °C) CPU sensor events occurred during the CPU runs that the logcat buffer still holds
  (`board_logcat_usb_thermal.txt`), while the pass-level reading peaked at 79.5 °C. CPU speed figures are
  therefore throttled figures. Determinism is unaffected on this evidence (0 differing pairs), but CPU s1's events are
  outside the buffer.
- **NPU-side peaks.** The same blind spot may apply to the NPU sessions; their logcat is gone.
- Hard-path timings are not involved. Latencies are laptop-to-board round trips, not board-only.
