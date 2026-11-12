# nd module 9 / which NPU backend setting carries the jitter: report

## Status
PARTIAL. 6 of 7 pre-registered arms ran on the night of 2026-11-12 (18:17–20:29, laptop time), on the QIDK SM8650 (v75),
current boot, under `reports/nd/m9_cause_prereg.md` (commit `faeaead`, before any run). B5 (`MM_SELECT=1`) was not reached
before the 20:30 deadline.

All prompts come from synthetic plant data. Only model calls run on the board. No energy figures.
Data: `results/nd/m9_cause/` (per arm: JSONL, analysis, start, temperature, lane log; `m9.log`).

## Results
Llama 3.2 3B Q4_0, NPU lane, pinned build 99b95488c, 20 agent prompts × 5 calls per arm (100 calls, all `ok`).

"Prompts with varying probabilities" = prompts whose 5 calls do not give exactly the same chosen-token log-probability
sequence. It is counted directly from the raw rows, as the independent check.

| arm | change | prompts with varying replies | prompts with varying probabilities | reply pairs differing | bit-identical positions | jitter median (non-zero) | latency median |
|---|---|---|---|---|---|---|---|
| B0 | none | 9 / 20 | 20 / 20 | 52 / 200 | 0.21% | 0.00713 | 2.9 s |
| B1 | `GGML_HEXAGON_NHVX=1` (1 HVX thread; log: `threads 1, hvx 1`) | **0 / 20** | **0 / 20** | **0 / 200** | **100%** | – | 6.1 s (2.1×) |
| B2 | `GGML_HEXAGON_NHMX=0` (no HMX; log: `hmx 0`) | 0 / 20 | 1 / 20 | 0 / 200 | **97.0%** | 0.00321 | 21.7 s (7.5×) |
| B3 | `-fa off` (log: `flash_attn = disabled`) | 1 / 20 | 2 / 20 | 4 / 200 | 94.0% | 0.00269 | 4.6 s (1.6×) |
| B0b | none (again) | 6 / 20 | 20 / 20 | 40 / 200 | 0.0% | 0.00837 | 2.9 s |
| B4 | `GGML_HEXAGON_FA_SELECT=1` (fused attention on HVX, not HMX) | 1 / 20 | 2 / 20 | 4 / 200 | 89.5% | 0.00263 | 7.7 s (2.7×) |
| B5 | `GGML_HEXAGON_MM_SELECT=1` | not run (deadline) | | | | | |

Every arm's lane log shows 29/29 layers offloaded to HTP0. The residual varying prompts are different in each arm
(B2: prompt 0; B3: 7 and 14; B4: 1 and 18).

## Decision rule, as pre-registered
- **Night drift** = |B0 − B0b| = 0.00124, so the "moves" threshold is 2 × drift = 0.00248 and 20%.

| arm | rule result |
|---|---|
| B1 one thread | **removes the jitter** (100% ≥ 95%) |
| B2 no HMX | **removes the jitter** (97.0% ≥ 95%) |
| B3 `-fa off` | **moves it** (94.0%, just under the "removes" bar; median −62%, change 0.0044 > 0.00248) |
| B4 attention on HVX | **moves it** (89.5%; median −63%) |

## What it means, in plain words
1. **It is not precision.** The weights, numeric formats and prompts are identical across arms. With one NPU thread, every
   call is bit-identical. The run-to-run variation comes from how the NPU backend shares work between its 4 threads.
2. **Most of it lives in the fused attention kernel on the HMX matrix unit.** Taking attention off HMX (B4), or replacing
   the fused kernel with separate operations (B3), leaves 18 of 20 prompts exactly repeatable.
3. **A small remainder lives elsewhere.** It disappears only with one thread, or with HMX off entirely. The likely place is
   the multithreaded HMX matrix multiply, but B5, which would test that, did not run.
4. **There is a cost menu:**
   - `-fa off`: 1.6× per call, almost repeatable;
   - one thread: 2.1×, fully repeatable;
   - HMX off: 7.5×.
5. **It fits the earlier clues:**
   - test-backend-ops on v75 found small errors only in FLASH_ATTN_EXT (m2 addendum);
   - longer prompts vary more (m2), and attention grows with the prompt;
   - the HMX attention code synchronises threads on shared VTCM buffers, with a comment about race conditions
     (`flash-attn-ops.c`, about line 845).

## Verification
| step | result |
|---|---|
| ran the module | 6 arms × 100 calls, all `ok`; `bench.nd_probs analyse` per arm |
| self-tests | `tests/test_nd_board_knobs.py` 17 passed; board tests 41 passed in all; `tests/test_nd_probs.py` (unchanged tool) |
| independent re-derivation | B1 bit-identical: the analysis tool gives `share_bit_identical` 1.0 over 680 positions; a direct count of distinct whole log-probability sequences per prompt in the raw rows gives 0 of 20 prompts varying. B0: tool 0.21%, direct count 20 of 20 varying. The two methods agree. |
| mutation check | `_ND_ENV_RE` end anchor removed: `test_variables_outside_the_whitelist_are_refused[GGML_HEXAGON_NHVX=1;rm]` failed; restored, 17 passed. The analysis tool is unchanged since m4's mutation checks. |
| setting took effect | lane logs: B1 `threads 1, hvx 1`; B2 `hmx 0`; B3 `flash_attn = disabled`; B4 had no log line for the FA path (see below) |

