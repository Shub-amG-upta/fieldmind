#!/bin/zsh
# SM8750 queue v21 (G, 2026-11-25 15:56 laptop clock; Gagan: "if current is important let it run otherwise pause it" for the new tests M9-G1 / G2).
# v20 failed: board free 475 MB < 500 MB, so M9-S179 (qw05) and M9-S185 refused and the filler M9-S160 ran (G_b, G_c done); G removed
# Qwen3-1.7B-Q8_0-pure.gguf from the board at 15:55 (Gagan's OK; sha256 laptop = board = CANDIDATES) -> 2,541 MB free.
# Order: M9-S179 (qw05) -> M9-G1 (Genie two processes; runs only once results/nd/run_m9_g1.sh exists, else retried after M9-S185) -> M9-S185
# -> retry pass -> M9-S160 -> M9-S161 -> M9-S184. Holds until 16:04:00 (10 min after the last board call, ~15:53:52). 600 s before each driver.
#   nohup caffeinate -dimsu zsh results/nd/chain_g_sm8750_queue_v21.sh > results/nd/chain_g_sm8750_queue_v21.out 2>&1 < /dev/null &
cd "${0:A:h}/../.."
E=(env ANDROID_SERIAL=1d9c8f40 WAIT_FOR=none-xyz COOL_C_SM8750=42.0)
say() { echo "$(date '+%F %T') queue v21: $*"; }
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
say "start"
until [[ $(date +%H%M%S) > 160400 ]]; do sleep 10; done
say "M9-S179 (sm8750, qw05)"; s179
g1d=0; g1() { [ -s results/nd/run_m9_g1.sh ] || return 1; say "M9-G1 (Genie two processes)"; $E zsh results/nd/run_m9_g1.sh >> results/nd/m9_g1_sm8750.out 2>&1 < /dev/null; say "M9-G1 rc=$?"; g1d=1; }
sleep 600; g1 || say "M9-G1: driver not there yet; after M9-S185"
sleep 600; say "M9-S185 (sm8750)"; $E zsh results/nd/run_m9_s185.sh >> results/nd/m9_s185_sm8750.out 2>&1 < /dev/null; say "M9-S185 rc=$?"
(( g1d )) || { sleep 600; g1 || say "M9-G1: still no driver"; }
say "retry pass"; heal results/nd/m9_s179_sm8750; sleep 600; say "M9-S179 retry"; s179
sleep 600; say "M9-S160"; $E zsh results/nd/run_m9_s160.sh >> results/nd/m9_s160.out 2>&1 < /dev/null; say "M9-S160 rc=$?"
sleep 600; say "M9-S161"; $E zsh results/nd/run_m9_s161.sh >> results/nd/m9_s161.out 2>&1 < /dev/null; say "M9-S161 rc=$?"
sleep 600; say "M9-S184 (sm8750)"; $E zsh results/nd/run_m9_s183.sh sm8750 >> results/nd/m9_s184_sm8750.out 2>&1 < /dev/null; say "M9-S184 rc=$?"
say "done"
