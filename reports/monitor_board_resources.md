# stage monitor / board resources per tick — report

## Status
PARTIAL — built and checked on the laptop side without a board: the stage monitor shows the chip's CPU and NPU
temperature, board memory in use and each lane's RSS for every tick; every board run saves them per tick
(`<stem>.tick_resources.jsonl`) and `bench.episode_stats --resources` compares runs. **Nothing here has run on the
QIDK yet**: the new sampler's pass time, the live feed's cost and the clock link's error on the board are unmeasured
(commands under "What I could not verify").

What was built:

| piece | file | what |
|---|---|---|
| sampler, fork-free | `bench/board_sampler.sh` | same output format, files read with the shell's `read`; new `M <MemTotal> <MemAvailable>` line; `SAMPLER_SYS` / `SAMPLER_MEMINFO` let a test point it at a fake tree |
| sampler, host side | `bench/board_sampler.py` | `series()` (one record per sample, laptop time), `clock_link()` (board uptime → laptop time, error bound), `LiveTail` (follows the board file every 2 s), `parse()` gains `memory` and `period_s` |
| tick time | `run_demo.py` | `LiveTickWriter` stamps `wall_t` (laptop time the tick was published) on each tick line |
| matching | `bench/board_resources.py` (new) | `match()` ticks ↔ samples, `summary()` per episode: one rule for the monitor, the saved file and the stats |
| runner | `bench/benchmark.py` | starts `LiveTail` (default on, `--no-live-resources`), writes `<stem>.tick_resources.jsonl` from the full pulled `samples.txt`, `meta.resources.per_tick` / `clock` / `live_feed`, `meta.live_resources`, six new `RESULTS.md` columns |
| monitor | `bench/stage_monitor_multi.py` | BOARD unit row (now, first tick, peak, sample age, ticks with own sample), a `memory: RSS` line under each lane, tick columns `cpu°C npu°C memMB rssMB`, legend |
| stats | `bench/episode_stats.py` | per-tick section in ten tick ranges; `--resources TEST [TEST ...]` compares runs across tests |
| bug fix | `bench/board.py` | `board_serial()` returned an exception, not None, on a host without `adb`, so every mock benchmark failed there |
| guide | `BENCHMARK_GUIDE.md` | flag, BOARD row, columns, files |

Matching rule (`bench/board_resources.py`): a tick's window is (previous tick's publish time, its own], laptop clock;
the first tick's window starts at its publish time minus its own run time. Temperature = hottest sample inside the
window; a tick with none shows the last earlier sample, marked `own: false` with `age_s`, shown in (brackets) on the
monitor. Memory = last sample at or before the tick's end. No sample yet, or no clock link → None, shown as `–`.
Never interpolated.

## Verification
| step | result |
|---|---|
| ran the module | End-to-end on this VM without a board (a driver script, not committed): the real `board_sampler.sh` under dash against a fake sysfs with the board's 75 zone names, two fake server processes (`llama-server --port 8080` holding 300 MiB then +50 MiB; `bev-decide --port 8082`), one NPU zone heated +0.5 °C every 0.5 s, `board._adb` replaced by a local shell, a mock realtime episode (`dev_A02_fcv_seize_fast`, tick 0.6 s). Run: rc 0, 50.1 s, 80 ticks, 47 with a sample of their own, sample period 1.01 s, live feed 23 polls / 0 errors, clock link err 0.001 s (local). Live monitor frame mid-run showed the BOARD row, the NPU lane's RSS line and per-tick columns with bracketed carried values. `episode_stats` per-tick section and `--resources` on old tests (`bevideas_A_meas`) run. |
| self-tests | touched files: `test_board_sampler.py` 7, `test_board_resources.py` 5 (new), `test_stage_monitor_multi.py` 14, `test_live_ticks.py` 2, `test_benchmark.py` 20 of 21 pass. The one failure, `test_real_time_answers_get_the_tokens_of_their_own_envelope`, fails identically before this change (timing-dependent, see Disagreements). Full suite: see the last row. |
| independent re-derivation | NPU °C of four ticks (two own, two carried) by awk over the raw `samples.txt` (window converted to board uptime by hand) vs `match()`: 86 / 86, 104 / 104, 83 / 83, 102 / 102, relative difference 0. Against the heater's own write log (a third route, no sampler code): the last value written before each tick's end is 86.0, 104.5, 83.5, 102.5 — equal or one heater step (0.5 °C) ahead, as expected when a write lands between the sample and the tick's end. NPU lane RSS growth: `summary()` +50.0 MB vs the 50 MiB the fake server allocated (51,200 kB / 1024). Peak NPU °C over the run: per-tick 127.0 vs the existing per-episode `parse()` 127.0. |
| mutation check | 11 corruptions, 11 caught (run twice, the second with `PYTHONDONTWRITEBYTECODE=1`, see below): MemFree read for MemAvailable (`test_the_sampler_script_reads_a_sys_tree_without_cat`); zone type/value swapped (same); memory in use = MemAvailable (`test_series_…`); first instead of last block boundary in `LiveTail` (`test_live_tail_…`, only after the test was strengthened to feed two finished blocks at once); first window open at its start, window end exclusive, min instead of max (`test_board_resources.py`, 2-3 tests each); brackets dropped for carried values (`test_ticks_show_…_in_brackets`); samples file looked up under the wrong name (`test_the_viewer_finds_…`); the clock link ignored when saving (`test_per_tick_resources_are_saved_…`); `wall_t` from the monotonic clock (`test_a_tick_is_on_disk_…`). |
| full suite | Same VM, same generated episodes (all 66 match `episodes.sha256`). Untouched HEAD in a separate worktree: 37 failed, 586 passed, 2 skipped, 8 errors (19 min). This change: **2 failed, 644 passed, 2 skipped** (22 min). No test fails only with this change. The 43 that pass now all failed on HEAD with "No such file or directory: 'adb'" (this VM has no adb; fixed in `board.board_serial`). The 2 failing in both are this VM's: `test_real_time_answers_get_the_tokens_of_their_own_envelope` (timing, Disagreement 3) and `test_board_session.py::test_killed_episode_is_redone_and_finished_ones_are_skipped` (`systemd-inhibit`: "Failed to connect to bus", no system bus in this container). |

