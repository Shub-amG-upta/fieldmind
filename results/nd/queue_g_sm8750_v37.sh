#!/bin/zsh
# SM8750 queue v37 (S for G, 2026-11-28; Shubham: "queue all of the tasks pending ... queue everything or make more tests").
# Takes over from v35 after M9-S203b so the board never waits idle for S202b day 2 (>= 12 h after day 1):
#   wait for M9-S203b to end -> if S202b day 2 has no rows yet, stop v35 and its sleeping day-2 driver (no call made; no traps in either)
#   -> M9-S203v2b (agent that plays, long replies; ~7 h*) -> M9-S202b day 2 (driver waits >= 12 h after day 1) -> M9-S207b (long answers, ~3.5 h*)
#   -> M9-S203v2d (S203v2 with the 1B, ~5 h*) -> M9-S197d (heat at equal rest, smoothed thermostat, ~2.5 h*)
#   -> M9-S198b and M9-S199 (each stops at its own space check if the board is still full; nothing deleted here).
#   F16_SRC=<path> Q4_SRC=<path> [EIGHTB_SRC=<path>] nohup caffeinate -dimsu zsh results/nd/queue_g_sm8750_v37.sh > results/nd/queue_g_sm8750_v37.out 2>&1 < /dev/null &
set -u
cd "${0:A:h}/../.."
export ANDROID_SERIAL=1d9c8f40
LOG=results/nd/queue_g_sm8750_v37.log; say() { echo "$(date '+%F %T') v37: $*" | tee -a $LOG; }
step() { local name=$1 out=$2; shift 2; say "$name"; "$@" > $out 2>&1 < /dev/null; say "$name rc=$?: $(tail -1 $out | cut -c1-200)"; }
say "start; waiting for M9-S203b"
while pgrep -f "zsh results/nd/run_m9_s203.sh sm8750" > /dev/null; do sleep 60; done
sleep 20
if [ ! -s results/nd/m9_s202_sm8750/day2/S202.jsonl ]; then
  pkill -f queue_g_sm8750_v35.sh && say "stopped v35 (S202b day 2 not started; v37 runs it after S203v2b)"
  pkill -f "run_m9_s202.sh sm8750 day2" && say "stopped the sleeping S202b day-2 driver (no rows, no call)"
fi
while pgrep -f "run_m9_s20[2].sh sm8750" > /dev/null; do sleep 60; done
step M9-S203v2b results/nd/m9_s203v2_sm8750.out env WAIT_FOR=none-xyz-s203v2 zsh results/nd/run_m9_s203v2.sh sm8750
[ -s results/nd/m9_s202_sm8750/day2/S202.jsonl ] || step "M9-S202b day 2" results/nd/m9_s202_sm8750_day2.out env WAIT_FOR=none-xyz-s202 zsh results/nd/run_m9_s202.sh sm8750 day2
step M9-S207b results/nd/m9_s207_sm8750.out env WAIT_FOR=none-xyz-s207 zsh results/nd/run_m9_s207.sh sm8750
step M9-S203v2d results/nd/m9_s203v2_1b_sm8750.out env S203V2_1B=1 WAIT_FOR=none-xyz-s203v2 zsh results/nd/run_m9_s203v2.sh sm8750
step M9-S197d results/nd/m9_s197c_sm8750.out env WAIT_FOR=none-xyz-s197c zsh results/nd/run_m9_s197c.sh sm8750
step M9-S198b results/nd/m9_s198_sm8750.r2.out env WAIT_FOR=none-xyz-s198 zsh results/nd/run_m9_s198.sh sm8750
step M9-S199 results/nd/m9_s199_sm8750.r2.out env WAIT_FOR=none-xyz-s199 zsh results/nd/run_m9_s199_sm8750.sh
say "done"
