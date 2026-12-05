# Patch spec: ND_STALE, a stale-read detector at the HMX output copy (for G to build; S registers M9-S177 before any call)

Written 2026-11-24 18:15 (laptop clock) by S, answering G's 15:39 "yes to the element-dump build; send the spec".

## Question
The 24 Nov post hoc review found that a longer wait makes the disturbance smaller as well as rarer (size W60/W0 0.80 and 0.68, smaller on 18 of
20 prompts, `reports/nd/rawdata_review_2026-11-24.md` §2). Two readings, different mechanisms:
- **partial landing:** the output copy reads the HMX result buffer while part of it is still being written (some elements of a chunk stale,
  the stale share varies, the wait lets more land);
- **discrete miss:** whole pieces (chunks, tiles) are read stale or not at all (the wait changes how often, not how much).
Nothing so far shows which, because every probe that could look inside (sync after each op, host copy and hash; M9-S61 read "a per-layer sync removes it" on the SM8750; paper limitation 4) moves the race.

## Why not "dump W0 and W60 and compare"
That needs a per-op host copy of the output, which is a sync per op, which is the probe that moves it. A detector that works inside one run avoids
the comparison across runs and across arms.

## Design: re-read after the join, compare with what was read first
Base: **pin-nopipe `d0449474e`** (synchronous HMX loop: when `transfer_output_chunk_threaded` returns, nothing overwrites the VTCM output buffer
until the next chunk's HMX job starts, so a later re-read sees the same buffer). Do not use a pipelined base.

In `matmul-ops.c`, `transfer_output_chunk_threaded` (the function `ND_LINE=out` waits at the entry of), when `ND_STALE` is set:
1. run the existing threaded copy unchanged (VTCM `vtcm_src` fp16 tiles to `dst`);
2. after the workers have joined, **re-run the same conversion from `vtcm_src` into a scratch buffer** (same code path, one thread is enough),
   then compare the scratch with what the first pass wrote to `dst` (same float bits, same `src2` handling as the first pass);
3. count per chunk: elements compared, elements differing, 32 x 32 tiles with at least one differing element, and the tile-row / tile-column of the
   first differing tile. Accumulate per DSP session in plain counters, no extra synchronisation, no extra barrier;
4. **re-read twice** (a second re-read right after the first) and count the second pass's differences separately: if the buffer is still changing
   after the first re-read, the first count is a lower bound and the second pass shows it.
`ND_STALE` rides in `kparams->vtcm_src3_size` like every earlier switch. Bits in use: 1, 2, 4 (inline mask), 8 (wq once), 16 (cbar), 32 (wqdup),
64..2048 (`ND_LINE`), 4096 (`ND_HMX_KEEPHVX`); the field above 65535 carries `ND_LINE_US` (`us << 16`). **Pick a free bit and say which**; check
`htp_mm_init_context` and `ggml_hexagon_precompute_hmx_mm_params` so it does not collide with `us << 16`.

## What must reach the host (per call, not only per session)
The answer change is per call, so the detector is only useful if its counts can be tied to calls. The DSP-to-host counter path exists (M9-S158's
repeat counters, `ND_WQ_SELFTEST` positive control). **You know that path better than I do; please tell me what it can carry.** Minimum:
cumulative counters (chunks, stale chunks, stale elements, stale tiles, second-pass stale elements) printed by the server **after every request**
(one line in the lane log per request, so a call's counts are the difference of two lines; one call in flight at a time). Nice to have: the first
N stale events with (op name, layer, chunk, element index, first-read bits, re-read bits); N is yours to choose, say what it is.

## Controls the patch must support (registered by me, M9-S177)
- **Off:** `ND_STALE` unset = pin-nopipe behaviour byte for byte in the ops (instruction check as for pin-dmsync).
- **Positive control (`ND_STALE_SELFTEST`):** flip one known element of the first-pass copy in a known chunk, once per session; the host must
  print exactly that event. Without it a zero count means nothing (the lesson of M9-S158).
- **Negative control:** `ND_HMX_NHVX=1` (HMX matmuls on one thread, the race-free fix) with the detector on must read 0 stale elements. A nonzero
  count there means the detector sees something other than this race.
- **Perturbation check:** the re-read adds work after the copy and delays the next chunk. Compare the changed-call share with the detector on at
  W0 against the detector off at W0 on the same chip, same session type, as in M9-S172 (the pre-registration fixes the comparison before the run).
  If the detector removes the race (as every sync-type probe did), the result is "the probe moves it" and **no element reading is claimed**.

## Readings I will register (not decided here; thresholds are mine and fixed before any call)
1. Validity: self-test seen, negative control 0, detector on at W0 still varies.
2. Link to answers: per call, stale elements versus changed answer (P(changed | stale event), P(stale event | changed)). Changed calls with no
   stale event would mean the race is not at this copy.
3. Shape: per stale chunk, the share of elements stale (partial landing: many chunks with a part stale; discrete miss: all or nothing), at W0 and at W60.
4. Wait: W60 against W0 on rate and on shape.
Arms (draft, S fixes the final): detector on at W0, at W60 (`ND_LINE=out ND_LINE_US=60`), `ND_HMX_NHVX=1` with it on, self-test, detector off at W0; 20 agent
prompts, 15 reps, palindromic, the M9-S172 cooling and logging rules. About 2.5-3 h* per chip.

## Build
`git am` onto d0449474e on a branch (`nd-stale`), `bench/nd_build_m3.sh` with `HF_UI_VERSION=b11371`, same image by digest, same preset; manifest check; the
log line (e.g. "nd stale: ND_STALE=%s bit=%d") in `libggml-hexagon.so` by `strings`; every file checked against `MANIFEST.sha256`; record in
`results/nd/<run>/build_record_from_origin.txt` as for pin-nopipe. Send the patch to `paper_nd/patches/s177_stale/` and the package to S (v75 and v79 libraries in it).

## Open points for you
1. Which bit, and what the counter path can carry (above).
2. Is a one-thread scratch re-read cheap enough, or should the compare be spread over the same workers (your call; tell me what you chose, since it changes the delay).
3. Whether VTCM has room for a scratch chunk or the scratch has to live in DDR (a DDR scratch changes timing differently).
4. Any reason the first-pass `dst` cannot be compared (for example `src2` is added in place), in which case compare against a re-copy of the first pass instead.
