#!/bin/zsh
# SM8750 queue v18 (G, 2026-11-25 04:44 laptop clock), S's 04:31 / 04:40 rows: M9-S175 rerun r2 (running) -> M9-S178 -> M9-S179 -> M9-S160 -> M9-S161
# -> M9-S184 (ndguard end to end, last, Shubham: "put it at end"). M9-S181 / S182 are not in it yet (drivers to write; cooling and board-space
# questions to S). Replaces queue v17 (its remaining steps were M9-S178 -> M9-S179 -> M9-S160 -> M9-S161); the r2 driver left running.
# A 600-s pause before each driver keeps the 10-min gap between runs. Waits for pid $1 (the r2 driver).
#   nohup caffeinate -dimsu zsh results/nd/chain_g_sm8750_queue_v18.sh <pid> > results/nd/chain_g_sm8750_queue_v18.out 2>&1 < /dev/null &
cd "${0:A:h}/../.."
P=${1:?pid}; E=(env ANDROID_SERIAL=1d9c8f40 WAIT_FOR=none-xyz COOL_C_SM8750=42.0)
say() { echo "$(date '+%F %T') queue v18: $*"; }
say "start; waiting for pid $P"
while kill -0 $P 2>/dev/null; do sleep 60; done
sleep 600; say "M9-S178 (sm8750)"; $E Q8_GGUF=$HOME/fieldmind-build/gguf/Llama-3.2-3B-Instruct-Q8_0-pure.gguf zsh results/nd/run_m9_s178.sh sm8750 >> results/nd/m9_s178_sm8750.out 2>&1 < /dev/null
sleep 600; say "M9-S179 (sm8750)"; $E zsh results/nd/run_m9_s179.sh sm8750 >> results/nd/m9_s179_sm8750.out 2>&1 < /dev/null
sleep 600; say "M9-S160"; $E zsh results/nd/run_m9_s160.sh >> results/nd/m9_s160.out 2>&1 < /dev/null
sleep 600; say "M9-S161"; $E zsh results/nd/run_m9_s161.sh >> results/nd/m9_s161.out 2>&1 < /dev/null
sleep 600; say "M9-S184 (sm8750)"; $E zsh results/nd/run_m9_s183.sh sm8750 >> results/nd/m9_s184_sm8750.out 2>&1 < /dev/null
say "done"
