# Gate stage 1 / the gate measured on the board — report

## Status
DONE. **Primary: "the gate keeps accuracy"** (C − A group top-1 +0.003, 95% interval −0.005 to +0.013, 34 scored
episodes) while removing **33% of the model calls** and **31% of the wall time**. A2 noise control: not noisy
(|A2 − A| = 0.004). Secondary: the code trick D against the LLM (C) on unsure ticks **"undetermined"** (−0.022), on all
scored ticks **"the code trick matches the LLM"** (−0.016); B (never ask) against A: −0.126. Pre-registration
`reports/gate_stage1_prereg.md` (amendments 1–6, all before the results they could affect); scorer
`bench/gate_stage1.py`, primary committed `5cee4ea` before it was run on the TEP arms, secondary `40e94f7` before any
B or D accuracy was read.

Board: SM8650 `ab8f6592`, pinned 99b95488c (default threads), Llama 3.2 3B Q4_0 (NPU lane) and Gemma 3 1B (CPU lane);
agent code on the laptop, so tick times are laptop times. Runs 2026-11-16 00:52–11:05. Dev episodes only; synthetic
plants. Data: `results/benchmarks/gate1_{A,C}_{boiler,cf,tep}/`, `results/gate/stage1_primary.json`.

## Results (primary)
| | episodes scored | scored ticks | A (always) | C (gate) | C − A | 95% interval |
|---|---|---|---|---|---|---|
| **all plants** | **34** | 3,902 | **0.546** | **0.548** | **+0.003** | **[−0.005, +0.013]** |
| boiler | 8 | 809 | 0.776 | 0.782 | +0.006 | [−0.005, +0.022] |
| Cranfield | 6 | 500 | 0.310 | 0.320 | +0.010 | [−0.011, +0.048] |
| TEP | 20 | 2,593 | 0.520 | 0.520 | 0.000 | [−0.009, +0.015] |

38 episodes paired (none unpaired); the 4 no-fault episodes have no scored ticks. Per-plant intervals are reported,
not read (the rule is on all plants).

**Reading (as registered): "the gate keeps accuracy"** (lower end −0.005 ≥ −0.02).
**Expected (a guess):** "keeps accuracy", removing about a third of the calls. **Met** (33.3%).

## Cost (reported beside the primary)
| | A | C | removed / saved |
|---|---|---|---|
| diagnostician calls (NPU) | 6,077 | 4,056 | **33.3%** |
| verifier calls (CPU) | 266 | 271 | – |
| wall time | 19,827 s | 13,620 s | **31.3%** |
| NPU server CPU time | 27,523 s | 18,598 s | 32.4% |
| energy saved, (A − C) NPU calls × 0.1755 J | | | **355 J** (fuel-gauge reading as read) |

By plant: boiler −56% calls / −53% time; Cranfield −58% / −56%; TEP −30% / −28%.

## Secondary: A2, the noise control (A run again, boiler + Cranfield; finished 12:00)
| | episodes scored | A | A2 | A2 − A | 95% interval | ticks differing right/wrong |
|---|---|---|---|---|---|---|
| boiler + Cranfield | 14 | 0.598 | 0.602 | **+0.004** | [0.000, +0.012] | 5 of 1,309 |
| boiler | 8 | 0.776 | 0.782 | +0.006 | | |
| Cranfield | 6 | 0.310 | 0.310 | 0.000 | | |

