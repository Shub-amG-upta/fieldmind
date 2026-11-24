# 3 Setup (DRAFT v1, S, 2026-11-22; replaces v0 of 13 Nov; every number traces to `reports/nd/`)

## 3.1 Devices
| device | SoC | NPU | role |
|---|---|---|---|
| Qualcomm QIDK (S) | SM8650, Snapdragon 8 Gen 3 | Hexagon v75 (HVX + HMX) | main board |
| Qualcomm QIDK (G) | SM8750, Snapdragon 8 Elite | Hexagon v79 | second board |
| OnePlus Open (retail phone) | SM8550, Snapdragon 8 Gen 2 | Hexagon v73 | third Hexagon generation |
| MacBook M5 (G) | Apple M5 | Apple Neural Engine; Metal GPU | non-Qualcomm NPU and GPU |
| Lenovo laptop (A) | Intel Core Ultra (Meteor Lake) | Intel AI Boost NPU (arch 3720) | non-Qualcomm NPU |
| vivo X300, Google Pixel [PENDING 30 Nov] | Dimensity 9500 (MT6993); Tensor G5 / G6 | MediaTek APU; Google TPU | M9-S123 |

The QIDKs are developer boards, the others retail devices. The agent and all scoring run on a laptop; only model calls run on
the devices (hard-path timings measured on the laptop are not device timings).

## 3.2 Runtimes and models
- **llama.cpp**, pinned at tag b11371 (commit 99b95488c), built in the Snapdragon toolchain container (`arm64-android:v0.7`,
  preset `arm64-android-snapdragon-release`); `llama-server` with the Hexagon backend (`--device HTP0 -ngl 99`), every lane
  `-c 4096 -np 1 --cache-ram 0 -fit off -lv 4`; NPU use is accepted only when the startup log shows a non-zero HTP0 buffer and
  every layer offloaded. Default HVX threads: 4 (v75), 6 (v79). Newer masters (adde94c11, a49db739f) checked to show the same
  behaviour (M9-13, M9-S59).
- **Models** (GGUF, our recipe: every matrix Q4_0, token embedding Q8_0, and a separate Q8_0 output matrix where the model has one (5 of the 14); published "Q4_0" files are not pure: they contain other tensor types (Q4_1, Q6_K), which we did not test on the NPU, so we
  use pure files; the full list with file hashes is the appendix table): Llama 3.2 3B Instruct (main), Llama 3.2 1B, Qwen3-0.6B / 1.7B,
  Qwen2.5-0.5B / 1.5B / 3B, SmolLM2-1.7B, gemma-2-2b, Gemma 3 1B QAT, Phi-3.5-mini, OLMo-2 1B, Granite-3.3 2B, Llama 3.1 8B (14
  models), and the 3B at Q8_0.
- **Qualcomm Genie** (QNN HTP runtime): AI Hub exports of Llama 3.2 3B (v75) and 1B (v79).
- **Google LiteRT-LM** 0.17.1 on the NPU (QNN runtime 2.50.0, dispatch 2.3.2; Google's Gemma 3 1B q4 builds for each SoC) and on
  the CPU (C API 0.19.1).
- **Apple:** llama.cpp Metal (same GGUF); Core ML / ANEMLL Llama 3.2 1B on the Neural Engine. **Intel:** OpenVINO GenAI
  2026.4.1, Llama 3.2 3B int4 on the NPU.

## 3.3 Workloads
- **Agent prompts:** the requests of FieldMind, a monitoring agent for a 67 t/h industrial boiler (synthetic plant data; L1
  turns sensor readings into facts, the model ranks fault hypotheses, a gate validates every cited fact). 20-, 100- and 200-prompt
  sets; ~0.9–1.1 k tokens each.
- **Long prompts:** FaultExplainer's Tennessee Eastman prompts (~2.6 k tokens), cut to 50–2,500 tokens for length sweeps; the
  boiler-agent prompts joined to 2.5 k+ for the prediction test.
- **Public sets:** GSM8K (100 questions, free-text working, `#### n` answers), MMLU (300, one letter).
- **Perplexity:** `llama-perplexity`, 100 chunks of 512 tokens (M9-S108), and Cai et al.'s 128-token windows (M9-S114 / S115).
- **The stress protocol (ST-1, released):** 12 prompts (6 sources × 1,400 / 2,500 tokens, saved token ids so the chat
  template's date is fixed), 300 calls back to back in one server session; CPU / GPU arms 96 calls; LiteRT tiers LITE / MEDIUM /
  VERY HARD (M9-S117: ≤ 123 / 508 / 844 tokens, 60 / 150 / 300-piece answers, VERY HARD with two NPU processes, hot).

## 3.4 Measurement
- **Decoding:** greedy (temperature 0, top-k 1, seed 0), no prompt cache, one request at a time; the chat template's date is
  pinned (`date_string`) because the board clock rolls over and the date line alone changes about one reply in five (3.1, 3.3).
- **What "differs" means:** two levels. The **record** (generated token ids plus the IEEE-754 bits of the top-20
  log-probabilities) and the **reply text**. A call is **odd** if its record (or text) differs from the prompt's most common one
  in the session; a prompt **varies** if it has two. The first 2 calls of each session are set aside (cold-start effect, M9-17).
  About one in six to seven record differences reaches the text (`review_recheck_2026-11-19.md`); every runtime comparison is
  quoted at the text level (`audit_2026-11-21.md`).
- **Heat:** chip temperature (CPU zones; NPU zones where exposed) every 12 calls or 30 s; cooling rule before each arm: ≥ 10 min
  idle and cpu ≤ 35.1 °C (v75) / 36.0 °C (v79); a watchdog stops runs at 95 °C (105 °C on v79 for LiteRT, M9-S117 note 1).
- **Statistics:** Wilson and prompt-clustered 95 % intervals; zero-count upper bounds (300 calls bound a zero rate below ~1 %,
  2,000 calls below 0.15 %); Fisher exact tests for registered two-arm comparisons (`stats_redo.md`, `stats_appendix.md`).
- **Pre-registration:** every M9 / ST run since 12 Nov was registered, with its readings, before its first call, in
  `reports/nd/m9_cause_prereg.md` (commit before run); post hoc analyses are labelled as such.
- **Energy:** fuel-gauge readings on both boards (the TA's method), reported as read (`energy_*_sm8650.md`, `m9_energy_*`);
  e.g. the 100 µs wait costs +11–16 % energy on v75 (M9-S44).
