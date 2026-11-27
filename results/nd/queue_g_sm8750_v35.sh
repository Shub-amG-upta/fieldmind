#!/bin/zsh
# G's SM8750 queue v35 (S, 27 Nov; Shubham: "queue things in gagan also his queue is very short"). Runs after v34 (S197b, S198b, S199) ends:
#   1. M9-S202b day 1   calibrate (300 calls, cool start)          ~1.5 h*   results/nd/run_m9_s202.sh sm8750 day1
#   2. M9-S203b         ALFWorld agent, 10 runs D/C               ~6-8 h*   results/nd/run_m9_s203.sh sm8750   (needs: zsh bench/setup_alfworld.sh once)
#   3. M9-S202b day 2   predict (>= 12 h after day 1; the driver waits)  ~1.5 h*   results/nd/run_m9_s202.sh sm8750 day2
# M9-S205b (the other S session's streaming study) can take the gap before day 2: day 2's driver waits for no model process on the board.
# Each step runs even if the one before stopped; nothing is deleted by this queue.
#   nohup caffeinate -dimsu zsh results/nd/queue_g_sm8750_v35.sh > results/nd/queue_g_sm8750_v35.out 2>&1 < /dev/null &
set -u
cd "${0:A:h}/../.."
say() { echo "$(date '+%F %T') queue v35: $*"; }
say "waiting for queue v34"
while pgrep -f "queue_g_sm8750_v3[4]" > /dev/null; do sleep 60; done
sleep 600
say "M9-S202b day 1"; zsh results/nd/run_m9_s202.sh sm8750 day1 > results/nd/m9_s202_sm8750_day1.out 2>&1 < /dev/null; say "rc=$?: $(tail -1 results/nd/m9_s202_sm8750_day1.out | cut -c1-200)"
say "M9-S203b"; zsh results/nd/run_m9_s203.sh sm8750 > results/nd/m9_s203_sm8750.out 2>&1 < /dev/null; say "rc=$?: $(tail -1 results/nd/m9_s203_sm8750.out | cut -c1-200)"
say "M9-S202b day 2"; zsh results/nd/run_m9_s202.sh sm8750 day2 > results/nd/m9_s202_sm8750_day2.out 2>&1 < /dev/null; say "rc=$?: $(tail -1 results/nd/m9_s202_sm8750_day2.out | cut -c1-200)"
say "done"
