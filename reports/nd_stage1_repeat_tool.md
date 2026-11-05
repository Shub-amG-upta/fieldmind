# Repeat-run nondeterminism / stage 1: request replay tool and pre-registration — report

## Status
PARTIAL — `bench/nd_repeat.py` built and tested on the laptop against saved runs and a fake server. **No new board run yet:** the QIDK is not attached to this laptop (`adb devices` is empty). All plant data behind the prompts is synthetic. Agent code is not involved in this test, and no energy figure exists.

Paper direction under test: how often an identical request gives a different reply on the Hexagon NPU, what causes it, and how far the difference reaches published decisions.

## Verification
| step | result |
|---|---|
| ran the module | `select` on the 5 saved baselines: 406 usable requests, 0 refused; `saved` and `compare` run; `run` exercised against a fake llama-server only |
| self-tests | `tests/test_nd_repeat.py`: 12 passed |
| independent re-derivation | differing pairs: tool, from reply-group sizes, 595 of 4,060; separate scratch script, comparing every pair directly, 595 of 4,060; relative difference 0. Requests with any difference: tool 118; separately from unique-reply counts (97 + 19 + 2) 118 |
| replay fidelity | the rebuilt grammar accepts all 2,030 saved replies (406 x 5). Weak evidence only: a stricter wrong grammar is refused, a looser one is not. The real check is whether a board reply lands in the saved set (below) |
| mutation check | 11 mutations, all caught after two tests were replaced. First pass: `any_agent` and `no_shuffle` survived, because one test exercised the agent and lane filters together and one could not see a missing shuffle. Caught by: cap, section swap, equal pairs, fidelity check, failed call as reply, sessions merged, reporting episode allowed, rank-1 blind, any agent, any lane, no shuffle |

## Findings from saved runs (5 repeats, 10 dev episodes, no bev)
Runs: `bevideas_A1`, `A2`, `A3`, `A_meas`, `A_soak`. Each pair of runs had different server sessions (lanes restart per episode), and `A_soak` ran hotter.

| level | count | share |
|---|---|---|
| Llama 3B, NPU: differing reply pairs | 595 / 4,060 | 0.147 |
| Llama 3B, NPU: requests with any difference | 118 / 406 | 0.291 |
| Gemma 1B, CPU: differing reply pairs | 0 / 410 | 0 |
| differing pairs where the rank-1 case line changed | 36 / 595 | 0.061 |
| ticks where the published top cause differed | 6 / 1,380 | 0.0043 |
| ticks where the published top 3 differed | 31 / 1,380 | 0.0225 |
| ticks where state, escalation, triage or facts differed | 0 / 1,380 | 0 |
| scored ticks where right vs wrong group changed | 0 / 1,062 | 0 |

The tick-level rows come from the scratch script, not from `bench/nd_repeat.py`, and still have to move into a tested tool before being quoted. The NPU and CPU rows are different models doing different jobs: this is not evidence that the NPU is the cause.

The chosen 100-request sample has 167 / 1,000 differing pairs and 33 / 100 requests with any difference, but **0 rank-1 changes**. It can test whether replies differ; it cannot estimate rank-1 changes. Those need the full 406.

## Direction checks
| claim | expected | measured | OK/FAIL |
|---|---|---|---|
| identical requests in saved NPU runs give identical replies at temperature 0 | no difference | 595 / 4,060 differ | FAIL, which is the finding |
| belief, state and facts take no model input | no difference across runs | 0 / 1,380 | OK |
| replay reproduces the system's replies on the board | board reply in saved set for most requests | not run | PROVISIONAL |

## Constants introduced
| symbol | value | provenance | range | affects |
|---|---|---|---|---|
| `DIAGNOSTICIAN_CAP` | 60 | CITED: `configs/base.yaml` `multi.answer_caps.diagnostician` | fixed | answer length |
| requests chosen | 100 | DESIGN: about 1 h for two NPU sessions at the saved ~3 s call | 100–406 | precision and run time |
| repeats per session | 5 | DESIGN: matches the 5 saved runs | 3–10 | pairs per request |
| selection seed | 0 | DESIGN, fixed before any new run | any | which requests |

## Numbers that changed
None. No existing code, config or threshold was touched.

## Pre-registered day 1 test (fixed before any new board run)
Same pinned build `99b95488c`, standard lane flags, one thing on the board at a time, chip temperature logged, sha256 checked. Llama 3.2 3B on both lanes, using `reports/data/nd_requests.json`.

| arm | lane | sessions | repeats |
|---|---|---|---|
| N | NPU | s1, s2 (restart between) | 5 each |
| C | CPU | s1, s2 (restart between) | 5 each |

First check: the share of NPU replies found in each request's saved set. If most are not, the replay differs from the system's calls: **stop and fix it before reading anything else.**

| result | reading | next step |
|---|---|---|
| N varies within a session; C 0 differing pairs | NPU path varies; go | arm B |
| N varies only across restarts; C 0 | start-up state, not per-call | investigate start-up, then arm B |
| N and C both vary | not specific to the NPU | investigate the shared code |
| N 0 differing pairs in every session | not reproduced under controlled conditions | look at what differed in the saved runs (episode order, temperature, other lanes running) |

## Arm B: is this the known Hexagon cache problem? (needs a human decision)
llama.cpp PR #29977 reported "Logits differ from run to run" on v81 and was closed as solved by #30067 (merged 2026-10-06, `c479922`), which is after the pinned tag b11371 (released 3 Oct). Whether it explains this board (v75, Llama 3B) is **untested**. Test: the same N arm on builds of the commit before `c479922` and of `c479922` itself, on the same Llama GGUF, and in a folder apart from the pinned package.

| result | reading |
|---|---|
| varies before, 0 after | that change removes it; cause located |
| varies on both | a different or additional cause |
| 0 on both | the change is not the separating factor; check the pinned build again |

## Disagreements recorded, not resolved
1. PR #31203 (open) reports non-deterministic Hexagon REPEAT results on v79, on a synthetic DeltaNet graph. Whether a Llama graph uses that path here was not checked.
2. arXiv 2603.23640 attributes low speed variance to deterministic NPU scheduling on a Hailo NPU. It measured speed, not reply text, so it does not contradict this result.

## Blocked / needs a decision
1. The board is not on this laptop. Options: run on the QIDK laptop, or attach it here. The `nd-paper` branch must reach that laptop (not pushed).
2. Arm B breaks the pinned-build rule (`llama-server --version` must print `99b95488c`). Options: allow it for this test only, in a separate folder, or leave the cause unlocated.

## What I could not verify
- Whether the rebuilt request is byte-identical to the original on the wire: the saved runs hold the prompt, not the request body. Rebuilt from the code path, and to be checked by the board replies.
- The GitHub and arXiv statements were read through page fetches, some as summaries. The closest ones should be read in full before citing.
- Novelty: no close paper was found on 5 Nov 2026, but this was not an exhaustive review.
- Llama 3B call time on the CPU lane under these prompts, so arm C's duration is unknown. Check it after one pass.
