#!/bin/zsh
# SM8750 queue v19 (G, 2026-11-25 06:43 laptop clock): v18 plus S's 05:37 safety net (Shubham: "if anything fails keep running, dont let the board
# sit idle"). Main chain: M9-S175 rerun r2 (running) -> M9-S178 -> M9-S179 -> retry pass -> M9-S160 -> M9-S161 -> M9-S184 (last, S's 04:40).
# No set -e: a failing driver never stops the chain. Retry pass (once): for M9-S178 and M9-S179, every arm jsonl with fewer than 100 rows is
# renamed with all its files to <arm>.partial.<HHMM>.* (nothing deleted; a driver skips any non-empty jsonl as done), then the driver runs again.
# A 600-s pause before each driver keeps the 10-min gap. Waits for pid $1 (the r2 driver). Replaces queue v18 (same steps, no retry pass).
#   nohup caffeinate -dimsu zsh results/nd/chain_g_sm8750_queue_v19.sh <pid> > results/nd/chain_g_sm8750_queue_v19.out 2>&1 < /dev/null &
cd "${0:A:h}/../.."
P=${1:?pid}; E=(env ANDROID_SERIAL=1d9c8f40 WAIT_FOR=none-xyz COOL_C_SM8750=42.0)
say() { echo "$(date '+%F %T') queue v19: $*"; }
s178() { $E Q8_GGUF=$HOME/fieldmind-build/gguf/Llama-3.2-3B-Instruct-Q8_0-pure.gguf zsh results/nd/run_m9_s178.sh sm8750 >> results/nd/m9_s178_sm8750.out 2>&1 < /dev/null; say "M9-S178 driver rc=$?"; }
s179() { $E zsh results/nd/run_m9_s179.sh sm8750 >> results/nd/m9_s179_sm8750.out 2>&1 < /dev/null; say "M9-S179 driver rc=$?"; }
heal() {   # rename incomplete arms (< 100 rows) under $1 so the driver reruns them; nothing deleted
  local t=$(date +%H%M) f d a n x b
  for f in ${(f)"$(find $1 -name '*.jsonl' ! -name '*.partial.*' 2>/dev/null)"}; do
    n=$(wc -l < $f | tr -d ' '); (( n >= 100 )) && continue
    d=${f:h}; a=${f:t:r}
    for x in $d/$a.*(N); do [[ $x == *.partial.* ]] && continue; b=${x:t}; mv "$x" "$d/$a.partial.$t.${b#$a.}"; done
    say "heal: $f had $n rows; renamed $a.* to $a.partial.$t.*"
  done; }
say "start; waiting for pid $P"
while kill -0 $P 2>/dev/null; do sleep 60; done
sleep 600; say "M9-S178 (sm8750)"; s178
sleep 600; say "M9-S179 (sm8750)"; s179
say "retry pass"; heal results/nd/m9_s178_sm8750; sleep 600; say "M9-S178 retry"; s178
heal results/nd/m9_s179_sm8750; sleep 600; say "M9-S179 retry"; s179
sleep 600; say "M9-S160"; $E zsh results/nd/run_m9_s160.sh >> results/nd/m9_s160.out 2>&1 < /dev/null; say "M9-S160 rc=$?"
sleep 600; say "M9-S161"; $E zsh results/nd/run_m9_s161.sh >> results/nd/m9_s161.out 2>&1 < /dev/null; say "M9-S161 rc=$?"
sleep 600; say "M9-S184 (sm8750)"; $E zsh results/nd/run_m9_s183.sh sm8750 >> results/nd/m9_s184_sm8750.out 2>&1 < /dev/null; say "M9-S184 rc=$?"
say "done"
