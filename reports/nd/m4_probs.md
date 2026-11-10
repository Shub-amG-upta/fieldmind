# nd module 4 / near-ties, jitter and far-off calls at the token level — report

## Status
PARTIAL — `bench/nd_probs.py` probes Llama 3.2 3B on the NPU lane under three builds (pinned, parent, fix), 500 calls
each. The CPU control (`results/nd/m4_probs/Llama-3.2-3B-Instruct_cpu_s1.jsonl`) is queued and not yet run. All
prompts come from synthetic plant data; only model calls run on the board. No energy figures. Data:
`results/nd/m4_probs/`; the run conditions for each file are in its `.start.txt`, `.before.json`, `.after.json` and `.lane.log`.

## What is measured
The same 100 dev requests as m1, 5 repeats in one session, with `"logprobs": true, "top_logprobs": 20`. At the
pinned build the server returns raw model probabilities from the logits, before grammar and sampler (read from
the server source; `bench/nd_probs.py` docstring).
- **split margin:** at the first token where two replies to a request differ, the log-probability gap between the
  two chosen tokens within one call.
- **baseline margin:** the chosen token's log-probability minus the best other raw token's, at every position. This is a
  lower bound, since the best other token may be one the grammar forbids.
- **jitter:** at positions where all 5 calls have produced the same tokens so far, the spread (max − min) of the
  chosen token's log-probability. Bit-identical arithmetic gives 0.
- **far-off call:** a call whose first token's log-probability is at least 1 nat (`FAR_OFF_NATS`, DESIGN) from the
  median over that request's calls.

## Results
| build | pairs differing (m1 rate without probs) | split margin median (nats) | split margins < 0.1 nats | jitter median / p90 (nats) | bit-identical positions | far-off calls | empty replies |
|---|---|---|---|---|---|---|---|
| pinned 99b95488c | 200 / 1,000 (187 / 1,000) | 0.024 | 90.6% | 0.0103 / 0.052 | 0.14% of 2,767 | 5 / 500 | 2 |
| parent 5ad1c5d | 203 / 1,000 (176 / 1,000) | 0.029 | 90.3% | 0.0098 / 0.059 | 0.25% of 2,749 | 6 / 500 | 2 |
| fix c479922 | 193 / 1,000 (183 / 1,000) | 0.028 | 84.5% | 0.0105 / 0.054 | 0.15% of 2,740 | 7 / 500 | 0 |

Baseline margin, pinned build: median 2.08 nats, 15.8% under 0.1.

1. **Asking for probabilities does not change the rate:** 193–203 against 176–187 differing pairs without (m1, m3,
   session s1 each).
2. **Replies part at near-ties:** the split margin median is 0.024–0.029 nats; the baseline is 2.08 nats.
3. **The arithmetic varies on almost every token:** only 0.14–0.25% of identical-prefix positions are bit-identical
   across 5 calls. The typical spread, about 0.01 nats, is the size of the split margins. That is the mechanism for most
   differing replies: a jitter of about 0.01 nats on every token, which changes the choice only where two tokens are
   closer than that.
4. **A second, rare effect:** 5–7 calls in 500 (1.0–1.4%) have the whole distribution far off. Every grammar-forced
   token sits at −5 to −18 nats instead of about 0, and 2 such calls gave the empty ranking `{"r":[],...}` ("no case
   fits"). These calls are not near-tie flips.
5. **PR #30067 changes neither effect:** jitter, split margins and the far-off rate are the same under all three builds.
6. **No fixed position in the run:** a far-off call at request 19, pass 3 occurred under both the pinned and parent builds,
   but the fix build's far-off calls are elsewhere (requests 9, 17, 18, 20, 74, 83, 89). Across three runs there is no
   sign that far-off calls are tied to a fixed position in the run order.

## Verification
| step | result |
|---|---|
| ran the module | 3 board probes, 1,500 / 1,500 calls ok; `nd_probs analyse` per file; outputs above |
| self-tests | `tests/test_nd_probs.py`: 7 passed |
| independent re-derivation | (a) requests with more than one reply, from a set per id: 37 on the pinned probe (m1 s1 without probabilities: 38); (b) jitter and far-off calls were first computed by separate inline scripts, and the tool reproduces them exactly: 2,767 positions, 0.0014, 0.01030, and the same 5 calls |
| mutation check | 4 + 1 + 3 mutations caught. The JSON round-trip bug was found on the first board rows, before any analysis was reported, and fixed with a test. Two of the jitter mutations survived at first, and the test was strengthened |

## Direction checks
| claim, stated before the run | measured | |
|---|---|---|
| asking for probabilities does not change the rate (checked first) | 200 vs 187 per 1,000 | OK |
| split margins small against the baseline | 0.024 vs 2.08 nats | OK (a split implies a near-tie, so this is partly by construction; the jitter result is the independent part) |
| CPU jitter = 0 | not yet run | PROVISIONAL |

## Constants introduced
| symbol | value | provenance | range | affects |
|---|---|---|---|---|
| TOP_K | 20 | DESIGN (server default) | 5–20 | how many split margins can be read |
| FAR_OFF_NATS | 1.0 | DESIGN, set from the pinned probe's jitter (p90 0.052) and the far-off calls (5–14 nats) | 1–3 (count unchanged in all three probes) | the far-off count only |

## Numbers that changed
None.

## Disagreements recorded, not resolved
- **The far-off threshold was chosen after seeing the pinned probe.** It was then applied unchanged to the parent and fix
  probes. Counts by threshold (nats from the request's median), all three probes:

  | threshold | 0.1 | 0.5 | 1 (used) | 2 | 3 | 4 | 5 | 8 |
  |---|---|---|---|---|---|---|---|---|
  | pinned | 5 | 5 | 5 | 5 | 5 | 5 | 4 | 3 |
  | parent | 7 | 7 | 6 | 6 | 6 | 5 | 5 | 5 |
  | fix | 7 | 7 | 7 | 7 | 7 | 7 | 6 | 4 |

  The count is stable from 1 to 3 nats in all three. The parent has one call between 0.5 and 1 nat out, a borderline case.
  An earlier draft of this report said "0.5 to 5 gives the same 5 calls". That was not checked, and it was wrong at 5.

## Blocked / needs a decision
None.

## What I could not verify
- **Which operation produces the jitter.** Module 2 (one setting at a time) would narrow it.
- **Whether far-off calls are tied to a board event** (thermal, memory, DSP restart). The lane logs are saved but not yet
  searched for them.
- **The CPU control:** queued, not yet run.
