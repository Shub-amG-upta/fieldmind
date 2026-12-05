# 4 How often, where, and on which runtimes (DRAFT v1.1, S, 2026-11-22: M9-S118–S129 results in; 11.13 / 11.14 written)

All numbers are from registered runs unless marked post hoc; record = token ids + log-probability bits, text = reply text (§3.4).

## 4.1 llama.cpp's Hexagon backend at its default settings
| workload | SM8650 (v75, 4 threads) | SM8750 (v79, 6 threads) | source |
|---|---|---|---|
| 100 agent prompts × 5 | 800 / 4,500 reply pairs differ, 47 / 100 requests (m1, 9 Nov) | record 94 / 90 of 100 prompts vary, **text 17 / 18**; 92 / 600 calls fail (garbage) | m1; M9-S76, `audit_2026-11-21.md` |
| six more models (short prompts) | 3 of 6 vary | 5 of 6 vary | M9-S46 |
| GSM8K, 100 questions × 5 passes | accuracy 0.64–0.67; 77 / 99 of 1,000 pairs differ | **accuracy 0.13–0.63**; 2,754 / 4,500 pairs differ; 514 / 1,000 garbage replies | M9-S51, M9-41 |
| MMLU, 300 questions | letter changes on 4 / 300 (m8) | 2 questions change; 31 / 1,800 garbage | m8, M9-S65 |
| stress ST-1 (12 long prompts, 300 calls) | 12 / 12 prompts; 285 odd; text 11 / 12, 42 odd | 12 / 12; 265 odd; text 12 / 12, 91 odd; 45 garbage | ST-1 |
| 300-call agent sessions | – | 214 / 217 odd; text 25 / 18 | M9-S99 |
| board CPU and GPU (ST-1) | 0 / 96, 0 / 96 | 0 / 96, 0 / 96 | ST-1 |

The 8 Gen 2 phone (v73) varies far less at its default (ST-1 1B: 4 / 12 prompts, 5 odd; text 1 / 12, 1 odd; chip ≤ 65 °C).

**The longer the answer, the more often the text changes:** MMLU (1 token) 2 / 300 questions; the agent (~16–60 tokens) about
2 % of ticks; GSM8K (up to 256 tokens) moves accuracy by up to 50 points on v79 (`audit_2026-11-21.md`). **The longer the
prompt, the more the record changes:** on v75 prompts up to 110–160 tokens are bit-identical and every length from ~700 tokens
varies (M9-S38, S45b; τ −0.87 / −0.80); on v79 at 6 threads every length from 110 tokens varies (M9-46). **Ordinary use, not only stress:** at the default about one
agent reply in 40 changes on both chips (86 / 3,560 ticks v75, 73 / 3,555 v79; M9-S93, S95); stress (long prompts, long
sessions, heat, a second process) raises it 5–15× (`weakness_fixes_analysis_2026-11-22.md` §11.1).

## 4.2 Garbage runs (v79 only)
At the default on v79, a run can turn into "@" tokens with non-finite log-probabilities: 95 / 108 replies on 2.5 k-token prompts
(M9-25), 514 / 1,000 GSM8K replies (M9-41). Never on v75. **Garbage also appears at 5 threads on long prompts** (18 of 800 runs,
M9-S116), never at 3 threads or with the HMX cap. **It arrives in bursts:** after a garbage run the next is garbage 74–89 % of
the time, against 0.4–3 % after a clean one (three data sets, post hoc; `prediction_formulas_v2_2026-11-22.md` §3), so a
session's garbage share swings 3× between sessions with the same settings. One data set (ST-1) shows no persistence (unexplained).
**A server restart breaks the bursts** (registered, M9-S129, v79, 300 calls per arm): restarting after any garbage call cut the
garbage rate from 0.255 to 0.030 (mean burst 1.27 → 1.0, 9 restarts).

## 4.3 Heat amplifies it; session age does not
- **v79 stock:** odd calls already at a cool start (0.23–0.27 at 35–38 °C), rising to 0.86 at 88 °C; the odds double every
  13.0 °C (likelihood; 13.4 °C by Theil–Sen on per-pass rates) (M9-S103). Cooling pauses cut the odd calls by ~65 %; restarting
  the server does not lower the record-level rate (M9-S103, M9-S84).
