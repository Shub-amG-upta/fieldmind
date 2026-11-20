# Re-check of the full sweep, all nd data up to M9-S78 / M9-S80 (19 Nov 2026, ~02:00) — report

## Status
DONE — post hoc, descriptive. Re-checks `review_full_2026-11-19.md` and `review_2026-11-18.md` against every probs-format
arm on both chips, **448 arms, 76,604 calls** (SM8650 local; SM8750 from `origin/nd-paper` at 576f5d14, including M9-S78
and M9-S80), by routes those reviews did not use, plus the per-call timings in the lane logs (`prompt eval time`,
`eval time`), which neither review read. Nothing here is a registered reading. Three findings in earlier reports turn out
to be the board's midnight (section 2); several of my own earlier numbers are corrected (section 3). Scripts: S's scratch
`recheck.py`, `recheck2.py`, `recheck3.py`, `shiftscan.py`, `datescan.py`, `throttle2.py`, `onset.py`, `sustained.py`.
Record = token ids + IEEE-754 bytes of the top log-probs; first 2 calls of each arm set aside.

## 1. What holds (re-checked on all data)
| claim | re-check (different route) |
|---|---|
| Variation starts in the prompt pass | of all calls that differ from their prompt's most common record, **99.5 %** differ already at the first generated token (SM8650 7,049 / 7,086; SM8750 10,873 / 10,933), almost all with the same token chosen |
| About 1 in 6 differences reaches the text | token text changed in **15.8 %** (SM8650, 1,123 / 7,086) and **14.4 %** (SM8750, 1,570 / 10,933) of differing calls, all arms |
| The race grows within a session | position-neutral measure (share of a pass's calls whose record also occurs in another pass): first → last pass SM8650 0.62 → 0.39 (falls in 76 of 101 varying arms, rises in 14), SM8750 0.65 → 0.37 (151 of 166 fall, 4 rise). Pinned default only: falls in 35 / 46 and 78 / 84 |
| Fixes repeatable across sessions | every repeatable a / b pair on the **same** board date is identical (26 / 26); the only pair across a date change is not (M9-S76 T) |
| No "@" on the SM8650 | 0 failed or "@@" calls on the SM8650 at any thread count |

## 2. The board's midnight explains three "unexplained" late shifts (correction to earlier reports)
The Llama 3 template renders `Today Date:` **on every request** (not once per server start, as I wrote on 18 Nov). An arm
running across the board's midnight changes its prompt mid-arm. From the run logs, the boards roll over at about
**20:50 laptop time (SM8650)** and **20:27 laptop time (SM8750)** on the days checked. 10 arms straddle a date change
(`datescan.py`); three show the signature (every prompt switches once, for good, within one pass):

| arm | as reported | re-check |
|---|---|---|
| M9-22 Wf_a (SM8650, 14 Nov) | "a single pass-5 shift", unexplained (`m9_wait_sm8650.md`) | prompts differing from their first record by pass 0, 1, 2, 5, 20; **Wf_a's pass 5 equals the next-day session Wf_b on 20 / 20 prompts** (passes 1–3: 0 / 20) |
| M9-33 UB1_b (SM8750, 15 Nov) | "a second, rarer effect … late in a long hot session", unexplained (`m9_ubatch_sm8750.md`) | 0, 0, 0, 0, 18; the switch (calls 80–82) falls at ≈ 20:26–20:27 laptop time |
| M9-43 P6_b (SM8750, 16 Nov, #21) | "every call of its 5th pass differed … copies still faithful" → reading 5 "mixed" (`m9_probe_sm8750.md`) | 0, 0, 0, 0, 20; the switch (calls 78–81) falls at ≈ 20:26–20:27 laptop time |

Consequences (registered readings stand as written; these are post hoc notes for the paper):
- **There is no "second, rarer effect".** Both chips' late shifts are the date.
- **`-ub 1` (M9-33) was repeatable in both sessions** until the date switched.
- **#21's probe build (P6, ~10 s per call) was repeatable in both sessions** until the date switched. "Output varies while
  every checked copy is faithful" rested on P6_b's pass 5 and **is not supported**. The faithful-copy result itself
  (0 wrong of 793,810) stands.
- Three varying SM8650 arms straddle a date change (`m9_master` MA_nhvxD, `m9_phase` AC1_a, `m9_sweep2` B_W40); they already vary, so the effect is small
  but not zero.
- All four large same-setting session gaps ("session lottery") are now explained: three by midnight (Wf, UB1, P6), one by
  a host speed change (M9-S78 H, 4.2).

## 3. Corrections to my own earlier numbers
| earlier (S) | re-check |
|---|---|
| "@" failures by pass 1.9, 6.7, 6.1, 6.9, 9.9 % (`review_full`) | **wrong numbers, right direction.** SM8750, 6 threads, all 140 five-pass arms, failed calls: **0.4, 2.7, 1.7, 2.8, 4.7 %** (14 / 3,152 … 160 / 3,432) |
| "0 '@' at 1–5 threads" (`review_full`) | 2 "@@@" replies (status ok, not rejected) at **5 threads** in one arm (`shape3_sm8750` SA, 2 / ~340). 0 at 1–4 threads; 8 / 1,470 at 8 threads; 894 / 24,608 (failed or "@@") at 6 |
| "date printed only at server start; within-arm readings unaffected" (18 Nov) | the date is rendered per request; three arms were affected (section 2) |
| "start temperature: small effect" (`review_full`) | on the clean set (4.3), at the same pass, a slower (more throttled) NPU goes with more race: moderate, not small |

## 4. New findings
### 4.1 Dose-response: the race falls as the per-layer gap grows, whatever fills it
Added median call time against the pinned arms of the same run, and race-hit calls (record unique within the arm):

| chip | per-layer step | added s / call | race-hit calls |
|---|---|---|---|
| SM8650 | sync (LS a / b) | +0.25 / +0.60 | 86 / 98, 58 / 98 |
| SM8650 | sync + copy (LC a / b) | +0.27 / +0.71 | 80 / 98, 20 / 98 |
| SM8650 | plain wait (W a / b) | +0.35 / +0.25 | 90 / 98, 94 / 98 |
| SM8650 | sync + copy + hash (H a / b) | +2.08 / +1.98 | 2 / 98, 4 / 98 |
| SM8750 | sync (LS a / b) | +0.27 / +0.47 | 82 / 95, 59 / 98 |
| SM8750 | sync + copy (LC a / b) | +0.41 / +0.43 | 40 / 76, 53 / 96 |
| SM8750 | plain wait (W a / b) | +0.67 / +0.66 | 19 / 95, 19 / 97 |
| SM8750 | sync + copy + hash (H a / b) | +1.41 / +1.43 | 0 / 98, 0 / 98 |
| SM8750 | hash, 100 prompts (M9-S78 H a / b) | +1.23 / +1.32 | 83 / 296 (all after call 200, 4.2), 0 / 298 |

Within each chip the order is close to monotone in the added time, across four different kinds of step; the probe build
(~10 s per call, repeatable before midnight) fits too. This supports "a long enough gap between layers" over "reading the
bytes". **Forecast, written before M9-S82's result is read (not a registered reading):** M9-S82's wait (×2.139, ≈ +1.4 s per
call on v79) should give ≈ 0 / 20 varying in its 20 × 5 session, like the hash; an SM8650 twin would need ≈ +2 s.

### 4.2 M9-S78 H_a: the race returned the moment the hash got faster
Per 20-call block of H_a (lane-log timings): race-hit calls 0 for calls 1–200, then 13, 18, 19, 16, 17. At call 200 both
phases got faster at once: prompt pass 2.05 → 1.64 ms / token, generation 2.24 → 1.65 s per call; the extra over the
pinned arms fell from ~1.3 s to ~0.4 s, the size of the sync / copy builds that do vary. Race-hit calls were faster than
the escaped calls of the same prompt in **82 / 83** prompts (median −18 %). H_b's speed never changed and it never varied.
No date change (H_a and H_b both 17 Aug). The host-side work became faster (why is not logged: a core migration or CPU clock
change is the obvious candidate, not tested). **A delay measured in work (bytes hashed) protects only while the host is
slow; a fix must be specified in time, and host speed should be logged.**

### 4.3 The NPU throttles within a session, and heat and session age both matter
- Pinned default, Llama 3B, 20 prompts (clean set: abnormal-speed settings removed; 24 SM8650 and 40 SM8750 arms): prompt
  pass **0.68 → 1.12 ms / token on the SM8750 (+65 %)** and 1.01 → 1.21 on the SM8650 (+20 %) from pass 1 to pass 5;
  generation slows ~9 %. Delay builds barely throttle (100 µs wait 1.59 → 1.68; hash flat at 2.05): the NPU idles in the gaps.
- **At the same pass (same session age), arms with a slower NPU escape the race less:** r = −0.34, −0.57, −0.36 (SM8650,
  passes 1–3) and −0.22, −0.46, −0.22 (SM8750). Throttle / heat contributes.
- **But for the 100 µs wait build on v79, onset follows call count, not heat:** race-hit calls first appear at calls
  80–100 in F_c (#31's stopped arm: NPU 101–105 °C from call 45, CPU to 98 °C) and at calls 80–140 in M9-44 W100_a / W100_b
  (much slower heating); prompt-pass speed was identical at each call in all three. Something that ages with calls matters.
- The 3-thread control throttles as much (0.81 → 1.21 ms / token over 300 calls) with 0 race-hit calls: the thread count
  gates the race; heat and session age modulate it.

### 4.4 The fix's cost is all in generation; the prompt pass is free in sustained use on v79
Safe threads vs default in the same runs (14 SM8750 runs, 9 SM8650): whole call 1.08× → 1.08× (v79) and 2.00× → 1.91×
(v75), first third → last third; **prompt pass alone 1.10× → 0.96× (v79)** and 1.81× → 1.59× (v75). Late in a session
the 3-thread prompt pass is faster than the throttled 6-thread one. **Estimate** (not measured) for safe threads in the
prompt pass only, default threads in generation, from M9-S76 / M9-S77 phase times: **0.99× on v79** (measured full fix
1.11×) and **1.15× on v75** (measured 1.95×). It assumes single-row generation stays race-free (supported: 99.5 % of
differences are already at the first token; generation never reaches the 5-row HMX switch).

## 5. Directions, re-ranked by this re-check (unregistered)
1. **Safe threads only for the multi-row pass** (thread count chosen per op by row count). Full fix at an estimated
   ~1.0× (v79) / ~1.15× (v75). Strongest result to aim for; a small llama.cpp change plus a registered test.
2. **Restart every N calls** for the delay builds (100 µs wait on v79): onset follows call count (4.3). Cheap test.
3. **Heat vs session age, registered** (cooling pauses vs back to back), now with a free per-call NPU-speed signal (lane-log
   prompt ms / token) and per-call logging of the server threads' CPU core and frequency (4.2).
4. **Pin the template date** for all future runs (`chat_template_kwargs` `date_string`, to be checked in this build), and
   avoid 20:20–21:00 laptop time until then; needs a rule before use, since it changes every record.
5. **Time-based, not work-based, delays; pin the server to fixed CPU cores** if delay fixes are pursued at all.
6. **Sustained-performance note for the scheduling study:** the NPU loses ~40 % of prompt-pass speed within ~100 calls
   (v79); short benchmarks overstate its lead, which matters for NPU / CPU scheduling of agent workloads.
7. Earlier ideas stand (runtime canary, side channel, race-varied self-consistency, upstream value); the canary can watch
   prompt-pass speed and call count instead of spending calls.

## Verification
| step | result |
|---|---|
| ran the module | all scripts above to completion on 448 arms / 76,604 calls; outputs quoted in the tables |
| self-tests | none (post hoc scripts); sanity: a repeatable arm (SM8650 M9-S77 T_a) gives shared rate 1.0, 1.0, 1.0 by pass |
| independent re-derivation | race growth: consecutive-pass agreement (`review_full`, SM8650 0.61 → 0.36, SM8750 0.51 → 0.24) vs position-neutral shared rate (0.62 → 0.39, 0.65 → 0.37): same direction, both arms-falling counts > 70 %. Date switch: proven by equality with the next-day session (Wf_a pass 5 = Wf_b, 20 / 20), not only by timing |
| mutation check | record key with the log-prob bytes removed (token ids only): M9-S80 SM8650 D_a varying 20 / 20 → 9 / 20, so the byte comparison is what the counts rest on |

## Disagreements recorded, not resolved
- `review_full` said "1.9 → 9.9 %" for "@" by pass; the recount says 0.4 → 4.7 %. I cannot reproduce the earlier subset;
  the recount over all 140 five-pass arms replaces it.
- M9-S76 SM8750 D_a has *fewer* race-hit calls in pass 3 (3–11 per 20) than in passes 1–2 (14–19): an exception to 1's
  "grows" claim, unexplained.

## What I could not verify
Why H_a's host work got faster at call 200 (no per-call CPU core / frequency log); NPU temperature per call (only F_c has
samples); whether the 0.5 % of differences that start after the first token come from generation or from prompt-pass KV
entries; whether `date_string` in `chat_template_kwargs` is honoured by build b11371; the phase-split cost estimate
(4.4) is arithmetic on measured times, not a run.

## Blocked / needs a decision
Which of 5.1–5.5 to register; whether to add post hoc notes to G's reports (M9-33, M9-43; M9-22 read by G) for section 2.
