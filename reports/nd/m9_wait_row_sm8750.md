# nd module 9, amendment M9-20 / store timing or the column split?: report

## Status
DONE. Amendment M9-20 (`reports/nd/m9_cause_prereg.md`, committed `4c2c26a` before any build or run; timestamps corrected
in `fad0f76`).
- **When:** 2026-11-14, 17:10–18:23 laptop time.
- **Board:** SM8750 `1d9c8f40`.

Synthetic plant data; only model calls run on the board; no energy figures. Latency was measured under laptop load (the
reading-test A6 arms ran on the Mac from 18:16). Data: `results/nd/m9_wait_row_sm8750/`.

## Builds
Each is 99b95488c plus one change in `htp/matmul-ops.c`, built by `bench/nd_build_m3.sh` with the pinned image:

| build | change | commit |
|---|---|---|
| W | 100 µs busy-wait (`HAP_perf_get_time_us`) at the entry of `transfer_output_chunk_threaded`, before HMX's output tiles are read. The copy is otherwise unchanged: 6 threads, column split | f7a381369 |
| R | the column-split branch disabled; the copy uses its existing row-split path with 6 threads | 40e5b1afd |

- **Pushed:** 26 files equal by sha256 for each; `--version` prints the build's commit.
- **Every lane log** shows the arm's build and `hvx 6, hmx 1`.
- **Board space:** three of our finished build folders (pin-ndhash, pin-sact, pin-sdeq) were deleted first, with the
  human's OK. Laptop copies are kept.

## Results
Llama 3.2 3B Q4_0, NPU lane, 6 HVX threads, 20 agent prompts × 5 calls. Order: W_a, R_a, B0, R_b, W_b.

| arm | bit-identical, primary | all calls | reply pairs differing | failed ("@") | median call |
|---|---|---|---|---|---|
| **W_a** (wait) | **100%** | 100% | **0 / 192** | **0** | 2.72 s |
| R_a (row split) | 0.19% | 0.19% | 39 / 184 | 2 | 2.29 s |
| **B0** (pinned) | 2.2% | 2.2% | 11 / 168 | 6 | 2.32 s |
| R_b (row split) | 0.20% | 0.0% | 40 / 192 | 0 | 2.31 s |
| **W_b** (wait) | **100%** | 100% | **0 / 192** | **0** | 2.75 s |

## Pre-registered reading
**1, "store timing":** both W arms ≥ 0.99 (1.0, 1.0), both R arms < 0.95 (0.0019, 0.0020), and B0 < 0.95 (0.022).
- **Expected (a guess):** "store timing". **Held.**

## What it means, in plain words
1. **The run-to-run variation comes from the output copy reading HMX's results before they are fully there.**
   - A 100 µs pause before the copy, with nothing else changed (still 6 threads, the same column split), makes every call
     bit-identical: 200 calls, 2 arms.
   - Changing *how* the copy splits its work does nothing.
2. **This also explains the earlier results:**
   - **The thread-count relation:** more copy threads means some thread reaches the last-written tiles sooner.
   - **S-out (M9-17) nearly fixing it:** one copy thread reaches those tiles late.
   - **P1 not fixing it:** a CPU-side memory sync does not wait for HMX's own store.
3. **The "@" bursts disappeared with the wait:** 0 in 200 calls, against 8 in the other 300 calls of this run, and 40 in
   M9-17's 700. That points to the same cause, but it was not pre-registered, so it is post hoc.
4. **The 100 µs wait is a test, not the fix.** It adds about 0.44 s per call (19%), because it pauses before every copy.
   A real fix waits only until the store has landed. The right instruction for that is not documented (`HMX_STORE_AFTER`).

## Verification
| step | result |
|---|---|
| ran it | 5 arms, 500 calls, 8 failed ("@", none in W); build hash and `hvx 6` in every lane log |
| self-tests | `bench.nd_probs` unchanged; no new analysis code |
| independent re-derivation | the distinct sequences per prompt were counted from pooled hashes (token ids and log-probabilities), a separate route from the share: W_a and W_b have 1 sequence for each of their 20 prompts; R_a has more than 1 for 20 of 20. This agrees with the shares |
| mutation check | not applicable (one-line patches; presence checked by build hash) |

## Direction checks
| claim | expected | measured | |
|---|---|---|---|
| waiting before the copy makes it repeatable | W ≥ 0.99 | 1.0, 1.0 | OK |
| the split pattern does not matter | R < 0.95 | 0.0019, 0.0020 | OK |
| the wait costs time | W slower than B0 | 2.72–2.75 vs 2.32 s | OK |

## Disagreements recorded, not resolved
- **No direct observation of an incomplete store:** the hash probe (M9-19) failed. The conclusion rests on the
  intervention: waiting fixes it, rearranging does not.

## Blocked / needs a decision
- **Next:** a wait sweep (for example 1, 10, 100 µs) to find the threshold; the same test on the SM8650 and with Qwen3;
  then a proper completion wait. The human chooses.

## What I could not verify
- **Which HMX instruction guarantees store completion,** and whether the queue thread's "done" flag can be moved after it.
- **Whether the same mechanism holds on v75** (the SM8650's carrier was fused attention).