- **Heat is causal on v79 (registered, M9-S125):** 30 blocks of 12 calls in one server session, hot or cool assigned in a
  random order fixed before the run: hot blocks 151 / 178 odd calls (85 %) vs cool blocks 132 / 180 (73 %), one-sided Fisher
  p = 0.005. Heat raises a high base rate rather than creating it. Two recording notes: the logged start temperature of 8 of
  15 cool blocks is 45.3–46.9 °C (a second reading ~1 s after the ≤ 45 °C gate passed), and block 0 (hot) began cool (39.9 °C).
- **Heat is causal on v75 too (registered, M9-S130, same design):** hot blocks 160 / 178 odd calls (90 %) vs cool 147 / 177 (83 %),
  one-sided Fisher p = 0.042 (re-derived from raw rows; a power cut rebooted the board at block 25 and the registered hang guard
  restarted the server; 3 calls failed; the blocks before the cut alone give p = 0.042). A smaller effect than on v79, from a
  higher cool base rate. **A second run (M9-S150) read "no heat effect"** (164 / 178 vs 158 / 180, p = 0.116). Post hoc, the
  reason is visible inside the blocks: a "cool" block of long prompts is cool for only its first ~4 calls (cool vs hot on those calls
  0.47 vs 0.83 in M9-S130, 0.63 vs 0.90 in M9-S150, 0.52 vs 0.84 in M9-S125; p ≤ 0.0007 each), after which both kinds of block are hot.
- **Heat is causal on v75 (registered, powered run M9-S167):** 80 blocks (40 hot, 40 cool), sized before the run for 0.84 power: hot
  464 / 478 odd calls vs cool 423 / 480, one-sided Fisher **p = 5 × 10⁻⁸** ("heat causes it"); the pre-registered secondary on the first
  4 calls of each block: hot 152 / 158 vs cool 103 / 160, **p = 8 × 10⁻¹⁴**. With M9-S125, heat is causal on both chips by a registered test.
- **Both chips pooled (post hoc, stratified by chip):** Mantel–Haenszel odds ratio hot vs cool **1.94 (95 % CI 1.30–2.90)**,
  one-sided p = 0.0006; the chips agree (2.03 and 1.81); Fisher's and Stouffer's combinations of the two registered p-values give
  0.002 and 0.001.
- **v75:** with the partly fixed 75 µs build the chip is clean below ~58 °C and varies above ~60 °C (M9-S84); the stock default
  varies on a cool chip too (m9 baselines, M9-S116 first passes at ~38 °C).
- Within a temperature band, the share does not grow with passes since the restart (post hoc, `review_2026-11-21.md` A).

## 4.4 Other runtimes on the same NPU
| runtime | SM8650 (v75) | SM8750 (v79) | source |
|---|---|---|---|
| **Qualcomm Genie** (3B v75 / 1B v79) | 1 odd in ~1,800 stress calls (chip ≤ 84.5 °C) | **89 odd in ~2,100**; 88 of 89 above 85 °C | ST-1, ST-2; `review_2026-11-21.md` B |
| Genie, cool hold (each call starts ≤ 80 °C) vs back to back | – | **2 / 300** odd (started at 67 and 75 °C) vs **10 / 300** (all started above 90 °C): holding the chip below 80 °C cuts it 5× but does not remove it | M9-S121 |
| **Google LiteRT** (Gemma 3 1B q4) LITE / MEDIUM | 0 / 20, 0 / 20 | 0 / 20, 0 / 20 | M9-S117 |
| LiteRT **VERY HARD** (2 processes, long, 300 pieces) | **11 and 12 / 20 prompts; 22 + 20 odd of 1,192 (3.5 %)** | **14 and 11 / 20; 20 + 16 of 1,196 (3.0 %)** | M9-S117 |
| LiteRT, which lever (registered, M9-S119) | **one process** back to back (median 82.6 °C) **0 / 598**; one process held ≤ 50 °C **0 / 598**; **two processes from a cool start 65 and 49 odd of 598 (18 / 20 prompts)** → "two processes at once" | **same reading (M9-S132):** one process 0 / 598 at up to 104 °C; two processes 16 and 14 / 598 (9 / 20 prompts each); the held arm could not hold (105 °C in 2.6 min), not counted | M9-S119, M9-S132 |
| llama.cpp, Gemma 3 1B, LiteRT's tiers (one process) | LITE / MEDIUM 0; VERY HARD 1 / 598 odd | LITE 0 / 298; **MEDIUM 245 / 598 (19 / 20 prompts)**; VERY HARD void (watchdog after 10 calls) | M9-S118 |

