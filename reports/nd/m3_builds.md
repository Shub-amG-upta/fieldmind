# nd module 3 / does llama.cpp PR #30067 remove the NPU variation? — report

## Status
DONE for the repeat test on Llama 3.2 3B and Qwen3-1.7B (2 sessions per build each), and the token-probability probes on Llama. Three llama.cpp builds were made in Docker on the Mac and run on the board in separate folders. The
pinned package was not touched. All prompts come from synthetic plant data; only model calls run on the board. No energy
figures. Data: `results/nd/m3_builds/`.

## Result
Llama 3.2 3B, NPU lane, the 100 dev requests of m1, 5 repeats × 2 sessions per build, builds interleaved.

| build | commit | pairs differing | requests varying | rank-1 pairs | within s1 / s2 |
|---|---|---|---|---|---|
| pinned package (m1) | 99b95488c | 800 / 4,500 (17.8%) | 47 | 81 | 187 / 166 |
| control rebuild | 99b95488c | 826 / 4,500 (18.4%) | 46 | 27 | 177 / 188 |
| parent | 5ad1c5d | 879 / 4,500 (19.5%) | 43 | 18 | 176 / 202 |
| fix (#30067) | c479922 | 843 / 4,500 (18.7%) | 45 | 27 | 183 / 185 |

- **The fix does not remove the variation.** Its rate (18.7%) is within the spread of the other three
  (17.8–19.5%). This is the outcome stated before the runs as "the PR is not the cause".
- **Largely the same requests vary under every build.** 35 requests vary under both the parent and the fix; 8 vary
  only under the parent and 10 only under the fix.
- **The fix changes which reply is most common, not how often replies vary.** After s1, the fix's most common reply
  equalled the parent's on 86 / 100 requests; the parent's equalled the control's on 89 / 100. A new build is a new
  set of temperature-0 replies.
- **No empty replies** (`{"r":[],...}`) in any of the 3,000 module 3 calls. m1 had 1 / 1,000 and the m4 probe
  2 / 500; too few to compare.
- **Side finding, speed:** the parent was slower in both sessions (median 3.72 and 3.63 s per call against 2.96–3.04)
  and ran hotter (chip after 74–77 °C against 70–72). The fix removes the slowdown. These are laptop-to-board round
  trips from single sessions, so they are an indication, not a speed measurement.
- **Rank-1 pairs:** the pinned package's 81 against 18–27 here is not explained. Per-request rank-1 counts depend on which
  requests vary in a given run.

## Second model: Qwen3-1.7B (2026-11-11, 2 sessions per build, builds interleaved with other queue jobs)
| build | pairs differing | requests varying | within s1 / s2 |
|---|---|---|---|
| pinned (A1, m1b) | 482 / 4,500 (10.7%) | 32 | 100 / 122 |
| parent 5ad1c5d | 509 / 4,500 (11.3%) | 28 | 108 / 121 |
| fix c479922 | 240 / 4,500 (5.3%) | 19 | 76 / 30 |

- **For Qwen3 the fix roughly halves the variation, but does not remove it.** It is lower than the parent in both sessions
  (76 and 30 against 108 and 121). For Llama it made no difference. So #30067 affects the two models differently; why is not
  tested. The Qwen3 sessions are not interleaved with each other in time as tightly as the Llama ones (s1 on 04:04–04:57,
  s2 on 14:05–14:58), so session-level conditions differ.

## Verification
| step | result |
|---|---|
| ran the module | 6 sessions, 3,000 / 3,000 calls ok; `nd_repeat compare` per build; outputs above |
| self-tests | `tests/test_nd_*.py` and board tests: 26 board tests passed after the `bench.board` package change; nd suites unchanged |
| independent re-derivation | requests with more than one distinct reply, counted from the raw JSONL with a set per id: 46, 43 and 45, equal to the tool |
| mutation check | `tests/test_nd_board_pkg.py` (6 tests): 3 mutations caught: prefix check without the slash, guard not called, and DSP libraries taken from the pinned package (`ADSP_LIBRARY_PATH`), which would have run the old NPU code under a new build's name. The runs' own commands set `ADSP_LIBRARY_PATH` to each build's `lib/`, and the builds differ consistently in speed |
| build route | control rebuild byte-identical to the pinned board package in 133 / 134 files incl. every inference library (`results/nd/m3_builds/README.md`) |

## Direction checks
| claim, stated before the runs | measured | |
|---|---|---|
| control ≈ m1 pinned rate | 18.4% vs 17.8% | OK |
| if the fix is the cure: fix ≈ 0 and parent ≈ pin | fix 18.7%, parent 19.5% | the fix is not the cure |

## Constants introduced
None.

## Numbers that changed
None.

## Disagreements recorded, not resolved
- **PR #29977's symptom** ("logits differ from run to run", v81, Qwen3.5-4B), closed by #30067, looks like ours but is not
  removed by #30067 on v75 with these models. Either it is a different mechanism, or #30067 fixed only part of it. Not
  separated.

## Blocked / needs a decision
- None for this result. Open: which NPU operation produces the jitter. Module 2 (one setting at a time) and the m4 probes on
  these builds narrow it.

## What I could not verify
- **The `libllama-server-impl.so` difference:** the one differing control file; cause not tested.
- **Other fixes after c479922:** whether later llama.cpp commits remove the variation. Not tested; only #30067 was in scope.
- **Generality:** one model so far. The Qwen3-1.7B runs are queued.
