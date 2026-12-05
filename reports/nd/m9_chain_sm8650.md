# nd module 9, amendment M9-S49 (#24) / chained multiplies, SM8650 part and both chips: report

## Status
DONE (both chips). Amendment M9-S49 (`reports/nd/m9_cause_prereg.md`, fixed `086166a` before any run). Idea, test code and
driver by S; G's repeat mode and build `pin-s24chain` (`e5b5ecbc0`). SM8750 part: `reports/nd/m9_chain_sm8750.md`.
- **When:** 2026-11-17, 08:14–08:59 laptop time. **Board:** SM8650 `ab8f6592`, `pin-s24chain` pushed and checked by sha256.
- **Reading (registered): 3, "rare in a short chain"**, as on the SM8750. 9 odd runs in 8,000 at the default 4 threads
  (in 6 of the 16 HMX cases), 0 in 8,000 at 1 thread, 0 in the HVX-only control; no case reaches "reproducible".
  **Expected (a guess): 3 on the SM8650. Met.**

## Validity
| check | result |
|---|---|
| package | `bin/test-backend-ops` and 20 libraries equal by sha256 to `results/nd/pin-s24chain.sha256` (pushed 02:16) |
| probe | 20 complete REPEAT lines, `GROUP_END rc=0`, 16 s |
| arms | D_a, T1_a, T1_b, D_b: each `rc=0`, 20 REPEAT lines, none "not supported" or failed |
| cooling | the driver waited for ≤ 35.1 °C and ≥ 10 min before each arm; start readings 29.8–36.3 °C (D_a's 36.3 was read just after the check passed) |
| time | 1.8 min per D arm, 2.8 min per T1 arm |

## Results, SM8650
| | default 4 threads (D_a + D_b) | 1 thread (T1_a + T1_b) |
|---|---|---|
| odd runs, 16 HMX cases (n ≥ 5) | **9 of 8,000** (D_a 3, D_b 6) | **0 of 8,000** |
| odd runs, 4 control cases (n = 4) | 0 of 2,000 | 0 of 2,000 |
| pooled one-sided Fisher p (secondary) | **0.002** | |

Cases with odd runs (per-case rule):
| case | odd at D (of 500) | at T1 | one-sided p | per-case reading |
|---|---|---|---|---|
| dep 1, depth 2, n = 5 | 3 | 0 | 0.125 | undetermined |
| dep 0, depth 3, n = 5 | 2 | 0 | 0.25 | very rare |
| dep 1, depth 2, n = 8 | 1 | 0 | 0.5 | very rare |
| dep 0, depth 3, n = 8 | 1 | 0 | 0.5 | very rare |
| dep 1, depth 3, n = 8 | 1 | 0 | 0.5 | very rare |
| dep 1, depth 3, n = 512 | 1 | 0 | 0.5 | very rare |

## Both chips
| | SM8650 (4 threads) | SM8750 (6 threads) |
|---|---|---|
| odd runs at default, HMX cases | 9 / 8,000, in 6 cases | 4 / 8,000, in 4 cases |
| odd runs at 1 thread | 0 / 8,000 | 0 / 8,000 |
| HVX-only control | 0 | 0 |
| pooled p | 0.002 | 0.062 |
| reading | 3, "rare in a short chain" | 3, "rare in a short chain" |
| one multiply alone (M9-S6c3 / M9-40) | 11 / 4,000 at default, 0 / 4,000 at 1 thread | 0 / 4,000 |

## Reading (as registered)
No flag (no case varies at 1 thread; the control is clean). No case with n ≥ 5 is "reproducible at default threads". 9 odd
runs at D, not 0. **Reading 3, "rare in a short chain"**, on both chips.

## What it means, in plain words
1. **A short chain of multiplies does not give a usable reproduction on either chip.** The variation is there, only at
   the default thread count and only above the HMX switch, but too rare to pin on any one case.
2. **On the SM8650 the pooled pattern is clear** (9 against 0, p = 0.002): chained HMX multiplies do vary at the default
   thread count and never at 1 thread. On the SM8750 the same pattern is weaker (4 against 0, p = 0.06).
3. **Chains are not more fragile than one multiply on the SM8650** (single multiplies there: 11 / 4,000 at default). So
   what makes the full model vary so often (most prompts at the default) is something a short chain still lacks:
   attention, the KV cache, or many token steps back to back.

## Post hoc, labelled (not in the rule)
- **On the SM8650 the odd runs came early in their arm** (first differing run 6, 11, 23, 32, 62, 78 of 250); on the
  SM8750 they came late (177–248). With 9 and 4 events this is a description, not a finding; it does not support a
  "late onset" reading for chains.
- Bytes differing ranged from 87 to 16,683, at most 9.9 % of a case's output (6,093 of 61,440 bytes). (Corrected
  2026-11-17 in the audit: first written as "up to 27 %", which matches no case.)

## Verification
| step | result |
|---|---|
| ran it | 4 arms × 20 cases × 250 runs, all `rc=0` |
| self-tests | `tests/test_nd_opaudit.py` 12 pass (chain tests caught 5 / 5 mutations, 086166a) |
| independent re-derivation | odd runs recounted from the raw REPEAT lines with awk (min(k, runs − k), split by n): D_a 3, D_b 6, T1 0 + 0, control 0 in every arm; equal to `chain_reading`'s 9 / 8,000 and 0 / 8,000 (relative difference 0) |
| mutation check | not applicable (no new code) |

## Direction checks
| claim | expected | measured | |
|---|---|---|---|
| 1 thread is slower than 4 | slower | 2.8 vs 1.8 min per arm | OK |
| the HVX-only control does not vary | 0 | 0 of 4,000 | OK |

## Disagreements recorded, not resolved
- None with the registration. The SM8750 part had expected 2 and got 3 (its report).

## Blocked / needs a decision
- None.

## What I could not verify
- Whether adding attention or a KV cache to the chain reaches "reproducible" (not in this design).
