# nd module 9, amendment M9-S49 (#24) / chained multiplies, SM8750 part: report

## Status
DONE (SM8750 part). Amendment M9-S49 (`reports/nd/m9_cause_prereg.md`, fixed `086166a` before any run). Idea, test code and
driver by S (`paper_nd/patches/s24_chain/`, `results/nd/run_m9_s49.sh sm8750`); G's repeat mode and build `pin-s24chain`
(`e5b5ecbc0`); run by G's session unchanged; scored by S. The SM8650 part is queued.
- **When:** 2026-11-17, 03:40–04:25 laptop time (G's). **Board:** SM8750 `1d9c8f40`, package `pin-s24chain` checked by
  sha256 before any arm.
- **Reading (registered): 3, "rare in a short chain".** 4 odd runs in 8,000 at the default 6 threads, all in HMX cases, one
  per case; 0 in 8,000 at 1 thread; no case reaches "reproducible at default threads". **Expected (a guess): 2** ("not in
  a short chain"): **not met** (the 4 odd runs rule out 2).

Q4_0 multiplies at Llama 3.2 3B layer sizes (3072 → 8192 → 3072), 20 cases (dep 1 / 0 × depth 2 / 3 × n = 4, 5, 8, 64,
512), 250 runs per case per arm. Data: `results/nd/m9_chain_sm8750/` (`rates.json`, `chain.json`).

## Validity
| check | result |
|---|---|
| package | `bin/test-backend-ops`, `libggml-hexagon.so`, `libggml-htp-v79.so` equal by sha256 to `results/nd/pin-s24chain.sha256` |
| probe | 20 complete REPEAT lines, `GROUP_END rc=0`, 10 s |
| arms | D_a, T1_a, T1_b, D_b: each `GROUP_END rc=0`, 20 REPEAT lines, none "not supported" or failed |
| cooling | ≤ 36.0 °C and ≥ 10 min before each arm (started at 32.3–35.7 °C; 47–58 °C after) |
| time | 1.4 min per D arm, 2.3 min per T1 arm (each arm 5,000 chain runs) |

## Results
| | default 6 threads (D_a + D_b) | 1 thread (T1_a + T1_b) |
|---|---|---|
| odd runs, 16 HMX cases (n ≥ 5) | **4 of 8,000** (D_a 1, D_b 3) | **0 of 8,000** |
| odd runs, 4 control cases (n = 4, HVX only) | 0 of 2,000 | 0 of 2,000 |
| pooled one-sided Fisher p (HMX cases, D > T1) | 0.062 | |

The four cases with an odd run (each 1 of 500 at D, 0 of 500 at T1, per-case reading "very rare"):

| case | arm | run that differed | bytes differing |
|---|---|---|---|
| dep 1, depth 3, n = 5 | D_b | 191 of 250 | 127 of 163,840 |
| dep 1, depth 2, n = 8 | D_b | 177 | 11,241 of 98,304 |
| dep 1, depth 2, n = 64 | D_a | 248 | 128 of 786,432 |
| dep 0, depth 3, n = 8 | D_b | 238 | 125 of 262,144 |

## Reading (as registered)
- No case "varies at 1 thread too"; no odd run in the n = 4 control: no flag before the reading.
- No case with n ≥ 5 is "reproducible at default threads" (each has 1 odd run): not reading 1.
- 4 odd runs at D, not 0: not reading 2.
- **Reading 3, "rare in a short chain".**

## What it means, in plain words
1. **Two or three multiplies back to back do not give a usable reproduction on the SM8750:** 4 runs in 8,000 differed,
   too few and spread over four different cases.
2. **But they are not clean either.** One multiply alone on this chip gave 0 in 4,000 (M9-40); here the chains gave 4,
   all at the default thread count, all above the HMX switch, none at 1 thread and none in the HVX-only control. That is
   the same pattern as the full model, at a far lower rate. Taken alone, the 4 against 0 is not significant (p = 0.06).
3. **The search for a short reproduction moves up**, towards what the chain still lacks: attention, the KV cache, or token
   steps run back to back.

## Post hoc, labelled (not in the rule)
- **All four odd runs came late in their arm** (runs 177, 191, 238, 248 of 250), as M9-44's odd calls came only after call
  100 of a session. With four events this is a description, not a finding.
- **Three of the four changed about 125 bytes** (a few dozen output values); one changed 11,241 bytes of 98,304.
- **Chains against one multiply (M9-40, same chip):** 4 / 8,000 against 0 / 4,000 at default threads; not tested.

## Verification
| step | result |
|---|---|
| ran it | 4 arms × 20 cases × 250 runs, all `rc=0` (G's session) |
| self-tests | `tests/test_nd_opaudit.py` 12 pass (the 5 chain tests caught 5 of 5 mutations, 086166a) |
| independent re-derivation | odd runs recounted from the raw REPEAT lines with awk (min(k, runs − k), split by n): D_a 1, D_b 3, T1 0 + 0, n = 4 control 0 in every arm; equal to `chain_reading`'s 4 / 8,000 and 0 / 8,000 (relative difference 0) |
| mutation check | not applicable (no new code) |

## Direction checks
| claim | expected | measured | |
|---|---|---|---|
| 1 thread is slower than 6 | slower | 2.3 vs 1.4 min per arm | OK |
| the HVX-only control does not vary | 0 | 0 of 4,000 | OK |

## Disagreements recorded, not resolved
- **Expected reading 2, got 3.** The guess rested on M9-40's 0 / 4,000 for one multiply.

## Blocked / needs a decision
- None.

## What I could not verify
- Whether the late timing of the odd runs is real (four events).
- Whether a longer chain (attention, KV cache) reaches "reproducible": not in this design.
