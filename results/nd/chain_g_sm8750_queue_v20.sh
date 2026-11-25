#!/bin/zsh
# SM8750 queue v20 (G, 2026-11-25 14:45 laptop clock). M9-S179 ended 13:51 with model qw05 skipped (its Q4_0 file was not on the board; G pushed it at
# 14:45, sha256 checked); M9-S160 (filler) was stopped inside arm G_b (kept as G_b.void_stopped_1444.*) for S's 13:35 / 14:36 rows.
# Order: M9-S179 again (skips finished arms, runs qw05) -> M9-S185 (F16 hot / cool) -> retry pass (M9-S179) -> M9-S160 -> M9-S161 -> M9-S184 (last).
# No set -e; 600 s before each driver (the first: 10 min after the last board call, 14:44:35). Same heal() as v19.
#   nohup caffeinate -dimsu zsh results/nd/chain_g_sm8750_queue_v20.sh > results/nd/chain_g_sm8750_queue_v20.out 2>&1 < /dev/null &
cd "${0:A:h}/../.."
E=(env ANDROID_SERIAL=1d9c8f40 WAIT_FOR=none-xyz COOL_C_SM8750=42.0)
say() { echo "$(date '+%F %T') queue v20: $*"; }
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
until [[ $(date +%H%M%S) > 145440 ]]; do sleep 10; done
say "M9-S179 (sm8750, qw05)"; s179
sleep 600; say "M9-S185 (sm8750)"; $E zsh results/nd/run_m9_s185.sh >> results/nd/m9_s185_sm8750.out 2>&1 < /dev/null; say "M9-S185 rc=$?"
say "retry pass"; heal results/nd/m9_s179_sm8750; sleep 600; say "M9-S179 retry"; s179
sleep 600; say "M9-S160"; $E zsh results/nd/run_m9_s160.sh >> results/nd/m9_s160.out 2>&1 < /dev/null; say "M9-S160 rc=$?"
sleep 600; say "M9-S161"; $E zsh results/nd/run_m9_s161.sh >> results/nd/m9_s161.out 2>&1 < /dev/null; say "M9-S161 rc=$?"
sleep 600; say "M9-S184 (sm8750)"; $E zsh results/nd/run_m9_s183.sh sm8750 >> results/nd/m9_s184_sm8750.out 2>&1 < /dev/null; say "M9-S184 rc=$?"
say "done"
