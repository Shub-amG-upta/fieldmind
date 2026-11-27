#!/bin/zsh
# G's SM8750 queue v34 (S, 27 Nov; Shubham: "queue evrything and send the queue to gagan"). Runs after v33 (M9-S196) ends:
#   1. M9-S197b  H2, heat with rest time held equal   (~2.5 h*)  results/nd/run_m9_s197.sh sm8750
#   2. M9-S198b  8B, hot back to back, default vs cap  (~3.5 h*)  results/nd/run_m9_s198.sh sm8750   (8B already on the board, or EIGHTB_SRC)
#   3. M9-S199   S194 on the 8 Elite (F16 vs Q4_0, 1B)  (~3 h*)    results/nd/run_m9_s199_sm8750.sh     (needs F16_SRC, Q4_SRC; see TASKS)
# Each step runs even if the one before stopped (each driver checks its own preconditions); nothing is deleted by this queue.
#   F16_SRC=<path> Q4_SRC=<path> [EIGHTB_SRC=<path>] nohup caffeinate -dimsu zsh results/nd/queue_g_sm8750_v34.sh > results/nd/queue_g_sm8750_v34.out 2>&1 < /dev/null &
set -u
cd "${0:A:h}/../.."
say() { echo "$(date '+%F %T') queue v34: $*"; }
say "waiting for queue v33 (M9-S196)"
while pgrep -f queue_g_sm8750_v33 > /dev/null; do sleep 60; done
say "M9-S197b"; zsh results/nd/run_m9_s197.sh sm8750 > results/nd/m9_s197_sm8750.out 2>&1 < /dev/null; say "M9-S197b rc=$?: $(tail -1 results/nd/m9_s197_sm8750.out | cut -c1-200)"
sleep 600
say "M9-S198b"; zsh results/nd/run_m9_s198.sh sm8750 > results/nd/m9_s198_sm8750.out 2>&1 < /dev/null; say "M9-S198b rc=$?: $(tail -1 results/nd/m9_s198_sm8750.out | cut -c1-200)"
sleep 600
say "M9-S199"; WAIT_FOR=none-xyz-s199 zsh results/nd/run_m9_s199_sm8750.sh > results/nd/m9_s199_sm8750.out 2>&1 < /dev/null; say "M9-S199 rc=$?: $(tail -1 results/nd/m9_s199_sm8750.out | cut -c1-200)"
say "done"