LiteRT's VERY HARD changes do not follow heat (flat by thirds of the session; the SM8750 is 17 °C hotter at the same rate; post
hoc), and M9-S119 settles it: one hot process holds, two processes vary. **The content confound does not explain it:** given
raw prompts LiteRT's Gemma continues the filler text while llama.cpp's answers the maths (§8), but on the plain GSM8K prompts,
which LiteRT answers, two LiteRT processes still vary (12 + 32 odd; 7 and 11 / 20 prompts) while one llama.cpp process holds
(0 odd) (M9-S120b). Post hoc, those changes alter the numbers in the working on 9 / 20 questions with 0 right ↔ wrong flips,
but only 10 % of replies reach a final answer within 300 pieces, so the answer-level effect is untested.

**Why two processes is a realistic condition (11.14).** Nothing in the stack stops it: two LiteRT processes each opened their
own NPU session and both ran, each about 2× slower (median call 8.2 s vs 4.2 s alone, M9-S119), so the NPU was shared, not
refused. LiteRT's Android API gives an app no NPU option, and no way to see or wait for another app's NPU use (checked). Two apps
using on-device models at once (an assistant and a keyboard, or two background features) would therefore be exposed by default, and
neither could detect it (an argument from the API, not an observation of deployed apps). With llama.cpp the same holds: two NPU servers at the default vary (v79, M9-S124: 549 / 596 odd, not
more than one server's 269 / 298 because the default already varies on ~90 % of calls); **with the 3-thread fix, two NPU
servers stay exact** (0 odd in 2 × 300). The v75 two-server run gave no valid reading (watchdog).

## 4.5 Everything else repeats
Every non-NPU path repeats on every device: board CPU and Adreno GPU (ST-1), Apple Metal (0 / 196, M9-S70; 0 in 6 / 6 sets,
M9-S107; 0 / 300, ST-1), LiteRT on the CPU (0 / 196, M9-S66). Both non-Qualcomm NPUs repeat: the **Apple Neural Engine** on a full
Llama 3.2 1B, 0 odd in 2,100 calls including 900 back to back and all cores loaded (ST-1a), and 0 in 5,972 more at maximum load
(ST-1a2: every CPU core busy and a Metal server running non-stop; macOS gives no temperature without sudo, and `pmset -g therm`
recorded no thermal warning, so "hot" here means maximum load, not a measured temperature);
**Intel's NPU**, 0 of 2,700 calls (ST-1i, ST-1i2), and **0 / 300 hot** (ST-1i3 arm H, median 101 °C; its answers equal the cool
ones on 12 / 12 prompts), and unchanged across a 1.75× speed change after a reboot (ST-1i2 S_b). [PENDING M9-S123: MediaTek and
Google Tensor NPUs, 30 Nov.]

## 4.6 Averaged metrics hide it
Perplexity agrees within 0.01 % between default and fixed runs on five models (v79), on the SM8650 and on the phone, although the
per-chunk sequences differ (e.g. in 4–14 of 100 chunks, M9-S112); no run comes near Cai et al.'s > 1000 (M9-S108, S114, S115).
All perplexity runs were cool or warm (≤ 60 °C on the default), so hot perplexity is untested. GSM8K's pass-to-pass accuracy
spread on v79 is 5× what independent answer changes would give (one pass can be off by ±0.2) (v1 §5).

## 4.7 Predict the risk from temperature, detect it at run time; not from model size (v3, S, 2026-11-24; weakness #7; v2 and v1 kept in the appendix)
Three registered tests decide what can be predicted. **Which calls change** can be predicted on each chip from its temperature at the call and the hand-off wait, with constants fitted per chip (a); **when the race has started** can be detected at run time with a cheap canary (b); **which models are at
risk** cannot be read off model size (c). The per-token hazard law and the margin flag (v1, appendix) do not carry over to new conditions.

