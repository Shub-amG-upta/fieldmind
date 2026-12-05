#!/bin/zsh
# SM8750 queue v17 (G, 2026-11-25 01:52 laptop clock; adds M9-S179 sm8750 after M9-S178, S's 01:37 row; otherwise = v16), S's 2026-11-24 23:29 / 23:38 rows: M9-S177 (running) -> M9-S175 twin rerun r2
# (registered; the leftover-server guard is in, commit d853bc166) -> M9-S178 sm8750 -> M9-S160 -> M9-S161. Replaces queue v15
# (its remaining steps were M9-S160 -> M9-S161); M9-S177's driver left running. Waits for pid $1 (M9-S177's driver).
# A 600-s pause before each driver keeps the 10-min gap between runs (a fresh driver does not). M9-S178 pushes the Q8_0 file (3.4 GB) only if the board has room; otherwise its driver stops ("nothing deleted") and the queue moves on.
#   nohup caffeinate -dimsu zsh results/nd/chain_g_sm8750_queue_v16.sh <pid> > results/nd/chain_g_sm8750_queue_v16.out 2>&1 < /dev/null &
cd "${0:A:h}/../.."
P=${1:?pid}; E=(env ANDROID_SERIAL=1d9c8f40 WAIT_FOR=none-xyz COOL_C_SM8750=42.0)
say() { echo "$(date '+%F %T') queue v17: $*"; }
say "start; waiting for pid $P"
while kill -0 $P 2>/dev/null; do sleep 60; done
sleep 600; say "M9-S175 rerun r2"; $E M9_S175_OUT=results/nd/m9_s175_sm8750_r2 zsh results/nd/run_m9_s175.sh sm8750 >> results/nd/m9_s175_sm8750_r2.out 2>&1 < /dev/null
sleep 600; say "M9-S178 (sm8750)"; $E Q8_GGUF=$HOME/fieldmind-build/gguf/Llama-3.2-3B-Instruct-Q8_0-pure.gguf zsh results/nd/run_m9_s178.sh sm8750 >> results/nd/m9_s178_sm8750.out 2>&1 < /dev/null
sleep 600; say "M9-S179 (sm8750)"; $E zsh results/nd/run_m9_s179.sh sm8750 >> results/nd/m9_s179_sm8750.out 2>&1 < /dev/null
sleep 600; say "M9-S160"; $E zsh results/nd/run_m9_s160.sh >> results/nd/m9_s160.out 2>&1 < /dev/null
sleep 600; say "M9-S161"; $E zsh results/nd/run_m9_s161.sh >> results/nd/m9_s161.out 2>&1 < /dev/null
say "done"
