# nd module 9, amendment M9-14 / current llama.cpp master on the SM8750: report

## Status
DONE. Amendment M9-14 (`reports/nd/m9_cause_prereg.md`, committed `3ec254b` before any run).
- **When:** 2026-11-14, 03:30–05:33 laptop time.
- **Board:** SM8750 `1d9c8f40`, the boot of 23:59.
- **Build:** llama.cpp master `adde94c11` (11 Nov), the Docker build with `libggml-htp-v79.so`. Pushed to
  `/data/local/tmp/llm/nd_m3/master-adde94c` at 03:30; 141 of 141 files equal by sha256; `--version` prints commit
  adde94c11.

Synthetic plant data; only model calls run on the board; no energy figures. Latency was measured under laptop load.
Data: `results/nd/m9_master_sm8750/`.

## Results
Llama 3.2 3B Q4_0 (the same file as every other arm), NPU lane, 20 agent prompts × 5 calls. Master's log reads
`hwinfo: threads 8, hvx <n_hvx>`, and every arm's `hvx` equals the setting. **Master's default on this chip is hvx 6**, the
same as the pinned build's default.

| setting | bit-identical, pass A / B | first call set aside (secondary) | reply pairs differing | failed | median call | pinned build, same setting (M9-8) |
|---|---|---|---|---|---|---|
| default (hvx 6) | **5.7% / 1.7%** | 5.7% / 1.7% | 20 / 37 | 0 / 1 | 2.19 / 2.21 s | 0.5% / 0.0% |
| NHVX = 1 | **100% / 100%** | 100% / 100% | 0 / 0 | 0 / 0 | 4.85 / 4.85 s | 100% / 100% |
| NHVX = 3 | **100% / 100%** | 100% / 100% | 0 / 0 | 0 / 0 | 2.42 / 2.41 s | 100% / 100% |
| NHVX = 6 | **10.4% / 5.7%** | 10.4% / 5.7% | 25 / 14 | 0 / 0 | 2.22 / 2.22 s | 0.5% / 0.0% |

- **Chip temperature:** every arm started at 31.9–34.9 °C and ended at 62–81 °C, rising with N.
- **Failed call:** the one at the default is the "@" token.

## Pre-registered reading
**"Persists in current llama.cpp":** the default is < 0.95 in both passes (0.057, 0.017).
- **Thread relation on the master build (descriptive):** N = 1 and 3 are 100%, and N = 6 varies, in both passes.
  tau-b over N = 1, 3, 6 is −0.77.
- **The pinned build's relation is reproduced at the three N tested.**
- **Expected:** no prediction was made.

## What it means, in plain words
1. **Current llama.cpp still gives different answers to the same prompt on the SM8750 at its default setting,** despite
   54 Hexagon commits since our pin, including a rewrite of the matrix-multiply code and of the thread pool.
2. **The thread rule carries over unchanged:** 1 or 3 HVX threads make it fully repeatable; 6 (the default) does not.
3. **Speed is about the same as the pinned build** at each setting (2.2 s at the default, 2.4 s at 3 threads, 4.85 s at
   1 thread).
4. **For the paper:** the effect is not tied to an old version. Together with the SM8650 master arm (0.0% at the default,
   M9-13 pass A, the rest pending), the effect holds on the current upstream code on both chips.

## Verification
| step | result |
|---|---|
| ran it | 8 arms, 800 calls, 1 failed ("@"); lane logs confirm hvx = N and the master build; package hash check before any call |
| self-tests | `analysis.py --selftest` 9 pass; no new code |
| independent re-derivation | the shares were recomputed by a separate implementation: all 8 equal the analyser's (relative difference 0) |
| mutation check | not applicable (no new code) |

## Direction checks
| claim | expected | measured | |
|---|---|---|---|
| fewer threads → more repeatable | s(1), s(3) ≥ s(6) | 1.0, 1.0 vs 0.10 / 0.06 | OK |
| fewer threads → slower | latency(1) > latency(6) | 4.85 vs 2.22 s | OK |

## Disagreements recorded, not resolved
- **Master's 6-thread and default shares are a little higher than the pinned build's** (2–10% against 0–0.5%). That is
  inside the spread the default has shown between arms (0–12%, M9-1). Not read as an improvement.

## Blocked / needs a decision
None.

## What I could not verify
- **Whether a newer master than 11 Nov changed anything.**
- **The SM8650 master arms:** 7 of 8 are pending; that board is disconnected.
