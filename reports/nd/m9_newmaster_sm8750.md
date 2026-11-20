# M9-S59 (#46): is the bug still in the newest llama.cpp master? SM8750 — report

## Status
DONE. Amendment M9-S59 + its addendum (`reports/nd/m9_cause_prereg.md`, both fixed before any call). S's design, G built
and ran it (17 Nov), S scored it. **Reading: "persists on the newest master"** (expected: persists).

## Result
SM8750 `1d9c8f40`, master **`a49db739f`** (17 Nov, a descendant of `9214bdb55`, built in the v0.8 toolchain image by
digest; recorded in `results/nd/m9_s59_build.txt` before any run), Llama 3.2 3B Q4_0, NPU lane, the 20 agent prompts × 5
per arm, first 2 calls set aside. Every lane log shows the master commit and `offloaded 29/29 layers`; master reports
`hwinfo: threads 8, hvx 6` at its default (G's 18:17 correction: 6 HVX threads, as on the pinned build).

| arm | setting | share bit-identical | prompts varying (of 20) | odd calls | failed | median call |
|---|---|---|---|---|---|---|
| D_a | master default (6 HVX) | **0.116** | 18 | 52 | 1 | 2.34 s |
| T3_a | `GGML_HEXAGON_NHVX=3` | **1.000** | 0 | 0 | 0 | 2.44 s |
| T3_b | `GGML_HEXAGON_NHVX=3` | **1.000** | 0 | 0 | 0 | 2.44 s |
| D_b | master default (6 HVX) | **0.057** | 19 | 50 | 6 | 2.31 s |
| N6 | `GGML_HEXAGON_NHVX=6` (= the default here) | 0.002 | 20 | 60 | 0 | 2.31 s |
| UB4 | `-ub 4` (HMX never used) | 1.000 | 0 | 0 | 0 | 15.28 s |
| UB5 | `-ub 5` (HMX used) | 0.000 | 20 | 74 | 0 | 10.40 s |

No "@" replies in any arm.
- **Reading:** D < 0.95 in both passes (0.116, 0.057): **"persists on the newest master"**.
- **Reported beside it:** 3 threads 1.000 / 1.000, as on the pinned build. **The HMX switch is unchanged on master** (UB4
  1.000, UB5 0.000; M9-37 / M9-S48's pattern). N6 is a third default pass (the addendum's arm; G found master's default
  is already 6 HVX here), 0.002.
- **So:** the November Hexagon changes merged before a49db739f (among them #31744 tiling robustness and #32144, whose notes
  merge the FENCE buffer into the main shared buffer) do not remove it.

## Verification
| step | result |
|---|---|
| ran the measures | `bench.nd_probs analyse` + `bench.nd_tune` per arm → `results/nd/m9_newmaster_sm8750/result.json` |
| independent re-derivation | prompts varying recounted from raw rows with separate code (distinct `(token id, logprob)` sequences): 18 / 0 / 0 / 19 / 20 / 0 / 20, equal to the tool in every arm |
| validity | lane logs: master commit, `hvx` 6 / 3 / 6 as set, `n_ubatch` 4 / 5 for UB4 / UB5, 29/29 layers |

## What I could not verify
- One chip (no SM8650 twin on master since M9-13, 11 Nov); one model; the 20 agent prompts. D_b had 6 failed calls
  (server errors), left out as in every run.
