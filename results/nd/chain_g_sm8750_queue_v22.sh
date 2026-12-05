#!/bin/zsh
# SM8750 queue v22 (G, 2026-11-25 16:44 laptop clock), S's 16:14 / 16:20 rows: M9-S179 (qw05, running) -> M9-G1 -> M9-S185 -> M9-S178 r2
# (rerun without the idle bev-decide session, M9_S178_OUT=results/nd/m9_s178_sm8750_r2) -> retry pass -> M9-S160 -> M9-S161 -> M9-S184.
# Before M9-S178 r2 the queue waits (up to 180 min) for >= 4000 MB free; G removes three finished M9-S179 files by hand (Gagan's OK).
# Replaces queue v21 (same steps without S178 r2); the M9-S179 driver left running. Waits for pid $1 (that driver). 600 s before each driver.
#   nohup caffeinate -dimsu zsh results/nd/chain_g_sm8750_queue_v22.sh <pid> > results/nd/chain_g_sm8750_queue_v22.out 2>&1 < /dev/null &
cd "${0:A:h}/../.."
E=(env ANDROID_SERIAL=1d9c8f40 WAIT_FOR=none-xyz COOL_C_SM8750=42.0)
say() { echo "$(date '+%F %T') queue v22: $*"; }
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
P=${1:?pid}
say "start; waiting for pid $P"
while kill -0 $P 2>/dev/null; do sleep 60; done
g1d=0; g1() { [ -s results/nd/run_m9_g1.sh ] || return 1; say "M9-G1 (Genie two processes)"; $E zsh results/nd/run_m9_g1.sh >> results/nd/m9_g1_sm8750.out 2>&1 < /dev/null; say "M9-G1 rc=$?"; g1d=1; }
sleep 600; g1 || say "M9-G1: driver not there"
sleep 600; say "M9-S185 (sm8750)"; $E zsh results/nd/run_m9_s185.sh >> results/nd/m9_s185_sm8750.out 2>&1 < /dev/null; say "M9-S185 rc=$?"
freemb() { adb -s 1d9c8f40 shell df -k /data < /dev/null | tail -1 | awk '{print int($4/1024)}'; }
say "M9-S178 r2 needs >= 4000 MB free on the board (G frees it by hand after M9-S185, Gagan's OK); waiting up to 180 min"
w=0; while (( $(freemb) < 4000 && w < 180 )); do sleep 60; (( w++ )); done; say "board free $(freemb) MB after $w min"
sleep 600; say "M9-S178 r2"; $E M9_S178_OUT=results/nd/m9_s178_sm8750_r2 Q8_GGUF=$HOME/fieldmind-build/gguf/Llama-3.2-3B-Instruct-Q8_0-pure.gguf zsh results/nd/run_m9_s178.sh sm8750 >> results/nd/m9_s178_sm8750_r2.out 2>&1 < /dev/null; say "M9-S178 r2 rc=$?"
say "retry pass"; heal results/nd/m9_s179_sm8750; sleep 600; say "M9-S179 retry"; s179
heal results/nd/m9_s178_sm8750_r2; sleep 600; say "M9-S178 r2 retry"; $E M9_S178_OUT=results/nd/m9_s178_sm8750_r2 Q8_GGUF=$HOME/fieldmind-build/gguf/Llama-3.2-3B-Instruct-Q8_0-pure.gguf zsh results/nd/run_m9_s178.sh sm8750 >> results/nd/m9_s178_sm8750_r2.out 2>&1 < /dev/null; say "M9-S178 r2 retry rc=$?"
sleep 600; say "M9-S160"; $E zsh results/nd/run_m9_s160.sh >> results/nd/m9_s160.out 2>&1 < /dev/null; say "M9-S160 rc=$?"
sleep 600; say "M9-S161"; $E zsh results/nd/run_m9_s161.sh >> results/nd/m9_s161.out 2>&1 < /dev/null; say "M9-S161 rc=$?"
sleep 600; say "M9-S184 (sm8750)"; $E zsh results/nd/run_m9_s183.sh sm8750 >> results/nd/m9_s184_sm8750.out 2>&1 < /dev/null; say "M9-S184 rc=$?"
say "done"
