# nd module 9, amendment M9-24 / the poll fix (F3): report

## Status
DONE. Amendment M9-24 (`reports/nd/m9_cause_prereg.md`, committed `7540d65` before any run).
- **When:** 2026-11-14 23:14 – 2026-11-15 00:12 laptop time.
- **Board:** SM8750 `1d9c8f40`.

Synthetic plant data; only model calls run on the board; no energy figures. Latency was measured under laptop load. Data:
`results/nd/m9_poll_sm8750/`.

## Build
**F3** (1897ac77c): 99b95488c plus about 15 lines in `hmx_matmul_worker_fn`.
- **Before the job:** a marker (0xFFFFFFFF) in the last 32-bit word of every 128-byte output vector, then `syncht`.
- **After issuing the job:** spin until every marker is overwritten (2 ms timeout), then return.
- **Checks:** pushed with 26 files equal by sha256; `--version` printed 1897ac77c; the symbol `nd_poll_timeouts` is
  present in the compiled library and absent from the pinned one. Every lane log shows the build and `hvx 6`.

## Results
| arm | bit-identical, primary | prompts varying | reply pairs differing | failed ("@") | median call |
|---|---|---|---|---|---|
| P_a | 15.3% | 17 / 20 | 8 / 188 | 1 | 2.48 s |
| B0_a | 4.2% | 20 / 20 | 28 / 192 | 0 | 2.36 s |
| P_b | 5.8% | 19 / 20 | 12 / 188 | 1 | 2.45 s |
| B0_b | 0.20% | 20 / 20 | 34/192 | 0 | 2.34 s |

The full per-arm figures, including prompts varying, are in `results/nd/m9_poll_sm8750/result.json`.

## Pre-registered reading
**2, "no effect":** both P arms < 0.95.
- **Expected (a guess):** 1, "the poll fixes it". **Wrong.**
- **Written early:** the reading was written to `result.json` before B0_b finished (f734bad), so M9-25 could choose its
  arms. B0_a < 0.95 already ruled out "uninformative", so B0_b could not change the reading.

## What it means, in plain words
1. **Waiting until HMX has overwritten a marker word in every output vector does not remove the variation.**
2. **The poll does wait:** calls are about 0.1 s slower than the pinned build. So it waits, but either:
   - the marker words are written before the rest of their vectors (the poll ends too early); or
   - **"marked done too early" is the wrong mechanism,** and what the copy must wait for lies elsewhere in the 30–100 µs
     window.
3. **Both cheap fixes have now failed** (F1 read-back, M9-23; F3 poll, here). The 100 µs wait remains the only intervention
   that removes it (M9-20, M9-21, M9-22, on both chips).

## Verification
| step | result |
|---|---|
| ran it | 4 arms, 400 calls; build and `hvx 6` checked per lane log; patch symbol checked in the binary |
| self-tests | `bench.nd_probs` unchanged; no new analysis code |
| independent re-derivation | prompts varying by pooled hashes of token, log-probability and top alternatives (in `result.json`); consistent with the shares |
| mutation check | not applicable |

## Direction checks
| claim | expected if F3 worked | measured | |
|---|---|---|---|
| a completion poll makes the default repeatable | P ≥ 0.99 | 0.153, 0.058 | hypothesis rejected |
| the poll waits | P slower than B0 | 2.45–2.48 vs 2.36 s | OK |

## Disagreements recorded, not resolved
- **The "done at issue" hypothesis against this result.** Unresolved: either the markers are not the last bytes written,
  or the mechanism is different.

## Blocked / needs a decision
- **The next fix idea needs thought, not another quick patch.** Options:
  - an HMX drain (unlock and relock);
  - polling every word of every vector;
  - instrumenting timing to see what happens between 30 and 100 µs.

## What I could not verify
- **The order in which HMX writes the bytes of an output tile.**