**(a) A margin law in temperature and wait (registered M9-S172, 8 Gen 3).** The mechanism (§5.5 row 13) says a wait at the output hand-off
buys a timing margin and heat erodes it. M9-S172 fixed the form before the run, P(changed) = σ(a + b·(T − 60)/10 − c·wait/100), with T the
CPU temperature at the call (°C) and the wait in µs, ran 300 calls at each of four waits (0, 30, 60, 100 µs) from a cool start into the hot
plateau, twice in a palindrome, fitted pass a only and predicted pass b. Fit: a = 0.80, b = 2.0 per 10 °C, c = 5.9 per 100 µs (both signs
as the mechanism says). **Registered reading "the margin law holds forward"**: all 4 pass-b arms inside the registered band
(observed / predicted changed calls of 298: 100 µs 26 / 38, 60 µs 177 / 165, 30 µs 251 / 249, 0 µs 277 / 286). The band is the larger of two
standard deviations and 15 calls: two arms (100 µs and 0 µs) are inside only through the 15-call floor, since their 2-sd bands alone are ±11 and ±6 calls.

Scored as a forecast on the same held-out pass (post hoc, `rawdata_review_2026-11-24.md` §4), the law beats both simpler models, and the
prompt's identity adds nothing:

| model (fitted on pass a, scored on the 1,192 calls of pass b) | Brier | log loss | AUC |
|---|---|---|---|
| wait only | 0.131 | 0.422 | 0.846 |
| temperature only | 0.210 | 0.611 | 0.655 |
| **temperature + wait (the law)** | **0.106** | **0.347** | **0.918** |
| the law + which prompt (19 indicators) | 0.106 | 0.345 | 0.919 |