Two tests were strengthened before the mutation check because they could not fail: the sampler-script test only
asserted MemTotal > MemAvailable > 0 (MemFree also passes; MemFree and MemAvailable differ by 2.3% of MemTotal on
this VM, too close for a live reading), now a fake meminfo with distinct values; and the `LiveTail` test never fed
two finished blocks in one read.

Bytecode note: the first mutation run left a stale `.pyc` for a same-length mutation (`max` → `min`) restored in the
same second, and the next test run used it (it failed with min's values). The `.pyc` files were deleted and the
mutation set rerun without bytecode; anyone mutation-checking in this repo should run with
`PYTHONDONTWRITEBYTECODE=1`.

## Direction checks
| claim | expected | measured | |
|---|---|---|---|
| zone heats → per-tick NPU °C rises | rises, never falls | 84 → 89 → 93 → 98 → 103 → 108 → 112 → 117 → 122 → 127 over the ten tick ranges (e2e) | OK (fake zone, not the chip) |
| server allocates → its RSS rises | +50 MiB | +50.0 MB at ticks 49-56 (allocated 25 s in) | OK |
| MemAvailable falls → memory in use rises | rises | `test_series_…`: 12,000,000 → 11,000,000 kB available gives 3906.2 → 4882.8 MB in use | OK |
| sample after the tick → not in that tick | excluded | `test_per_tick_resources_…`: the 1102 sample is not in tick 10 (ends 1101.0) | OK |
| fork-free sampler → shorter pass | shorter | this VM: old 0.184 s / pass beyond the 1 s sleep, new 0.008 s; sampler children's CPU (`S` cutime) 15 → 0 ticks. **Board: unmeasured** | PROVISIONAL |

## Constants introduced
| symbol | value | provenance | range | affects |
|---|---|---|---|---|
| LiveTail poll period | 2.0 s | ASSUMED (choice) | 1-5 s | how stale the monitor's newest values are (up to poll + one pass); adb load on the board. Not the saved numbers (built from the full file) |
| clock link tries | 3, fastest kept | ASSUMED (choice) | 1-5 | the error bound `err_s` (half the fastest adb round trip) |
| board memory in use | MemTotal - MemAvailable | CITED: proc(5), MemAvailable = memory available for new allocations without swapping | — | `memMB`, `mem_used_mb` |
| MB | kB / 1024 | DERIVED: same unit as the existing `peak_rss_mb` (so MiB) | — | every MB figure |
| sampler PERIOD_S | 1 s | unchanged (existing) | — | the sleep between passes; the period is measured, not assumed |

No physics constants, thresholds, band edges or `configs/base.yaml` values were touched.

## Numbers that changed
| quantity | old | new | depends on it |
|---|---|---|---|
| sampler period (170 saved board runs) | mean gap 4.3-5.0 s per file, max 5.8 s (documented as 1 s) | expected ~1 s; **unmeasured on the board** | ticks with their own sample; every per-episode figure's resolution |
| sampler's own CPU (170 saved board runs) | median 0.75 cores (0.73-0.82), mostly its ~170 `cat` children per pass | expected far lower; **unmeasured** | `cpu_busy_pct`, possibly CPU zone temperatures |
| `parse()` output | — | adds `memory`, `period_s` | `resources.json`, `episode_stats` |
| summary `meta` | — | adds `live_resources`, `resources.clock`, `resources.live_feed`, `resources.per_tick` | `RESULTS.md`, `episode_stats --resources` |
| tick file line | — | adds `wall_t` (the run file does not get it) | `match()` |

## Disagreements recorded, not resolved
1. **Older board measurements carried the sampler's own load.** On the 8 board cores (cpufreq policies 0, 2, 5, 7 →
   cores 0-1, 2-4, 5-6, 7), 0.75 cores is about 9.4 points of the 27.6% median `cpu_busy_pct`, about a third of it.
   Earlier runs' board CPU busy, and plausibly their CPU zone temperatures, include that load; runs from now on will
   not. **Board CPU busy and CPU °C from before and after this change are not comparable**. Whether the
   CPU temperatures actually moved is untested (needs the before/after board run below). NPU zones peaked at
   95-97 °C in the old runs (`bevideas_A_meas`); the sampler runs on the CPU, so no effect on them is expected,
   also untested.
