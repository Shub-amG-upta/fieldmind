# nd module 9, amendment M9-50 (#43) / are the differences wrong? The 6-thread drift against the backend gap, v79: report

## Status
DONE. Amendment M9-50 (`reports/nd/m9_cause_prereg.md`, fixed about 13:39 on 17 Nov, before any run).
- **When:** 2026-11-17, 17:22–18:04 laptop time. **Board:** SM8750 `1d9c8f40`, pinned 99b95488c.
- **Reading: 1, "the drift is within the backend gap".** Median |logprob difference| of the 6-thread calls from the
  3-thread reference: **0.0027 nats**; median gap between two correct backends (NPU 3 threads against the CPU lane):
  **0.0043 nats**. Expected 1: **met.** Shubham's SM8650 twin (M9-S60, post hoc on older rows) reads the same.

Synthetic prompts (M9-21's 20 agent prompts). Data: `results/nd/m9_reference_sm8750/`.

## Results
Llama 3.2 3B Q4_0, 20 prompts × 5 = 100 calls per arm, first 2 set aside. Validity: C on the CPU lane; N3 `hwinfo`
threads 3; N6 threads 6.

| arm | calls ok / failed | own repeatability | median call | CPU °C before → after |
|---|---|---|---|---|
| C (CPU lane) | 100 / 0 | **0 of 98** records differ from its reference | 7.75 s | 37.3 → 93.8 |
| N3 (NPU, 3 threads) | 100 / 0 | **0 of 98** | 2.59 s | 34.6 → 81.9 |
| N6 (NPU, 6 threads) | 94 / **6** (HTTP 500) | – | 2.33 s | 34.9 → 84.6 |

**The comparison (`bench.nd_reference`, positions where the token ids agree):**

| comparison | units | records differing | replies differing | \|logprob Δ\| median | p90 | median first differing token |
|---|---|---|---|---|---|---|
| **N6 calls vs the N3 reference (drift)** | 92 calls | **92** | **27** | **0.0027** | 0.030 | 12 |
| **N3 reference vs C reference (backend gap)** | 20 prompts | 20 | 5 | **0.0043** | 0.038 | 16 |

## Reading (as registered)
- C and N3 are repeatable (0 differing records each), so nothing is reported first.
- Drift median 0.0027 ≤ gap median 0.0043: **reading 1, "the drift is within the backend gap".**
- **Expected:** 1. Met.

## What it means, in plain words
1. **At the 6-thread default, the numbers move by less than the normal difference between two correct backends**
   (the NPU at 3 threads and the CPU). Measured by size alone, the drift is not "wrong" arithmetic.
2. **But every 6-thread call differed from the repeatable answer, and 27 of 92 (29 %) changed the reply text**, the first
   differing token at a median of 12. Small differences flip close token choices, and from there the reply is a
   different continuation. So the harm is not the size of the error but that it is different on every call.
3. **The CPU and the 3-thread NPU also disagree** (all 20 prompts' records, 5 of 20 replies), but each is the same every
   time. A repeatable answer can be checked, cached and reproduced; a varying one cannot.
4. **6 threads also failed 6 calls** (server error 500), as the default has in earlier runs; 3 threads and the CPU did not.

## Verification
| step | result |
|---|---|
| ran it | 3 arms, 300 calls; 6 failed (N6 only) |
| self-tests | `tests/test_nd_reference.py` 3 pass |
| independent re-derivation | drift and gap medians recomputed with my own scratchpad code (token-record strings for the references, my own position walk; not `bench.nd_reference`): drift 0.00268 over 2,649 positions, gap 0.00431 over 608, the same as the tool (0.0027 / 0.0043, same counts) |
| mutation check | reversing the reading's inequality fails `test_reading_compares_the_6_thread_drift_with_the_backend_gap` (registered before the run) |

## Disagreements recorded, not resolved
- None with the registered expectation. The 6 failed N6 calls (HTTP 500) are not explained.

## Blocked / needs a decision
- None. For the paper (G + S): "the varying output is no further from the right answer than another correct backend;
  the problem is that it changes from call to call, flipping close tokens and the reply in 29 % of calls".

## What I could not verify
- Whether the median hides a tail that matters: the p90s are similar (0.030 vs 0.038), but the "@" garbage cases (none
  here) would be far outside both.
- That the CPU lane is closer to "true" than the NPU: it is a second correct backend, not ground truth.
