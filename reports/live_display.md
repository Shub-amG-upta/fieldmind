# live display / stage monitor on the board's screen — report

## Status
PARTIAL — built and checked on the laptop: the stage monitor served as a web page (`bench/live_display.py`,
`bench/display/index.html`, `bench/display/preview.html`), a `--demo` run mode in `bench/benchmark.py` that keeps demo
runs out of `results/benchmarks/`, the commands that put the page on the board's screen (`adb reverse`, stay-on, `am
start`), and a laptop preview that replays a saved board run at phone sizes. **Nothing here has run on the QIDK**:
this laptop has no `adb` and the board was not connected (see "What I could not verify").

What was built:

| piece | file | what |
|---|---|---|
| page | `bench/display/index.html` | one offline file; **stage** view (state, code-written headline, top cause + shown confidence + the facts it cites, actions, units busy/idle, chip, score, a strip with one cell per tick) and **monitor** view (the terminal frame, same lines and colours); polls `/state` once a second; full screen; screen wake lock; "laptop not answering" note |
| preview | `bench/display/preview.html` | the page in landscape and portrait frames at a size computed from the board's pixels and dpi |
| server | `bench/live_display.py` | `Display` (stdlib HTTP on 127.0.0.1: `/`, `/preview`, `/state`, `/health`), `ansi_to_html`, `stage()`, `Replay`, `phone_open` / `phone_close`, `ReverseKeeper`, `preview` and `phone` commands |
| runner | `bench/benchmark.py` | `--demo`, `--display-port`, `--no-phone`, `--phone-browser`; demo folder `results/demo/<time>/<name>/`; a second `Screen` for the page (the terminal's is not shared across threads); page kept up until Enter |
| monitor | `bench/stage_monitor_multi.py` | `Screen.frame` split into `Screen.parts` (data) + `render` (drawing); behaviour unchanged |
| tests | `tests/test_live_display.py` (board tier) | 7 tests, below |
| guide | `BENCHMARK_GUIDE.md` | four option rows, section 4a |

The page only reads what the terminal monitor reads (the tick file, the lanes' `/slots` and `/health`, the board
samples); the agent, its config and the scoring are untouched.

## Verification
| step | result |
|---|---|
| ran the module | `python -m bench.live_display preview results/benchmarks/bev3_armB/ep_A01_fcv_seize_multi.run.json.gz` (a tracked board run with the decider, 130 ticks): served, `/state` at tick 84 = TRIP_IMMINENT, rank-1 RCA-01 ✓ conf 0.765, 88 calls, 43,367 tokens in, the same totals as the monitor lines in the same response. Screenshots in headless Chrome at 914×411 and 411×914 CSS px (stage), 914×411 (monitor), the preview page, and two more episodes (N01 no-fault, C01 held-out cause): all laid out without overlap. Live: `scripts/benchmark.sh livecheck ep_B01_tube_leak --arch bev --backend mock --demo --display-port 8092 --plain`; `/state` polled during the run read ticks 54, 83, 112, 137, 161 (mode `mock`); results in `results/demo/20261201T204531/livecheck/`, `git status` shows nothing new under `results/`. |
| self-tests | `test_live_display.py` 7 passed. Board tier 85 passed, 1 skipped (was 78 + 7 new). Quick tier 307 passed, 4 skipped. |
| independent re-derivation | Published group top-1 of the replayed ep_A01, end of episode: page 0.877 (n 106, via `bench.evaluator.t2_root_cause`); from the raw run records and `data/kb/case_groups.json` membership directly (no evaluator, no monitor code) 93/106 = 0.877358; the board run's own saved summary 0.877. Relative difference 4.1e-4 = the evaluator's rounding to 3 decimals (round(93/106, 3) = 0.877). |
| mutation check | 9 corruptions, 9 caught (`PYTHONDONTWRITEBYTECODE=1`): `dim` class renamed and HTML escaping dropped (`test_colours_…`); decision confidence shown instead of shown confidence and evidence always F1 (`test_the_stage_view_…`); page frame one row short (`test_the_monitor_view_…`); demo saved beside the benchmarks (`test_a_demo_run_…`); reverse port not removed on close (`test_the_board_screen_…`); keeper condition inverted (`test_a_lost_reverse_port_…`); browser error ignored (`test_a_board_without_a_browser_…`). |

Tests, each against an outcome: the monitor view's text equals the terminal frame for the same tick file and size,
fetched over HTTP; colour codes become classes with no character lost and `<script>` escaped; the stage view at tick 84
equals that tick's record (state, headline, rank-1 case, `confidence_shown`, cited facts' L1 text, actions, strip) and
its score equals the share of right marks on its own strip; a `--demo` mock run writes nothing beside the benchmarks and
does not touch the board; the adb calls made on the board and undone afterwards; a missing browser or board is
reported, not hidden; a lost reverse port is put back and a present one left alone.

## Direction checks
| claim | expected | measured | |
|---|---|---|---|
| a replay advances → the page's tick rises | rises | live mock demo: 54 → 83 → 112 → 137 → 161 | OK |
| a scored tick marked right → score rises | group top-1 = right / scored | 93 right of 106 → 0.877 | OK |
| board unplugged → reverse port restored | restored | fake adb with no ports listed: `restored ≥ 1`; with the port listed: 0 | OK (fake adb, not the board) |

## Constants introduced
| symbol | value | provenance | range | affects |
|---|---|---|---|---|
| page poll period | 1 s | ASSUMED (choice) | 0.5-5 s | how stale the page is; requests over USB (each builds one frame on the laptop) |
| `PARTS_TTL_S` | 0.5 s | ASSUMED (choice) | 0.2-2 s | how often the run is re-read when several pages poll |
| reverse-keeper period | 10 s | ASSUMED (choice) | 2-30 s | how long the page is dark after a replug; one `adb reverse --list` per period |
| default port | 8090 | ASSUMED (choice: free of the lanes' 8080-8082) | any free port | the page URL |
| monitor view width | 190 columns | measured: the bev tick table is ~190 characters wide on this monitor | 160-220 | font size of the monitor view |
| preview board size | 2400 × 1080 at 420 dpi | ASSUMED, **not the QIDK's** (a common phone panel) | any | the preview only; the page itself adapts to the real screen |
| replay pace | 1 s per tick | ASSUMED (choice) | 0-30 s | the preview only |

No physics constants, thresholds, band edges, episodes or `configs/` values were touched.

## Numbers that changed
None. The monitor's frame is drawn from the same function as before (`render`); the only change there is that the data
step is callable on its own (`Screen.parts`). Benchmark runs without `--demo` are unchanged (board tier 85/85 + 1 skip).

## Disagreements recorded, not resolved
1. A replay's elapsed time is the recorded run's (sum of tick latencies), plus up to one replay step while it waits;
   labelled "recorded run" on the page. Not a disagreement with any number; noted so nobody reads it as a live time.
2. A replay of a run without per-tick samples shows "Chip: not replayed". The tracked board runs before 6 Nov have no
   `wall_t` on their ticks, so their samples cannot be matched to ticks (same limit as `reports/monitor_board_resources.md`).

## Decisions taken
- Demo runs keep the full board protocol (sha256, placement checks, cooling) and only change where results go: a
  timestamped folder under `results/demo/` (gitignored), so a demo name is never refused, skipped or mixed with a test.
- The page is served from the laptop (agent code runs there until phase 4); the board only renders it.
- The server listens on 127.0.0.1 only; the board reaches it through `adb reverse`, nothing else can.
- After the episodes the page stays up until Enter (on a terminal); with `--plain` it stops with the run.
- No red on the page, as on the monitor: states are green, amber, orange, magenta.

## Blocked / needs a decision
None blocked. One question for the evaluation: the stage view shows the true cause and right/wrong marks (useful to
evaluators, it is how the monitor scores). If the audience should see only what an engineer would see, those need a
switch; not built.

## What I could not verify
- **Everything on the board.** This laptop has no `adb` (`sudo dnf install android-tools`). Unchecked: that the QIDK has
  a browser (`adb shell pm list packages | grep -iE 'chrome|browser|webview'`); `adb reverse` on it; `am start -a VIEW`
  opening it; `svc power stayon usb`, `wm dismiss-keyguard` and the `stay_on_while_plugged_in` setting on its Android;
  the wake lock in its browser; its screen size (`adb shell wm size`, `wm density`). Check in that order with
  `python -m bench.live_display preview <run> --phone`, before the evaluation, without a model run.
- **The display's cost on the board.** The browser, the screen and one request a second use the board's CPU/GPU and
  heat the chip; unmeasured. Demo runs are kept out of the benchmarks for this reason. Measure with one episode with and
  without `--demo` (chip temperature and lane call times) if a demo number is ever quoted.
- The page in the board's own browser engine: checked in Chrome on the laptop only; `color-mix()` (badges) needs
  Chrome 111+ / Android WebView of that age; older engines show the badges without a tint.
