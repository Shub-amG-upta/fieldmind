# nd module 9, filler M9-S110 / long prompts and multi-turn chats at the default vs the fix, v79: report

## Status
DONE. Filler M9-S110 (`reports/nd/m9_cause_prereg.md`, fillers block, fixed 2026-11-21 04:39 before any call): M9-S102's design
with SM8750 values; readings and validity as M9-S94.
- **When:** 2026-11-21, ending 13:20.
- **Board:** SM8750 `1d9c8f40`, stock 99b95488c, Llama 3.2 3B Q4_0.
- **Arms:** D = 6 HVX threads, F = `GGML_HEXAGON_NHVX=3`; order D_a F_a F_b D_b; set L = `nd_long27.json`, set M =
  `nd_multiturn20.json`.

Data: `results/nd/m9_longprompt_sm8750/` (`result.json`).

## Results
First 2 calls set aside. **Null** = calls with a null log-probability ("@" garbage); they are counted separately and left out of
the bit-identical share.

| arm | set | hvx | share | prompts varying | odd | null | failed | median call |
|---|---|---|---|---|---|---|---|---|
| D_a | L | 6 | 0.0395 | 9 / 18 | 34 | **81** | 0 | 7.21 s |
| D_a | M | 6 | 0.0067 | 20 / 20 | 63 | 0 | 4 | 2.10 s |
| F_a | L | 3 | **1.0000** | 0 / 27 | 0 | 0 | 0 | 7.93 s |
| F_a | M | 3 | **1.0000** | 0 / 20 | 0 | 0 | 0 | 2.30 s |
| F_b | L | 3 | **1.0000** | 0 / 27 | 0 | 0 | 0 | 7.85 s |
| F_b | M | 3 | **1.0000** | 0 / 20 | 0 | 0 | 0 | 2.30 s |
| D_b | L | 6 | 0.0586 | 9 / 25 | 31 | **77** | 0 | 7.10 s |
| D_b | M | 6 | 0.0062 | 20 / 20 | 72 | 0 | 2 | 2.11 s |

## Pre-registered reading
- **Validity:** D varies in both D arms for both sets (share < 0.95), so both sets give a fix reading. `hwinfo` hvx 6 in D
  and 3 in F.
- **L (long prompts): 1, "the fix holds".**
- **M (multi-turn chats): 1, "the fix holds".**
- **Expected:** 1 for both. **Held.**

## What it means, in plain words
1. **On v79 the default breaks long prompts badly:** about 60 % of D's L calls were "@" garbage (81 and 77 of 135).
2. **Multi-turn chats vary on every prompt** at the default. Unlike the phone (M9-S102), where M did not vary.
3. **The 3-thread fix removes both completely:** 0 odd, 0 garbage. Cost on long prompts about +10 % (7.9 vs 7.2 s), on chats
   about +9 %.

## Verification
| step | result |
|---|---|
| ran it | 8 arm-sets, 940 calls; lane logs show hvx 6 / 3 |
| self-tests | `bench.nd_probs` / `bench.nd_tune` unchanged |
| independent re-derivation | prompts varying and odd calls by `record_hash` modes (a separate route from the share): F 0 in every arm-set, consistent with share 1.0; D 9–20 varying, consistent with shares 0.006–0.059 |
| mutation check | not applicable (no new code) |

## Disagreements recorded, not resolved
- **M varies on v79 but not on the v73 phone** (M9-S102). Chip, model size or temperature: not separated.

## What I could not verify
- **Chip temperature per call** (not analysed here).
