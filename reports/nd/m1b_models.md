# nd module 1b (A1) / repeat test on 3 more models — report

## Status
DONE — the m1 repeat test on Qwen3-1.7B, gemma-3-1b-it-qat and Qwen2.5-0.5B: NPU and CPU lanes, 2 sessions × 500
calls each, pinned build. 6,000 / 6,000 calls ok, with no incidents. All prompts come from synthetic plant data, and only model
calls run on the board. No energy figures. Data: `results/nd/m1b_models/`.

## Results
The same 100 dev requests and settings as m1 (temperature 0, seed 0, `cache_prompt` false, grammar, cap 60, `-np 1`).
The Llama 3B row is from m1 (`results/nd/m1_repeat/`; its CPU arm is 1 full session plus 2 partial ones).

| model | NPU pairs differing (all) | NPU within s1 / s2 | NPU requests varying | NPU rank-1 pairs | CPU pairs differing | CPU requests varying |
|---|---|---|---|---|---|---|
| Llama-3.2-3B (m1) | 800 / 4,500 (17.8%) | 187 / 166 of 1,000 | 47 / 100 | 81 | 0 / 3,509 | 0 / 100 |
| Qwen3-1.7B | 482 / 4,500 (10.7%) | 100 / 122 of 1,000 | 32 / 100 | 34 | 0 / 4,500 | 0 / 100 |
| gemma-3-1b-it-qat | 0 / 4,500 | 0 / 0 | 0 / 100 | 0 | 0 / 4,500 | 0 / 100 |
| Qwen2.5-0.5B-Instruct | 0 / 4,500 | 0 / 0 | 0 / 100 | 0 | 0 / 4,500 | 0 / 100 |

- **Restart, Qwen3:** across sessions 260 / 2,500 (10.4%) against 10.0% and 12.2% within each session. As with Llama, the
  restart adds nothing measurable.
- **CPU vs NPU agreement** (the CPU's reply against the NPU's most common reply; and whether the NPU gave it at all):

  | model | equals NPU most common | given by the NPU at all | distinct CPU replies over the 100 requests |
  |---|---|---|---|
  | Llama-3.2-3B | 76 | 89 | 48 |
  | Qwen3-1.7B | 75 | 83 | 28 |
  | gemma-3-1b-it-qat | 98 | 98 | 8 |
  | Qwen2.5-0.5B-Instruct | 77 | 77 | 27 |

  Qwen2.5 is stable on the NPU and still differs from the CPU on 23 / 100 requests. So "NPU repeats agree" and "NPU
  agrees with CPU" are separate properties.
- **gemma's replies barely depend on the prompt:** 8 distinct replies over 100 requests, and the three most
  common cover 85. Its zero is therefore weak evidence about the NPU kernels. Qwen2.5's zero (27 distinct replies) is stronger.

## Verification
| step | result |
|---|---|
| ran the module | `run_a1.sh` (12 sessions), `nd_repeat compare` per model and lane; outputs above |
| self-tests | no new tool code; `tests/test_nd_*.py` 34 passed (m1 run, same code) |
| independent re-derivation | requests with more than one distinct reply, counted from the raw JSONL with a set per id: Qwen3 NPU 32 (tool 32), all other model × lane 0 (tool 0); relative difference 0 |
| mutation check | no new code; the driver script has no logic under test. The `compare` mixed-model guard (commit 884944d) is what stops pooling across models |

## Direction checks
| claim, stated before the run | measured | |
|---|---|---|
| CPU repeats identical for every model | 0 on all 3 | OK |
| NPU repeats can differ on other models too (from m1) | Qwen3 yes; gemma and Qwen2.5 no | mixed: model-dependent |

## Constants introduced
None. The cooling rule, reps and sessions are those of m1.

## Numbers that changed
None.

## Disagreements recorded, not resolved
- **NPU variation is model-dependent:** 17.8%, 10.7%, 0, 0. The two that vary are the two largest models (3B and
  1.7B), but four models can't separate size from architecture, tokenizer, chat template or reply diversity. The cause is
  unknown. Module 4 (margins at the first differing token) and module 2 (one change at a time) are the tests.

## Blocked / needs a decision
- Module 3 (non-pinned builds) still needs the human's OK. A1 adds a useful check for it: a fix should leave
  gemma and Qwen2.5 at zero and bring Llama and Qwen3 down.

## What I could not verify
- **Whether the CPU throttles here as in m1:** the after readings were 75.6–77.1 °C, but logcat thermal events were not
  collected for A1.
- **Laptop timings:** per-call times are laptop-to-board round trips.
