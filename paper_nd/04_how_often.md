# 4 How often, where, and on which runtimes (DRAFT v1, S, 2026-11-22; replaces v0 of 13 Nov)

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
varies (M9-S38, S45b; τ −0.87 / −0.80); on v79 at 6 threads every length from 110 tokens varies (M9-46).

## 4.2 Garbage runs (v79 only)
At the default on v79, a run can turn into "@" tokens with non-finite log-probabilities: 95 / 108 replies on 2.5 k-token prompts
(M9-25), 514 / 1,000 GSM8K replies (M9-41). Never on v75. **Garbage also appears at 5 threads on long prompts** (18 of 800 runs,
M9-S116), never at 3 threads or with the HMX cap. **It arrives in bursts:** after a garbage run the next is garbage 74–89 % of
the time, against 0.4–3 % after a clean one (three data sets, post hoc; `prediction_formulas_v2_2026-11-22.md` §3), so a
session's garbage share swings 3× between sessions with the same settings. One data set (ST-1) shows no persistence (unexplained).

## 4.3 Heat amplifies it; session age does not
- **v79 stock:** odd calls already at a cool start (0.23–0.27 at 35–38 °C), rising to 0.86 at 88 °C; the odds double every
  13.0 °C (likelihood; 13.4 °C by Theil–Sen on per-pass rates) (M9-S103). Cooling pauses cut the odd calls by ~65 %; restarting
  the server does nothing (M9-S103, M9-S84). [PENDING M9-S125: randomised hot / cool blocks, so heat is assigned, not observed.]
- **v75:** with the partly fixed 75 µs build the chip is clean below ~58 °C and varies above ~60 °C (M9-S84); the stock default
  varies on a cool chip too (m9 baselines, M9-S116 first passes at ~38 °C).
- Within a temperature band, the share does not grow with passes since the restart (post hoc, `review_2026-11-21.md` A).

## 4.4 Other runtimes on the same NPU
| runtime | SM8650 (v75) | SM8750 (v79) | source |
|---|---|---|---|
| **Qualcomm Genie** (3B v75 / 1B v79) | 1 odd in ~1,800 stress calls (chip ≤ 84.5 °C) | **89 odd in ~2,100**; 88 of 89 above 85 °C | ST-1, ST-2; `review_2026-11-21.md` B |
| Genie, cool hold (each call starts ≤ 80 °C) | – | 2 / 300 odd (starting at 67 and 75 °C): heat is not the whole cause [PENDING B arm] | M9-S121 |
| **Google LiteRT** (Gemma 3 1B q4) LITE / MEDIUM | 0 / 20, 0 / 20 | 0 / 20, 0 / 20 | M9-S117 |
| LiteRT **VERY HARD** (2 processes, long, 300 pieces) | **11 and 12 / 20 prompts; 22 + 20 odd of 1,192 (3.5 %)** | **14 and 11 / 20; 20 + 16 of 1,196 (3.0 %)** | M9-S117 |
| LiteRT, one process, same prompts, hotter | 0 / 598 (median 82.6 °C) [interim; PENDING A3, A2] | – | M9-S119 |
| llama.cpp, Gemma 3 1B, LiteRT's tiers | LITE / MEDIUM 0; VERY HARD 1 / 598 odd | [PENDING rerun] | M9-S118 |

LiteRT's VERY HARD changes do not follow heat (flat by thirds of the session; the SM8750 is 17 °C hotter at the same rate; post
hoc). Caveat: given raw prompts, LiteRT's Gemma continues the filler text while llama.cpp's answers the maths (§8); [PENDING
M9-S120b: both on prompts LiteRT answers].

## 4.5 Everything else repeats
Every non-NPU path repeats on every device: board CPU and Adreno GPU (ST-1), Apple Metal (0 / 196, M9-S70; 0 in 6 / 6 sets,
M9-S107; 0 / 300, ST-1), LiteRT on the CPU (0 / 196, M9-S66). Both non-Qualcomm NPUs repeat: the **Apple Neural Engine** on a full
Llama 3.2 1B, 0 odd in 2,100 calls including 900 back to back and all cores loaded (ST-1a) [PENDING ST-1a2: bigger model, hot];
**Intel's NPU**, 0 of 2,700 calls (ST-1i, ST-1i2), and **0 / 300 hot** (ST-1i3 arm H, median 101 °C; its answers equal the cool
ones on 12 / 12 prompts), and unchanged across a 1.75× speed change after a reboot (ST-1i2 S_b). [PENDING M9-S123: MediaTek and
Google Tensor NPUs, 30 Nov.]

## 4.6 Averaged metrics hide it
Perplexity agrees within 0.01 % between default and fixed runs on five models (v79), on the SM8650 and on the phone, although the
per-chunk sequences differ (e.g. in 4–14 of 100 chunks, M9-S112); no run comes near Cai et al.'s > 1000 (M9-S108, S114, S115).
All perplexity runs were cool or warm (≤ 60 °C on the default), so hot perplexity is untested. GSM8K's pass-to-pass accuracy
spread on v79 is 5× what independent answer changes would give (one pass can be off by ±0.2) (v1 §5).

## 4.7 Can it be predicted? (post hoc, forward test pending)
A two-mechanism law (garbage runs, plus near-tie flips where run-to-run noise exceeds a token's top-1 / top-2 margin),
fitted to flips: within a prompt family the change rate is predicted within 1–6 %; on a new family (boiler-agent prompts) 26–48 %
low, the shortfall sitting at 0.01–0.1-nat near-ties; which replies change is picked out with AUC 0.82–0.90 within a prompt
length; settings are ranked correctly (4 / 4, registered M9-S116). Re-asking only the riskiest 20 % of prompts would catch
70–82 % of changes on v75 (27–49 % on v79, where garbage dominates). [PENDING M9-S122 and M9-S126: the registered forward test.]
