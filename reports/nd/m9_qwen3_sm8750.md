# nd module 9, amendment M9-2 / the same test with Qwen3-1.7B on the SM8750: report

## Status
DONE. All 6 arms of amendment M9-2 (`reports/nd/m9_cause_prereg.md`, committed `0b09dd1` before any of these runs; resumed
under M9-4) ran on 2026-11-13, 04:48–06:18 laptop time.
- **Board:** `1d9c8f40`, SM8750 (v79), the same boot as M9-1.
- **Model:** Qwen3-1.7B Q4_0 (`4a4ebf10…`).
- **Requests:** the same 20 agent prompts × 5.

Synthetic plant data; only model calls on the board; no energy figures. Data: `results/nd/m9_qwen3_sm8750/`.

## Results
| arm | change | ok | prompts with varying replies / probabilities | pairs differing | bit-identical | jitter median | latency | chip °C before → after |
|---|---|---|---|---|---|---|---|---|
| Q-B0 | none | 100 | 5 / **20** | 32 | 5.1% of 566 | 0.00249 | 1.4 s | 32.6 → 82.2 |
| Q-B1 | `NHVX=1` | 100 | 0 / **0** | 0 | **100% of 676** | – | 3.1 s (2.2×) | 34.2 → 61.7 |
| Q-B6 | `NHVX=2` | 100 | 0 / **0** | 0 | **100% of 680** | – | 1.9 s (1.36×) | 34.2 → 72.2 |
| Q-B0b | none (again) | 99 | 2 / **18** | 15 | 19.6% of 622 | 0.00150 | 1.4 s | 33.0 → 81.1 |
| Q-B5 | `MM_SELECT=1` | 100 | 0 / **0** | 0 | **100% of 692** | – | 6.5 s (4.6×) | 32.3 → 74.5 |
| Q-B3 | `-fa off` | 100 | 0 / **0** | 0 | **100% of 684** | – | 2.7 s (1.9×) | 32.6 → 74.1 |

Every lane log shows 29/29 layers on HTP0, and the thread counts confirm each setting took effect.

**One failed call:** Q-B0b, prompt 15, pass 5, HTTP 500. The model chose token "0" (id 15), which the reply grammar could
not continue: `Unexpected empty grammar stack after accepting piece: 0 (15)`.

## Against the pre-registered expectations
| expected | measured | |
|---|---|---|
| Q-B0 varies | 5.1% bit-identical, 20/20 prompts | OK |
| Q-B1, Q-B6, Q-B5 at least 95% | 100%, 100%, 100% | OK |
| Q-B3 does not move it (as Llama on v79) | **100%: removes it** | **model difference** |

**Drift:** |Q-B0 − Q-B0b| = 0.00099, so the threshold is 0.0020 and 20%.

## What it means
1. **The thread switch holds for a second model:** one thread or two threads make Qwen3's calls bit-identical, at 2.2× and
   1.36×.
2. **Moving the matrix multiply off HMX removes it for Qwen3 too,** as for Llama on this chip.
3. **Unlike Llama, turning fused attention off also removes it for Qwen3** (Llama on v79: 5.7%, no effect). So the
   operation that carries the variation depends on the model as well as on the chip.

## Verification
| step | result |
|---|---|
| ran the module | 6 arms, 599 of 600 calls `ok` |
| self-tests | board knobs 17 passed (re-run 06:25); probe tool unchanged |
| independent re-derivation | raw-row count of prompts with varying probability sequences equals the tool's bit-identical share for every arm (0 varying ⇔ 100%; Q-B0 20 varying ⇔ 5.1%) |
| mutation check | no new code |

## Disagreements recorded, not resolved
- **Temperature is confounded on the SM8750,** across this model and Llama (M9-1).
  - Every arm that removed the jitter ended at 62–77 °C; every arm that did not ended at 81–95 °C.
  - On the SM8650 it does not hold: baseline at 67 °C varied 20/20, while `-fa off` at 66 °C varied 2/20.
  - The pre-registered test is amendment M9-5, queued.
- **Q-B3 differs from Llama's B3 on the same chip.** Not explained.

## What I could not verify
- The mechanism.
- Whether temperature is involved (M9-5 will test it).
- Generality beyond 20 prompts and one boot.
