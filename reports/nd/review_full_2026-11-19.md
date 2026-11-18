# Full sweep of every nd run, both chips (19 Nov 2026, ~00:30) — report

> **Correction (19 Nov ~02:00, S): see `review_recheck_2026-11-19.md`.** The "@" by-pass figures below (1.9 … 9.9 %) are
> wrong (recount: 0.4, 2.7, 1.7, 2.8, 4.7 %, same direction); "0 at 1–5 threads" should read "0 at 1–4 threads, 2 at 5";
> the template date is rendered per request, not once per session. The rest stands.

## Status
DONE — post hoc. Every arm on the branch in the probs format (token ids + top log-probabilities per call) was re-read
from raw rows: **522 arms in 79 run folders** (SM8650 local, SM8750 from `origin/nd-paper`), plus the 28 pass pairs of
repeatable settings (`review_2026-11-18.md`). Nothing here is a registered reading; it is description of data, and the
leads below need their own registered tests. Record = token ids + exact IEEE-754 bytes of each token's top log-probs;
first 2 calls of each arm set aside. Scripts: S's scratch `sweep.py`, `review.py`.

## 1. What holds (re-checked on all data)
| claim | evidence in the sweep |
|---|---|
| The NPU default varies run to run on both chips, all models tried | 298 of the varying arms; default arms on both chips vary on most prompts |
| The fixes (1–3 threads, `-ub 4`, GPU, CPU) are repeatable, **also across sessions hours apart** | 26 / 28 pass pairs bit-identical; the 2 exceptions are the template date (2.A) |
| The variation starts in the **prompt pass** (multi-row, HMX), not in token-by-token generation | ~100 % of differing calls differ already at the first generated token, almost always with the same token chosen (see the 18 Nov review) |
| "@" garbage is a v79, many-thread effect | failed calls: SM8750 6 threads 840 / 28,448 (3.0 %), 8 threads 9 / 2,254; **0** at 1–5 threads (≈ 26,000 calls); **0 on the SM8650 at any thread count** (≈ 27,000 calls, incl. 6 threads 0 / 784) |
| About 1 in 6 numeric differences changes the text | 32 / 198, 20 / 123, 22 / 151 (100-prompt runs) |
| Prompt content matters little | per-prompt fragility 0.50–0.74 across 145 partial arms; weak link to length (r = 0.27); no pattern in last-ubatch rows |

## 2. New findings
**A. The chat template puts the board's date into every prompt (artefact, explained).** Calls go through
`/v1/chat/completions`; the Llama 3 template adds `Today Date: <board date>`. Board clocks roll over at their own
midnight, so sessions either side of it see different prompts: both cross-session mismatches (M9-S76 T 16→17 Aug;
M9-22 W 20→21 Sep) and #64's H_a ≠ H_b on the SM8650 (24→25 Sep). No registered reading is affected (all within one
arm). Practical consequence: **an agent behind llama-server changes its answers at midnight even with the fix.**

**B. The race grows within a session — on both chips, in almost every arm.** Agreement between a prompt's consecutive
passes, first pair vs last pair: SM8650 0.61 → 0.36 (falls in 71 / 95 varying arms), SM8750 0.51 → 0.24 (falls in
182 / 201). "@" failures (SM8750, 6 threads) by pass: **1.9 %, 6.7 %, 6.1 %, 6.9 %, 9.9 %**. The chip warms by ~30 °C over
an arm; start temperature across arms (all after cooling) shows only a small effect (SM8650 0.67 vs 0.70, SM8750 0.81 vs
0.86 share varying, below vs above median start). Heat and session age are not separated by this data.

**C. Delay-based "fixes" are fragile; fewer threads is structural.** #64's hash build looked like a fix in short arms
(SM8750 M9-S75: 0 / 20 over 20 × 5) but G's longer M9-S78 arm (100 prompts × 3) varies on 83 / 100 (11 / 20 of the
usual set). With B, a single explanation fits: a delay widens the gap between layers, enough while the chip is cool,
not once the session runs long / hot. The 100 µs kernel wait shows the same shape (works on short prompts and v75,
partial on long prompts, not on v79). Fewer threads stays clean everywhere, including the 2,000-call soak to 85 °C
(M9-S54) and 1 odd in 3,490 calls pooled on the SM8750. **#64's reading stands for its own run, but the paper should
present the hash/delay results as "timing shifts the race", not as a fix.**