2. **The docstring said 1 Hz; the file said 4.3-5.0 s.** Text corrected in `board_sampler.py`, `RESULTS.md` and
   `episode_stats` ("once a second" removed); the period is now reported from the samples.
3. **`test_real_time_answers_get_the_tokens_of_their_own_envelope` fails before and after this change**, with a
   different total each run (9211/11832, 11999/12674, 12404/15178): at `--tick-s 0.02` on this VM some answers
   arrive stale; the test drops stale jobs from one side and keeps their envelopes on the other. Presumably passes on
   the faster laptop. Not touched (not in scope); the test should exclude stale envelopes too or use a longer tick.

## Blocked / needs a decision
None blocked. Decisions taken (the user approved the plan's recommendations):
- Sampler made fork-free (output format unchanged), knowing it breaks comparability of board CPU busy with older runs
  (Disagreement 1).
- Zone rule unchanged: CPU = hottest `cpu*` zone, NPU = hottest `nsp|cdsp|q6|npu` zone (`bench.board.summarise`), the
  same as the before/after chip temperatures. DDR is in the raw samples, not shown.
- Live feed on by default; `--no-live-resources` turns it off. It is **not** a test setting (a different setting
  would refuse the test folder); each run records it in `meta.live_resources`.
- Conservative choices made without asking: the per-tick file is built from the full pulled `samples.txt`, never the
  live feed; carried values are labelled, not hidden or filled in; memory claims kept to what is measured (below).

## What I could not verify
- **Nothing ran on the board.** Unchecked there: the script under Android's `sh` (mksh: `read -r`, `set -f`,
  `set -- $l` / `shift 13`, `${x##*/}`), `pidof`, `adb exec-out tail -c +N` (there is a `cat` fallback), and the real
  pass time. Check, in order, with the lanes up (`/board-up`):
  1. `.venv/bin/python -m bench.board_sampler probe`, then one episode with the live feed:
     `scripts/benchmark.sh res_check_on dev_A01_fcv_seize`. Look at `period_s`, `sampler_cpu_s / duration_s`,
     `per_tick.ticks_with_own_sample`, `clock.err_s` in its `resources.json`.
  2. After a cooling gap, the same with `--no-live-resources` (`res_check_off`). Compare median call time per lane
     (`episode_stats --resources res_check_on res_check_off` and the per-agent table) to measure the live feed's cost.
     One run each is not a comparison of record; it tells whether the 2 s poll is cheap enough.
- **Whether MemAvailable sees the NPU's DMA buffers.** `reports/bev_measurement.md` 2A measured them with
  `dmabuf_dump` (NPU lane 2,468 MB, which RSS misses). That board memory in use counts them is expected, because it is
  board-wide, but not checked. Check: `dmabuf_dump` total and `M` line before and after starting the NPU lane; the
  in-use change should be about RSS + DMA. Until then the monitor and guide say "board-wide", not "includes the
  buffers".
- Supply power: `/sys/class/power_supply` is permission-denied on this board (bev_measurement Part 1), so the `W`
  lines stay absent; nothing new depends on them.
- Older runs cannot be split per tick (no `wall_t` in their tick or run files); they compare per episode only, and
  `--resources` labels them that way.
- Clock link error on this VM was 1 ms (local shell); over USB adb it is half an adb round trip, recorded per run.