At the default (no wait) temperature alone ranks the calls of an arm with AUC 0.91, and with AUC 0.93–0.99 in two older 8 Gen 3 runs
(M9-S143, M9-S146). Shuffling temperatures within each test arm removes the gain (law AUC 0.918 → 0.836), so the temperature term is real.
**The 8 Elite (registered M9-S172, run by G).** The same form fitted on the 8 Elite's own pass a (a = −1.61, b = 1.01 per 10 °C, c = 3.67
per 100 µs) also holds forward: all 4 pass-b arms inside the registered band (observed / predicted changed calls: 100 µs 30 / 30, 60 µs 108 / 103,
30 µs 195 / 184, 0 µs 234 / 238; two arms had 292 usable calls after 6 failed ones). The constants differ from the 8 Gen 3's: heat counts about
half as much (odds × 2.8 per 10 °C against × 7.4) and each 100 µs of wait helps less (3.67 against 5.91). Its last three pass-b arms started at 39.9–41.1 °C
instead of 35.7 °C, because the 8 Elite's idle temperature stayed above the registered 36 °C (cooling threshold amended to 42 °C
before those arms; each arm's start temperature is in the run report).
**Across chips (registered M9-S176).** The 8 Gen 3 law, frozen before the 8 Elite rows existed and applied unchanged to all 8 of its arms
(2,355 calls), reads **"partly"**: it ranks the calls well (AUC 0.835, against 0.796 for the wait alone) but predicts 196–290 changed calls
per arm where 28–234 were observed (Brier 0.376 against 0.203 for the wait alone). The form of the law transfers; its constants are per chip.
(An earlier post hoc check on 116 8 Elite calls, M9-S147, had given AUC 0.63.)
**A fresh session (registered M9-S175, 8 Gen 3).** The law frozen from pass a, applied unchanged to a new session (2,384 calls, 1,528 changed),
reads **"the margin law holds"**: Brier 0.113 against 0.138 for the wait alone, AUC 0.915 against 0.857; every arm's count within 10 calls of
the prediction (0 µs 285 / 287, 100 µs 49 / 50, 60 µs 176 / 166). On a fresh 8 Elite session the same test (the 8 Elite's own law frozen from pass a) reads **"partly"** (M9-S175 r2: 2,314 calls, 1,226 changed; Brier 0.185 against 0.207 for the wait alone, AUC 0.790 against 0.749; most arm counts close, 60 µs pass b off: 161 observed, 126 predicted).

**(b) Detection at run time (registered M9-S162, 8 Gen 3; M9-S170, 8 Elite).** Before every block of 20 calls the server answers one
canary prompt twice; if the two token records differ, it restarts with the fix (HMX matrix multiplies on one thread). Two runs start at the
default, two start already fixed:

| | 8 Gen 3 (M9-S162) | 8 Elite (M9-S170) |
|---|---|---|
| canary pair that switched (starts at the default) | 2nd / 3rd | 3rd / 2nd |
| prompts varying after the switch (of 20) | 0 / 0 | 0 / 0 |
| false alarms on a server already fixed | 0 of 10 checks | 0 of 10 checks |

Registered reading **"partial" on both chips**: the rule asked for a switch by the 2nd canary pair in both runs, and one run per chip switched
at the 3rd. On the 8 Elite the canary missed a race that was already there: in AD_a's first 40 calls 15 of 20 prompts varied while both
canary pairs came out equal. In plain words, a two-call check every 20 calls finds the race within ~40 calls, the fix then holds, it never
fires on a fixed server, and it costs 2 extra calls per 20 (10 %) plus one restart; it can be late. The canary fires at the onset the
warm-up result (§4.8) predicts.

**(c) Which models are at risk: not from size (registered M9-S168 / S169, "fails forward" on both chips).** Across 7 models per chip the
share of clean replies falls with model size (Spearman 0.96 on the 8 Gen 3, 0.89 on the 8 Elite; post hoc, `handoff_sizelaw_2026-11-23.md`).
Bands for two models never run on these boards were fixed before their runs: OLMo-2 1B fell inside its band on both chips (8 Gen 3 1.00,
8 Elite 0.86), Granite-3.3 2B fell below it on both (0.35 and 0.23 against bands from 0.74 and 0.35). Size does not predict a new model's
risk; it has to be measured (the phone checker, §7).

**What stays from v1:** the frozen margin law of token probabilities ordered settings correctly on unseen GSM8K prompts on both chips
(M9-S122 P4) and found the changing prompts in 3 of 4 arms (P5); it is a ranking aid, reported in the appendix with its rate predictions
(P1 2 / 4) and the failed flag on the 8 Elite. It is not a law of the rate.

## 4.8 Ordinary use, and why short tests miss it (weakness #5; S, 2026-11-24)
**It varies in ordinary use, not only under our stress** (registered runs; `weakness_fixes_analysis_2026-11-22.md` §11.1):

| condition | 8 Gen 3 (v75) default | 8 Elite (v79) default | with the fix |
|---|---|---|---|
| the agent, 18 episodes, cool start, ~1 k-token prompts, short answers | replies differ on 86 / 3,560 ticks (2.4 %) | 73 / 3,555 (2.1 %) | 0 / 3,560 (M9-S93, S95) |
| 100 ordinary agent prompts × 3 | – | text varies on 17–18 / 100 | 0 / 100 (M9-S76) |
| MMLU (one-letter answers) | 4 / 300 questions | 2 / 300 | 0 (m8, M9-S65) |
| GSM8K (worked answers) | 77 and 99 / 1,000 pairs differ | accuracy 0.13–0.63 across passes | 0; 0.72 every pass |
| stress: ST-1 (2.5 k tokens, 300 calls back to back) | 42 / 298 odd (14 %) | 91 / 298 (31 %) | 0 |

**And a fresh session starts almost clean, then the race switches on** (post hoc, `rawdata_review_2026-11-23.md` §1): compared with the
fix's race-free answer, the first 20 calls of a freshly started server on a cooled chip give it 75–100 % of the time, and within 20–60
calls almost none do on v75 and a quarter to a half on v79 (11 arms on both chips: 7 at the default, 4 with a change that leaves the race in place). This is the chip warming (heat is causal,
§4.3), not session age. **So a short test on a cool phone sees little of it**; repeatability must be measured after warm-up (§7, item 9).

## Appendix A.4.7 v2 (S, 2026-11-23 evening; replaced by v3 on 24 Nov)
Per-reply prediction does not carry over to new conditions: the per-token hazard law (prompt length, and length × heat) failed both
registered forward tests (M9-S139 v75, M9-S140 v79: both laws failed on both chips), and the margin flag works on the 8 Gen 3 but not
on the 8 Elite's default (M9-S126). Two things that do not need a per-reply prediction take its place.

**(a) Detection at run time (M9-S162, registered, 8 Gen 3).** Before every block of 20 calls the server answers one canary prompt
twice; if the two token records differ, it restarts with the fix (HMX matrix multiplies on one thread). Two runs start at the
default, two start already fixed:

| | starts at the default (AD_a / AD_b) | starts fixed (AC_a / AC_b) |
|---|---|---|
| canary pair that triggered the switch | 2nd / 3rd (≈ 20–40 calls in) | never (0 false alarms in 10 checks) |
| prompts varying after the switch (of 20) | 0 / 0 (over 4 / 3 blocks) | – |

Registered reading **"partial"**: the rule asked for a switch by the 2nd canary pair in both runs, and AD_b switched at the 3rd. In
plain words, a two-call check every 20 calls found the race in both runs, the fix then held, and it never fired on a server that was
already fixed; the cost is 2 extra calls per 20 (10 %) plus one restart. **Pending:** the 8 Elite twin (M9-S170, G).

**(b) Which models are at risk (size law, forward test pending).** Across 7 models per chip the share of clean replies falls with
model size (Spearman 0.96 on the 8 Gen 3, 0.89 on the 8 Elite; post hoc, `handoff_sizelaw_2026-11-23.md`). Bands for two models
never run on these boards (OLMo-2 1B, Granite-3.3 2B) were fixed before their runs (M9-S168 / S169); registered reading on both chips: **"fails forward"** (OLMo-2 1B inside its band, Granite-3.3 2B below it: 0.35 against a band of 0.74 to 1.0 on the 8 Gen 3).

**What stays from v1:** the frozen margin law ordered settings correctly on unseen GSM8K prompts on both chips (M9-S122 P4) and
found the changing prompts in 3 of 4 arms (P5); it is reported as a ranking aid in the appendix, with its rate predictions (P1 2 / 4)
and the failed flag on the 8 Elite. It is not a law of the rate.


## Appendix A.4.7 (v1 of §4.7, kept)
### v1: Can it be predicted? A ranking and flagging tool, forward-tested (11.13)
A two-mechanism law (garbage runs, plus near-tie flips where run-to-run noise exceeds a token's top-1 / top-2 margin) was frozen
and then tested on a prompt family it had not seen (GSM8K questions joined into long prompts), predictions written before the
passes (M9-S122, both chips):

| what it is asked | v75 (D 4 threads, T 3) | v79 (D 6 threads, T 5) | registered reading |
|---|---|---|---|
| **order of the settings** (which changes more) | correct | correct | **P4 pass, both chips** |
| **which prompts change** (AUC within a length, ≥ 0.70) | 0.72 / 0.88 | D fail, T5 pass | **P5 pass 3 / 4 arms** |
| **flag the riskiest 20 %** (catch ≥ 40 % of changed pairs) | **42 % / 91 %** | 25 % / 35 % | **works on v75, not on v79** (M9-S126) |
| the change rate itself (predicted vs observed) | D over-predicted (0.125 vs 0.076), T passes (0.078 vs 0.053) | D under-predicted (0.356 vs 0.471), T5 passes (0.062 vs 0.049) | P1 pass 2 / 4 |

**Reading.** The law is useful as a **ranking and flagging tool**: it orders settings correctly and, where changes come from
near-ties (v75, and v79 below the default), it points at the replies most likely to change. It does **not** give the rate
reliably on a new family, and it does not work where garbage runs dominate (v79 default), which are not margin-driven. The
exact-rate form and its fits go to the appendix (`prediction_formulas_v2_2026-11-22.md`).

## 4.8 Does the weight format matter? (M9-S178, M9-S179; reports/nd/m9_s178_s179_quantization_2026-11-25.md)
20 agent prompts × 5 per arm, default against the fix, two passes per format. **The race is not a 4-bit artifact** (3B: 20 / 20 prompts vary in Q4_0 and Q8_0 on both chips) and **the fix holds in every format and model tested** (0 prompts varying in every fixed arm). 3B changed calls: 8 Gen 3 Q4_0 157 / 196, Q8_0 189 / 196 (registered "Q8_0 changes more often", p = 4×10⁻⁷); 8 Elite Q4_0 138 / 195, Q8_0 134 / 196 ("no format effect shown", p = 0.66). **Post hoc (not registered, bench/nd_heat_format.py):** on the 8 Gen 3 the Q8_0 arms ran much hotter (194 / 196 calls ≥ 80 °C against 1 for Q4_0; Q8_0 calls are 1.3× slower), and at those temperatures both formats change nearly every call (97 % against 93 %); on the 8 Elite the two ran at the same temperatures (163 and 165 calls ≥ 80 °C). So no format effect on the rate is claimed. Small models repeat at the default on the 8 Gen 3 in every format (Gemma 3 1B 1 changed call in 588, Qwen3-1.7B 4 in 392, Qwen2.5-0.5B 0 in 392). **[PENDING: M9-S179 on the 8 Elite (gemma-3-1b from the arm logs only: F16 repeats at the default, Q4_0 15 / 10 and Q8_0 5 / 4 prompts varying; F16 calls 1.7× slower; heat test M9-S185 queued)]**.
