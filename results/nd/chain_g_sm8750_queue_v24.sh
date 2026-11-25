#!/bin/zsh
# SM8750 queue v24 (G, 2026-11-26 00:5x laptop clock). Takes over from v23 at the M9-S178 r2 boundary, per S's handoff of 25 Nov
# (QUEUE_HANDOFF_2026-11-25.md): S184 moves ahead of S160 / S161; only incomplete essential retries. Order: wait for the running
# M9-S178 r2 driver (pid given as $1) -> M9-S178 r2 retry ONLY if an arm is short (heal renamed something) -> M9-S184 -> M9-S160 -> M9-S161.
# Dropped from v23: the M9-S179 retry (no M9-S179 arm is short, checked 00:5x). S187 is NOT here: it needs S's S186 summary locally,
# which this script does not pull; G inserts it by hand at a run boundary if it arrives. 600 s before each driver. Deletes nothing.
#   nohup caffeinate -dimsu zsh results/nd/chain_g_sm8750_queue_v24.sh <pid> > results/nd/chain_g_sm8750_queue_v24.out 2>&1 < /dev/null &
cd "${0:A:h}/../.."
E=(env ANDROID_SERIAL=1d9c8f40 WAIT_FOR=none-xyz COOL_C_SM8750=42.0)
say() { echo "$(date '+%F %T') queue v24: $*"; }
healed=0
heal() {   # rename incomplete arms (< 100 rows) under $1 so the driver reruns them; nothing deleted
  local t=$(date +%H%M) f d a n x b
  for f in ${(f)"$(find $1 -name '*.jsonl' ! -name '*.partial.*' ! -name '*.temps.jsonl' 2>/dev/null)"}; do
    n=$(wc -l < $f | tr -d ' '); (( n >= 100 )) && continue
    d=${f:h}; a=${f:t:r}
    for x in $d/$a.*(N); do [[ $x == *.partial.* ]] && continue; b=${x:t}; mv "$x" "$d/$a.partial.$t.${b#$a.}"; done
    say "heal: $f had $n rows; renamed $a.* to $a.partial.$t.*"; healed=1
  done; }
say "start; waiting for pid $1 (M9-S178 r2 driver)"
while kill -0 $1 2>/dev/null; do sleep 30; done; say "M9-S178 r2 driver ended: $(tail -1 results/nd/m9_s178_sm8750_r2.out | cut -c1-200)"
heal results/nd/m9_s178_sm8750_r2
if (( healed )); then sleep 600; say "M9-S178 r2 retry"; $E M9_S178_OUT=results/nd/m9_s178_sm8750_r2 Q8_GGUF=$HOME/fieldmind-build/gguf/Llama-3.2-3B-Instruct-Q8_0-pure.gguf zsh results/nd/run_m9_s178.sh sm8750 >> results/nd/m9_s178_sm8750_r2.out 2>&1 < /dev/null; say "M9-S178 r2 retry rc=$?"
else say "M9-S178 r2: no short arm; no retry"; fi
sleep 600; say "M9-S184 (sm8750)"; $E zsh results/nd/run_m9_s183.sh sm8750 >> results/nd/m9_s184_sm8750.out 2>&1 < /dev/null; say "M9-S184 rc=$?"
sleep 600; say "M9-S160"; $E zsh results/nd/run_m9_s160.sh >> results/nd/m9_s160.out 2>&1 < /dev/null; say "M9-S160 rc=$?"
sleep 600; say "M9-S161"; $E zsh results/nd/run_m9_s161.sh >> results/nd/m9_s161.out 2>&1 < /dev/null; say "M9-S161 rc=$?"
say "done"
