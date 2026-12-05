# nd module 9, amendment M9-13 / current llama.cpp master on the SM8650 (v75): report

## Status
DONE. Amendment M9-13 (`reports/nd/m9_cause_prereg.md`, fixed 2026-11-13 about 22:05, before these runs). Shubham ran it;
G read it.
- **When:** MA_D on 2026-11-13 23:47; the other 7 arms (the "M9-13 resume", new deadline set in M9-22) on 2026-11-14
  22:13 → 2026-11-15 00:03, laptop time.
- **Board:** SM8650 `ab8f6592`.
- **Build:** llama.cpp master `adde94c11`, package `/data/local/tmp/llm/nd_m3/master-adde94c` (141 / 141 files equal by
  sha256 at push; every lane log shows `build … (adde94c11)`).
- **Raw data:** Shubham's commit `5d785d9` on `sm8650-m9-22`, merged into `nd-paper` (`af24dd4`). Data:
  `results/nd/m9_master_sm8650/`.

Synthetic plant data; only model calls run on the board; no energy figures.

## Results
Llama 3.2 3B Q4_0 (`5aa3ece5…`), NPU lane, 20 agent prompts × 5 calls, 0 failed calls in all 800. Every lane log reads
`hwinfo: threads 6, hvx <n>`, with `hvx` equal to the setting. **Master's default on this chip is hvx 4**, the same as
the pinned build's default.

| setting | bit-identical, pass A / B (primary) | first call set aside (secondary) | reply pairs differing | median call | °C before → after | pinned build, same setting (M9-11) |
|---|---|---|---|---|---|---|
| default (hvx 4) | **0.0% / 0.0%** | 0.0% / 0.0% | 36 / 25 of 200 | 2.95 / 3.04 s | 33.3→66.3 / 32.0→65.1 | 0.0% / 0.0% |
| NHVX = 1 | **99.4% / 99.4%** | 100% / 100% | 0 / 0 | 5.97 / 6.00 s | 32.5→55.8 / 32.1→56.2 | 100% / 100% |
| NHVX = 2 | **100% / 95.7%** | 100% / 95.7% | 0 / 0 | 3.72 / 3.68 s | 32.8→62.0 / 32.1→63.6 | 85.8% / 83.8% |
| NHVX = 3 | **44.4% / 53.2%** | 44.4% / 53.2% | 16 / 12 | 3.14 / 3.10 s | 31.8→65.1 / 32.1→64.3 | 45.7% / 32.9% |

- **Order:** pass A ran D, 1, 3, 2; pass B ran 2, 3, 1, D (as registered). MA_D ran 22 h before the rest.
- **N = 1 below 100%:** in both passes, only because of each session's first call (100% once it is set aside). This is
  the cold-start effect already seen in M9-12.

## Pre-registered readings
1. **Default: "persists in current llama.cpp"** (reading 1): D < 0.95 in both passes (0.000, 0.000).
2. **Thread relation** (M9-8 rules, `analysis.py`, nmax 3, on N = 1–3): **"graded"**, τ_b = −0.62 (pass A −0.33,
   pass B −1.00, same sign). Not a threshold: pass B at N = 2 is 0.957, below 0.99.

## What it means, in plain words
1. **Current llama.cpp still varies on the SM8650 at its default**, as on the SM8750 (M9-14: 5.7% / 1.7%). The 54
   Hexagon commits since our pin do not fix it on either chip.
2. **Fewer HVX threads still help on master**, as on the pinned build; master at 2 threads looks a little better than
   pinned (100% / 95.7% against 85.8% / 83.8%). That comparison is post hoc and across days; it is not read.
3. **For the paper:** the effect is not a property of an old build. On both chips and both builds, the default varies
   and 1 thread does not.

## Verification
| step | result |
|---|---|
| ran it | 8 arms, 800 calls, 0 failed; build and `hvx` checked in every lane log |
| self-tests | `results/nd/m9_threads_sm8750/analysis.py --selftest` (the rule used for the thread reading): 9 checks passed |
| independent re-derivation | prompts varying, by sha256 of each call's whole token, log-probability and top-alternative record (not the per-position share): D 20 / 20 and 20 / 20; N = 1 1 / 20 and 1 / 20 (the first call); N = 2 0 / 20 and 1 / 20; N = 3 12 / 20 and 11 / 20. Agrees with the shares in every arm |
| mutation check | not applicable (no new code; existing rule reused) |

## Direction checks
| claim | expected | measured | |
|---|---|---|---|
| more HVX threads, less repeatable (v75, master) | share falls with N | 99.4–100% → 95.7–100% → 44–53% → 0% | OK |

## Disagreements recorded, not resolved
- **MA_D ran 22 h before the other seven arms** (the resume). Pass A therefore mixes two sessions of the board. Its value
  (0.0%) equals MB_D's, so this does not change the reading.

## Blocked / needs a decision
None.

## What I could not verify
- **Board time and laptop load** during Shubham's run (his laptop drove it); latency is reported as measured.