**Registered check:** |A2 − A| = 0.004 ≤ 0.02, so **the board comparisons are not flagged as noisy.**
Post hoc: the gate's boiler gain (+0.006) equals the A-to-A2 difference on boiler (+0.006), so it is within run-to-run
noise; the primary reading does not rest on it. Data: `results/gate/stage1_A2_noise.json` (scored with
`bench/gate_stage1.py`'s functions, A2 in place of C).

## Secondary: B (never ask) and D (code trick), finished 14:03
B and D ran on the SM8650 with the same lanes (amendment 1). **Validity:** 76 / 76 runs `rc=0`; `diag_calls` = 0 in
every B and D run (0 invalid). Unsure ticks = arm C's recorded tie or weak (amendment 6). Data:
`results/benchmarks/gate1b_{B,D}_*/`, `results/gate/stage1_secondary.json`.

| comparison | ticks | first arm | second arm | difference | 95% interval | reading (registered) |
|---|---|---|---|---|---|---|
| **D − C, unsure ticks** | 2,279 | C 0.511 | D 0.490 | **−0.022** | [−0.065, +0.015] | **undetermined** |
| **D − C, all scored ticks** | 3,902 | C 0.548 | D 0.532 | **−0.016** | [−0.044, +0.007] | **the code trick matches the LLM** |
| **B − A, all scored ticks** | 3,902 | A 0.546 | B 0.420 | **−0.126** | [−0.244, −0.026] | reported (no rule) |

- **D − C, unsure ticks:** not "matches" (−0.022 is below −0.02, and the lower end −0.065 is below −0.05); not "LLM beats
  the trick" (needs ≤ −0.05 with the upper end < 0). Step 0b read the same ("undetermined", −0.031).
- **B − A:** without the model and without the trick, the agent loses 12.6 points. D gets most of that back without any
  model (0.532 against B's 0.420).
- **Post hoc, by plant (not in the rule):** D − C on unsure ticks: boiler −0.155 (317 ticks), Cranfield −0.034 (262),
  TEP +0.005 (1,700). The LLM's edge over the trick sits on boiler; on TEP, where most unsure ticks are, the trick does as
  well. B − A: boiler −0.074, Cranfield −0.116, TEP −0.144.

## What it means, in plain words
1. **Asking the model only when the code is unsure gives the same accuracy as asking it every tick.** The difference is
   0.3 points, and the 95% interval stays within one point either way.
2. **It removes a third of the model calls and of the run time** (more than half on boiler and Cranfield; 30% on
   TEP, where the code is unsure more often).
3. **Where the gate changes right-or-wrong at all, it is rare and balanced:** 50 of 3,902 scored ticks differ between
   the arms (boiler 7 better / 2 worse, Cranfield 8 / 3, TEP 15 / 15). TEP's two arms are equal to four decimals
   because its 30 changed ticks cancel exactly.

## Verification
| step | result |
|---|---|
| ran the module | `bench/gate_stage1.py` on the 6 arm folders: 38 paired episodes, 0 unpaired, reading as above |
| self-tests | `tests/test_gate_stage1.py`: 10 passed (7 primary, 3 secondary), run with the bytecode cache off |
| independent re-derivation | per-episode group top-1 from the scorer's tick walk against the evaluator's `RESULTS.md` column (a separate code path), 68 episode-arms: all agree to the table's 2 decimals (5 differ only in rounding a trailing 5, e.g. 0.855 → 0.85 vs 0.86) |
| independent re-derivation (secondary) | D and B all-tick group top-1 from the evaluator's `RESULTS.md` tables, weighted by scored ticks: D 0.5318 against the scorer's 0.5323, B 0.4196 against 0.4203 (differences from the tables' 2-decimal rounding) |
| mutation check | primary 5 / 5 caught (bar −0.02 → −0.05; "keeps" loosened; unpaired let in; episode means for pooled ticks; bootstrap +0.03). Secondary 6 / 6 caught (clear counted as unsure; D's regime in place of C's; trick bar −0.05 → −2.0; invalid runs let in; sign of D − C flipped; "matches" loosened). All rerun with the bytecode cache off, after a stale `.pyc` once gave a false failure |

## Direction checks
| claim | expected | measured | |
|---|---|---|---|
| C makes fewer model calls than A | fewer | 4,056 vs 6,077 | OK |
| C takes less wall time than A | less | 13,620 vs 19,827 s | OK |

## Constants introduced
| symbol | value | provenance | range | affects |
|---|---|---|---|---|
| J per call | 0.1755 J | registered in `gate_step0b_prereg.md` (M9-S34 N4_a, N4_b mean gross; fuel-gauge reading as read) | – | energy saved only |

## Disagreements recorded, not resolved
- None with the expectation.

## Blocked / needs a decision
- None.

## What I could not verify
- **Run-to-run noise on TEP:** A2 covers boiler and Cranfield only, as registered.
- **Tick times are laptop times**; only the model calls ran on the board.
- **Energy** is the fuel-gauge reading as read, at the registered J per call; it follows call time.
