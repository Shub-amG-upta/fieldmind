#!/bin/zsh
# SM8750 queue v39 (G, 2026-11-28 13:5x laptop clock). v38 ran S207b (complete) and S197d ("not run: heater unsafe", 104.2 C in step 0), then sat in
# S202b day 2's >= 12 h wait (~19:52). v39 = v38's remaining steps, unchanged commands, with M9-S203v2d moved ahead of day 2
# (day 2's driver keeps its own >= 12 h and cool-start gates):  M9-S203v2d -> M9-S202b day 2 -> M9-S198b -> M9-S199.
#   F16_SRC=<path> Q4_SRC=<path> EIGHTB_SRC=<path> nohup caffeinate -dimsu zsh results/nd/queue_g_sm8750_v39.sh > results/nd/queue_g_sm8750_v39.out 2>&1 < /dev/null &
set -u
cd "${0:A:h}/../.."
export ANDROID_SERIAL=1d9c8f40
LOG=results/nd/queue_g_sm8750_v39.log; say() { echo "$(date '+%F %T') v39: $*" | tee -a $LOG; }
step() { local name=$1 out=$2; shift 2; say "$name"; "$@" > $out 2>&1 < /dev/null; say "$name rc=$?: $(tail -1 $out | cut -c1-200)"; }
say "start"
while pgrep -f "queue_g_sm8750_v3[8].sh|run_m9_s20[2].sh sm8750" > /dev/null; do sleep 30; done
step M9-S203v2d results/nd/m9_s203v2_1b_sm8750.out env S203V2_1B=1 WAIT_FOR=none-xyz-s203v2 zsh results/nd/run_m9_s203v2.sh sm8750
[ -s results/nd/m9_s202_sm8750/day2/S202.jsonl ] || step "M9-S202b day 2" results/nd/m9_s202_sm8750_day2.r3.out env WAIT_FOR=none-xyz-s202 zsh results/nd/run_m9_s202.sh sm8750 day2
step M9-S198b results/nd/m9_s198_sm8750.r2.out env WAIT_FOR=none-xyz-s198 zsh results/nd/run_m9_s198.sh sm8750
step M9-S199 results/nd/m9_s199_sm8750.r2.out env WAIT_FOR=none-xyz-s199 zsh results/nd/run_m9_s199_sm8750.sh
say "done"
