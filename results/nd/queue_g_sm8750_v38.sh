#!/bin/zsh
# SM8750 queue v38 (G, 2026-11-28 11:1x laptop clock). v37 reached S202b day 2 at 11:10 after M9-S203v2b recorded "not run: prompt fails
# the dev check"; day 2 cannot start before ~19:52 (>= 12 h after day 1), so v37 would idle the board ~8.7 h. v38 = v37's remaining
# steps, unchanged commands, with the two time-independent steps moved ahead of day 2 (day 2's driver keeps its own >= 12 h and
# cool-start gates, so its conditions do not change):  M9-S207b -> M9-S197d -> M9-S202b day 2 -> M9-S203v2d -> M9-S198b -> M9-S199.
#   F16_SRC=<path> Q4_SRC=<path> EIGHTB_SRC=<path> nohup caffeinate -dimsu zsh results/nd/queue_g_sm8750_v38.sh > results/nd/queue_g_sm8750_v38.out 2>&1 < /dev/null &
set -u
cd "${0:A:h}/../.."
export ANDROID_SERIAL=1d9c8f40
LOG=results/nd/queue_g_sm8750_v38.log; say() { echo "$(date '+%F %T') v38: $*" | tee -a $LOG; }
step() { local name=$1 out=$2; shift 2; say "$name"; "$@" > $out 2>&1 < /dev/null; say "$name rc=$?: $(tail -1 $out | cut -c1-200)"; }
say "start"
while pgrep -f "queue_g_sm8750_v3[7].sh|run_m9_s20[2].sh sm8750" > /dev/null; do sleep 30; done
step M9-S207b results/nd/m9_s207_sm8750.out env WAIT_FOR=none-xyz-s207 zsh results/nd/run_m9_s207.sh sm8750
step M9-S197d results/nd/m9_s197c_sm8750.out env WAIT_FOR=none-xyz-s197c zsh results/nd/run_m9_s197c.sh sm8750
[ -s results/nd/m9_s202_sm8750/day2/S202.jsonl ] || step "M9-S202b day 2" results/nd/m9_s202_sm8750_day2.r2.out env WAIT_FOR=none-xyz-s202 zsh results/nd/run_m9_s202.sh sm8750 day2
step M9-S203v2d results/nd/m9_s203v2_1b_sm8750.out env S203V2_1B=1 WAIT_FOR=none-xyz-s203v2 zsh results/nd/run_m9_s203v2.sh sm8750
step M9-S198b results/nd/m9_s198_sm8750.r2.out env WAIT_FOR=none-xyz-s198 zsh results/nd/run_m9_s198.sh sm8750
step M9-S199 results/nd/m9_s199_sm8750.r2.out env WAIT_FOR=none-xyz-s199 zsh results/nd/run_m9_s199_sm8750.sh
say "done"
