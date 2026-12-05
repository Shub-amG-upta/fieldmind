You are continuing the MobiSys 2027 paper "Same Prompt, Different Answer" (run-to-run nondeterminism of LLMs on Snapdragon
NPUs, llama.cpp Hexagon backend). Abstract registration 27 Nov 2026, paper 4 Dec 2026. Repo `~/projects/fieldmind`, branch
`nd-paper` (Shubham's results also live in worktree `~/projects/fieldmind-bc`, branch `bc-runs`). State as of 2026-11-14
about 23:20.

## Read first
- `paper_nd/TASKS.md`: the shared task board (14 items, owners G = us/this Mac/SM8750, S = Shubham/his Mac/SM8650; rules 1–8).
- `paper_nd/FINDINGS_MAP.md`: every finding, cause and fix, with strength, novelty and importance.
- `reports/nd/m9_cause_prereg.md`: every amendment M9-1 … M9-26 (pre-registrations).
- `reports/nd/INDEX.md`: one line per report. The reports are in `reports/nd/`.
- The CLAUDE.md rules and the memory files apply.

## Standing rules from Gagan (all saved in memory)
- **Push yourself,** as each task completes: `nd-paper`, `bc-runs`, task branches. Never `main`, never force. The remote is
  `ssh://git@ssh.github.com:443/Gagan-453/field-mind.git` (port 22 is blocked).
- **Standing OK** (23:05): start the next useful run without asking. Still:
  - pre-register before the first call;
  - claim on TASKS.md and push the claim before starting;
  - no board deletions except our own finished build folders under `/data/local/tmp/llm/nd_m3/`;
  - nothing public (the upstream issue is Gagan's call).
- **Rule 8:** no idle machine. When the Mac or the SM8750 is idle, claim the next unclaimed item by rank.
- **Check Shubham's pushes about every 30 min** (`nd-paper`, `fe-baseline`, `bc-runs`, `sm8650-*`); act on them (read his
  results, run his Mac handoffs).
- A Monitor is capped at 30 min. Use a 25-min sleep, then one check, then re-arm.
- **Known pitfall:** a waiter script must not `pgrep -f` a pattern contained in its own command line (it deadlocks).

## The cause, found today (SM8750 v79 and SM8650 v75)
- **The mechanism:** the multithreaded HVX output copy (`transfer_output_chunk_threaded`) reads HMX's output tiles before
  HMX has finished. The HMX queue sets `done` when `hmx_matmul_worker_fn` returns, which is after the HMX instructions are
  *issued*, not completed. More threads means an earlier read of late tiles.
- **The evidence:**

  | test | result |
  |---|---|
  | thread sweeps | 4 curves; adding threads never helps |
  | stage test (M9-17) | output copy on 1 thread: 100% / 93.8%; other stages no effect |
  | 100 µs wait before the copy (M9-20) | 100% / 100% |
  | row split instead of column split | 0.2% |
  | **SM8650 (M9-22, Shubham ran)** | **the wait gives 100% / 99.85% with fused attention on; pinned 0–0.18%** |
  | wait sweep (M9-21) | 1–30 µs no effect; 100 µs 100% / 93.5% (one tail call); reading "not reproduced" |
  | read-back F1 (M9-23) | no effect |
- **Post hoc:** waits up to 30 µs cost nothing (hidden behind the HMX job); 100 µs costs about +0.4 s per call (+17–19%).
- **"@" garbage bursts:** 0 of 4,000 calls at 1–5 HVX threads, about 2% at 6; S-out did not stop them (4.5%); 0 in 400
  with the 100 µs wait.

## Running now and queued (SM8750, serial 1d9c8f40; each driver waits for the previous one)
| # | run | driver | output | about |
|---|---|---|---|---|
| 1 | **M9-24 poll fix F3** (1897ac77c: marker in every output vector; spin until HMX has overwritten all of them before `done`; 2 ms timeout). Arms P_a, B0_a, P_b, B0_b | `results/nd/run_m9_24.sh` | `results/nd/m9_poll_sm8750/` | 23:25 → 00:20 |
| 2 | **M9-25 garbage at scale** (Shubham's FaultExplainer runner in fieldmind-bc, 108 long-prompt calls per arm: B0, W f7a381369, and P only if M9-24 reads 1) | `results/nd/run_m9_25.sh` | `results/nd/m9_garbage_sm8750/` | about 00:20 → 04:00 |
| 3 | **M9-26 SM8750 operation map** (#6b; arms D_a, T1_a, T1_b, D_b; op groups) | `results/nd/run_6b_sm8750.sh` | `results/nd/m9_opaudit_sm8750/` | after M9-25 |

- **M9-25 waits up to 1 h for `results/nd/m9_poll_sm8750/result.json`** with a `"reading"` key. **You must write it when
  reading M9-24** (as for M9-23: arms, shares, the reading by M9-24's rules). Otherwise the P arm is skipped.
- **Mac:** the "master + poll" build (658d9ed46 on master adde94c11, ND_IMAGE v0.8 digest e39e5e9c…) is building in
  `~/nd-m3-build/master-spoll`, for an upstream PR.

## Update at 23:30
**M9-24 P_a (the first poll arm) = 15.3%,** the pinned range. The poll fix likely fails (reading 2, "no effect", if P_b
also < 0.95). Candidate explanations to consider next, **not tested**:
- (a) HMX writes the marker words early, or out of order, before the rest of each vector, so the markers are overwritten
  before the tile is complete;
- (b) the "done-at-issue" hypothesis is wrong, and the variation comes from elsewhere in the 30–100 µs window.

The 100 µs wait remains the only intervention that removes it, on both chips.

## Update at 00:00 (15 Nov)
**M9-24 reading: "no effect"** (P_a 15.3%, P_b 5.8%; B0_a 4.2%; B0_b was still running and cannot change the reading).
- `results/nd/m9_poll_sm8750/result.json` is **already written** (f734bad), so M9-25 runs B0 and W only.
- **Done:** B0_b 0.2%; `result.json` refreshed; report `reports/nd/m9_poll_sm8750.md` and INDEX row pushed (a69ab78). M9-25 started at 00:13 with arms B0 and W.
- **Cost of polling:** P median 2.45–2.48 s vs B0 2.36 s (it waits, but not long enough, or on the wrong thing).
- **The real fix is still open.** Only the 100 µs wait works.

## Update at 00:55
**M9-25 B0 (pinned):** 17 of the first 27 FaultExplainer calls are "@" garbage (from call 9), 0 errors. Garbage replies
run to the 1,400-token cap, so B0 takes about 1.3 min per call: B0 ends about 02:40, W about 05:00–05:30, then M9-26.

## Next steps
1. **When M9-24 ends:** compute the reading (both P ≥ 0.99 and both B0 < 0.95 → "the poll fixes it"; cost near-free if
   P's median is within 5% of B0's). Write `result.json`, then `reports/nd/m9_poll_sm8750.md` and an INDEX row. Commit and
   push.
2. **If F3 works:**
   - fill in the "Fix" section of `paper_nd/UPSTREAM_ISSUE_DRAFT.md`;
   - pre-register and run the poll fix on master (`master-spoll`), and on the SM8650 (S, via TASKS);
   - then #9 (GSM8K with the fix).

   **If F3 fails:** next candidates are an HMX drain via unlock/relock, or polling more words.
3. **M9-25 and M9-26 reports** as they finish. Update `FINDINGS_MAP.md` (C10, X6, X7, F9) and `PROGRESS.md`.
4. **Laptop items claimed by G:** #3 (shape model, optional), #10 (upstream draft, fix section pending).

## Shubham's side (SM8650 ab8f6592, his laptop)
- **Done:** #7 (M9-22, read by G).
- **Queued:** M9-13 resume, M9-S8 (Genie runner, `bench/nd_genie.py`), A9b, then #6c (op audit). #6c needs the #6a
  package `~/nd-m3-build/pin-6a-55dac3750-pkg.tar.gz`, which was AirDropped; checksums in `results/nd/m9_opaudit/`.
- **His reading-test runs on this Mac** are done and pushed: A6 (04171c1), A9 steps 1–3 (c2fbd8b). He scores them.
- **His A8 finding:** the lowercase-only yes/no grammar forced a choice, so the 4-bit "yes-man" reading was withdrawn.

## Paths
- **Builds:** `~/nd-m3-build/<label>/pkg/llama.cpp` (pin-swait = W100 f7a381369, pin-spoll = F3, pin-repeat = #6a harness,
  pin-sout, master-adde94c). Build script `bench/nd_build_m3.sh <sha> <label>`.
- **Board packages:** `/data/local/tmp/llm/nd_m3/` (currently pin-swait, pin-spoll, pin-sreadback, pin-sout, master,
  pin-syncht; about 290 MB free).
- **Runner and analysis:** queue `bench/nd_queue.sh`; analysis `bench.nd_probs analyse` (`jitter.share_bit_identical`).
  The primary measure sets aside the first 2 calls of each session.
