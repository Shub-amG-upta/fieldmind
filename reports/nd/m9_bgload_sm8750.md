# nd module 9, amendment M9-49 (#42) / does the 3-thread fix hold under background CPU load? v79: report

## Status
DONE. Amendment M9-49 (`reports/nd/m9_cause_prereg.md`, fixed about 13:39 on 17 Nov, before any run).
- **When:** 2026-11-17, 15:29–17:15 laptop time. **Board:** SM8750 `1d9c8f40`, pinned 99b95488c.
- **Reported first (registered rule):** the quiet arm **Q_b had 1 odd call of 298** (call 230, prompt 10; reply text
  unchanged). Q_a had 0.
- **Reading: 1, "the fix holds under load".** 0 odd calls in 596 at 3 threads while a second llama-server on the CPU
  answered a continuous request stream (rate < 0.5 %, rule of three). Expected 1: **met**, with the caveat above.

Synthetic prompts (M9-21's 20 agent prompts). Data: `results/nd/m9_bgload_sm8750/`.

## Results
Llama 3.2 3B Q4_0, NPU lane at `GGML_HEXAGON_NHVX=3`, 20 prompts × 15 = 300 calls per arm, first 2 set aside. Load: a
second `llama-server` on the CPU lane (same model, pinned package) fed by a continuous `bench.nd_probs` loop on the
same prompts. Validity: `hwinfo` threads 3 in all four arms; load confirmed (CPU lane healthy and client alive before
each load arm; ≥ 10 load calls during it): **pass.**

| arm | load | odd calls | prompts whose reply varies | load calls during the arm | median NPU call | CPU °C before → after | NPU °C after |
|---|---|---|---|---|---|---|---|
| Q_a | none | 0 / 298 | 0 | 0 | 2.85 s | 36.5 → 85.3 | 85.3 |
| L_a | CPU lane server | **0 / 298** | 0 | 83 (all ok) | **4.18 s** | 36.1 → **108.9** | 96.1 |
| L_b | CPU lane server | **0 / 298** | 0 | 82 (all ok) | **4.14 s** | 34.6 → **108.1** | 96.9 |
| Q_b | none | **1 / 298** (call 230, prompt 10) | 0 | 0 | 2.74 s | 34.9 → 82.2 | 82.6 |

No failed calls, no "@" in any arm.

## Reading (as registered)
- **Reported first:** Q_b has an odd call (1 / 298); the reply text did not change.
- Pooled load arms: 0 / 596: **reading 1, "the fix holds under load".**
- **Expected:** 1. Met.

## What it means, in plain words
1. **Heavy CPU load did not break the 3-thread fix.** With another model running on the CPU, the chip at 108 °C and NPU
   calls 1.5× slower, all 596 calls matched.
2. **One call in a quiet arm did differ**, at call 230, without changing the reply. It is the first 3-thread difference
   in our recent SM8750 runs: across M9-S54 (1,998), M9-47 T3 (598), M9-44 T3 (298) and this run (1,192), 3 threads gave
   **1 odd call in 4,086** (0.024 %, Wilson 95 % 0.004–0.14 %). So the 3-thread setting is "very rarely" rather than
   "never" on this chip, on this evidence. Post hoc; the pooled count was not registered.
3. **Load costs time, not repeatability:** median NPU call 2.74–2.85 s quiet, 4.14–4.18 s under load.

## Post hoc, labelled
- The pooled 1 / 4,086 figure above combines four registered runs after the fact.
- Heat does not explain the Q_b call on its own: the load arms ran 20 °C hotter with no difference.

## Verification
| step | result |
|---|---|
| ran it | 4 arms, 1,200 NPU calls, 0 failed; 165 CPU-lane load calls, all ok |
| self-tests | `tests/test_nd_tune.py` 11 pass (unchanged) |
| independent re-derivation | odd calls recounted by comparing full JSON token records as strings with each prompt's most common record (not `record_hash` / `odd_calls`): Q_a 0, L_a 0, L_b 0, Q_b 1 (call 230, prompt 10, reply unchanged), identical to the driver (difference 0) |
| mutation check | not applicable (no new analysis code) |

## Disagreements recorded, not resolved
- **Q_b's odd call against 0 in 2,894 earlier 3-thread calls (M9-S54, M9-47 T3, M9-44 T3).** Not explained; one event.

## Blocked / needs a decision
- **Paper wording (G + S):** "3 threads: 1 differing call in about 4,000 on the SM8750, reply unchanged" rather than "no
  difference observed".

## What I could not verify
- Whether other load types (GPU, memory pressure without CPU load, I/O) behave the same.
- The cause of the single Q_b difference (one event; per-call temperature not logged).
