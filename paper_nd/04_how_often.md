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
  higher cool base rate. [A second run, M9-S150, is queued.]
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

## 4.7 Can it be predicted? A ranking and flagging tool, forward-tested (11.13)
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