## Direction checks
| arm | expected (pre-registered) | measured | |
|---|---|---|---|
| B0, B0b | about 0% bit-identical, median about 0.01 | 0.2% / 0.0%, 0.0071 / 0.0084 | OK |
| B1–B4 | no stated direction | see table | – |

## Constants introduced
| symbol | value | provenance | range | affects |
|---|---|---|---|---|
| request set | first 20 agent prompts | DESIGN, pre-registered | – | all arms |
| "removes" bar | ≥ 95% bit-identical | DESIGN, pre-registered | – | rule result |

## Numbers that changed
None. This is a new module.

## Disagreements recorded, not resolved
- **B3 at 94.0% sits 1 point under the pre-registered "removes" bar.** It is reported as "moves", not rounded up.
- **The baseline jitter median (0.0071–0.0084) is lower than m2's 20-prompt subset (0.0133, another boot).** Only same-boot
  arms are compared, as pre-registered. The cause is unknown.

## Blocked / needs a decision
- **B5 (`MM_SELECT=1`) not run.** It would test whether the remainder lives in the HMX matrix multiply. It needs about
  25 min of board time, on the SM8650 (human: SM8650 time can be arranged) or the SM8750.
- **Not pre-registered yet, proposed next:**
  - `NHVX=2` (a cheaper full fix?);
  - one thread and `-fa off` on Qwen3 (the other varying model);
  - all arms on the SM8750 (v79);
  - a larger prompt set for B1 (100 prompts) to firm up "100%";
  - a patched build that fixes the thread combine order or adds a barrier in the HMX attention kernel: the cheap fix, if
    one exists.

## What I could not verify
- **The mechanism inside the HMX attention kernel:** a varying reduction order, or a data race on shared VTCM. Both fit;
  neither is tested. A race would also fit the rare far-off calls better than a reordering.
- **B4's FA path:** the lane log does not print which FA path was used, so that `FA_SELECT=1` moved attention to HVX is
  taken from the source code (`opt_fa_select`). The 2.7× latency is consistent with it.
- **Small sample:** 20 prompts, one boot, one model, one chip. "100%" means 680 of 680 positions and 20 of 20 prompts, not
  a proof.
- **Latency:** the latency is the laptop-side wall-clock per call (prefill and decode together), not a board-side
  profiler figure.

## Addendum, 2026-11-12 21:00: prior report found (must be cited; changes what is new)
A search of llama.cpp's issue tracker, which the earlier related-work check had not covered, found
**llama.cpp issue #26759** (opened 2026-08-08 by sriharshapy):
"(ggml-hexagon) FLASH_ATTN_EXT produces nondeterministic wrong results on the HMX path (v75/SM8650)".

**What the issue reports:**
- **Same chip, kernel level:** `test-backend-ops -b HTP0 -o FLASH_ATTN_EXT` gives about 100 failing cases of 5,241, and
  the failing set changes from run to run (errors up to 0.31).
- **HMX off:** about 102 → 2 failures.
- **Root cause:** a race in the HMX queue (an O-update left in flight while V tiles are overwritten). The reporter says
  "this race condition only caused part of the problem ... The other issue which is causing the errors is still
  unknown".
- **Proposed drain fix:** about half the failures, +0.1% time. Not submitted as a PR.

**Status:** labelled `bug-unconfirmed`, with no maintainer comment, and closed as stale on 2026-09-22.

**Related fix:** commit `990e3bfee` ("hexagon: fix FA HMX queue ordering in the pipelined path", #27042, 2026-08-19) is
**in our pinned build**. The code comment at `flash-attn-ops.c` about line 2136 describes exactly that race as fixed.
On our build, test-backend-ops on v75 gave 53 failures, all small (0.0007–0.0010; m2 addendum), not 0.31.

**What this changes:**
- **Not new:** "the HMX flash-attention kernel on SM8650 is run-to-run nondeterministic" was reported at kernel level
  three months before m9. Cite it; do not claim it.
- **What m9 adds:**
  1. the nondeterminism **persists in a build that contains the race fix**;
  2. it is measured **at the model-output level** (word probabilities and replies), not in a kernel test;
  3. switches that remove it, with their costs: one thread 100% at 2.1×; `-fa off` 94% at 1.6×; HMX off 97% at 7.5×;
  4. a remainder outside fused attention (removed only by one thread or HMX off);
  5. its consequences for benchmarks and an agent (other modules).
- **Next test:** apply the issue's "drain the queue before the V interleave" idea, or a full barrier, to the pinned
  build, and run B0 against the patched build. That tests the cheap-fix question directly.