**D. Methodological caveat that follows from B.** Arms with more calls (longer sessions) look worse by construction.
Palindromic order (D…D) protects within-run comparisons, but numbers from runs of different lengths (20 × 5 vs
100 × 3 vs 200 × 3) are not directly comparable. Report per-pass rates, or compare only like-for-like lengths.

## 3. What this says about the cause (current best account)
- The race is in llama.cpp's Hexagon backend, during multi-row matrix work (prompt pass, HMX on, ≥ 5 rows), between
  several HVX threads; single-row generation is clean.
- It is about **timing**, not wrong arithmetic: copies faithful (#21 / #22); waits, hashes, `-ub 4` and fewer threads
  all change it; the outcome space is wide (most calls unique), and its rate rises as the session goes on (B).
- Something that changes over a session (temperature / clocks, or state that ages in the server or DSP) widens the
  window. Which one is the open question.

## 4. Fixes, ranked by what the data supports
1. **Fewer HVX threads (3 on v79, 1 on v75)** — repeatable across sessions, under load, 8-bit, Phi, 100 prompts, soak to
   85 °C; cost ~1.03–1.11× (3 threads, v79). The only fix that holds everywhere.
2. **`-ub 4`** — repeatable, but 7.5–7.8× slower on v75.
3. **100 µs kernel wait** — v75 only, and partial on long prompts.
4. **Per-layer delay (hash / #66 plain wait)** — timing-dependent; not a fix in long sessions (C).
5. **Plus, for any server:** render or pin the chat template's date, or answers change at midnight (A).

## 5. New directions and ideas (unregistered; each needs a pre-registered test)
1. **Separate heat from session age (redesigned #31).** One long session with cooling pauses between passes vs the same
   calls back to back; log chip temperature per call. If paused passes stay clean, it is heat; if not, it is state that
   ages. Cheap, high value: it is the missing piece of the mechanism.
2. **Restart as a mitigation.** If it is session age, restarting the server every N calls keeps the race rare at full
   speed. A one-line operational fix if it works.
3. **Fewer threads only for the prompt pass.** Since generation never splits, the race needs only the multi-row pass to
   be protected: run the prompt pass at 3 / 1 threads and generation at the default. Likely keeps most of the decode
   speed with the full fix. A small llama.cpp change (thread count chosen per op by row count). Strong systems idea.
4. **Runtime canary instead of a load-time tuner.** Because the race grows as the device warms, a load-time check can
   pass and the race appear later. A tiny periodic canary (one short prompt, compare first-token log-probs) could
   switch threads down when the race appears and back up when cool: adaptive determinism.
5. **The race as a side channel.** The race rate depends on device state (heat, possibly other NPU / CPU load). Then
   the noise in an app's own log-probs may reveal what else the phone is doing. A privacy angle worth one test with the
   existing background-load runs (M9-49) or a new one.
6. **Free diversity for self-consistency.** The default's run-to-run variation is a free source of different answers.
   Post hoc on #9's GSM8K runs: does a majority vote over race-varied runs beat a single deterministic run? Could turn
   the bug into a feature (or show it is pure noise).
7. **Date-in-template reproducibility, generally.** Any llama.cpp server with a Llama 3 template gives different answers
   across midnight on every backend (GPU, CPU too). A short, general reproducibility note.
8. **Upstream value.** The prompt-pass origin, the thread / row conditions, the session growth and "delays shift it"
   are concrete enough to help maintainers; still Shubham's call (#10).

## What I could not verify
Per-call temperature (only per arm); whether any default arm crossed a board midnight mid-arm; whether B is heat or
session age; M9-S78 is G's provisional read (H_b / D_b still running at the time of writing).

## Blocked / needs a decision
Which of 5.1–5.7 to register; whether to pin the template date for all future runs.
