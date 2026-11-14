#!/bin/zsh
# Amendment M9-S8 (task #8): Genie / QNN HTP repeatability on the SM8650. Waits for task #7's drivers and any
# llama-server to finish, then: pilot (2 prompts x 1, not read), G1 (20 x 5), cooling, G2 (20 x 5). Never deletes.
#   nohup caffeinate -dimsu zsh results/nd/run_m9_s8.sh > results/nd/m9_s8.out 2>&1 < /dev/null &
set -u
cd "${0:A:h}/../.."
export ANDROID_SERIAL=${ANDROID_SERIAL:-ab8f6592}
OUT=results/nd/m9_genie_sm8650; mkdir -p $OUT; LOG=$OUT/m9.log
PY=(env -u PYTHONPATH .venv/bin/python); REQ=reports/data/nd_m9_first20.json
say() { echo "$(date '+%F %T') $*" | tee -a $LOG; }
temp() { "${PY[@]}" -m bench.board temp < /dev/null 2>/dev/null | .venv/bin/python -c 'import json,sys; print(json.load(sys.stdin)["cpu_max_c"])'; }
cool() {   # the SM8650 rule: <= 35.1 C and >= 10 min since the last NPU work
  local t0=$(date +%s) c
  while true; do
    c=$(temp); now=$(date +%s)
    [[ -n $c && $c != None ]] && [ $((now-$1)) -ge 600 ] && awk "BEGIN{exit !($c <= 35.1)}" && break
    sleep 30
  done
  say "cooled to $c C"
}
say "M9-S8 driver start"
awk '/^## Amendment M9-S8/{f=1} f && /^\*\*Agreed:\*\* 20/{ok=1} END{exit !ok}' reports/nd/m9_cause_prereg.md || { say "M9-S8 not agreed yet; stop"; exit 1; }
while pgrep -f "run_m9_22.sh|run_m9_13_resume.sh" > /dev/null; do sleep 60; done
while [[ -n "$(adb shell pidof llama-server < /dev/null 2>/dev/null | tr -d '\r')" ]]; do say "a llama-server is running; waiting"; sleep 60; done
soc=$(adb shell getprop ro.soc.model < /dev/null | tr -d '\r'); [[ $soc == SM8650* ]] || { say "board is $soc; stop"; exit 1; }
for f in llama_v3_2_3b_instruct_part_1_of_3.bin llama_v3_2_3b_instruct_part_2_of_3.bin llama_v3_2_3b_instruct_part_3_of_3.bin genie-t2t-run libGenie.so genie_config_fieldmind.json; do
  say "sha256 $f $(adb shell sha256sum /data/local/tmp/genie_bundle/$f < /dev/null | cut -d' ' -f1)"
done
last=$(( $(date +%s) - 600 ))
[ -s $OUT/pilot.jsonl ] || { cool $last; say "pilot (not read)"; "${PY[@]}" -m bench.nd_genie run $REQ --session pilot --reps 1 --limit 2 --out $OUT/pilot.jsonl < /dev/null >> $LOG 2>&1; last=$(date +%s); }
for s in G1 G2; do
  n=$( [ -f $OUT/$s.jsonl ] && wc -l < $OUT/$s.jsonl || echo 0 )
  [ $n -ge 100 ] && { say "$s done before, skipped"; continue; }
  cool $last; say "$s start, temp $(temp)"
  "${PY[@]}" -m bench.nd_genie run $REQ --session $s --reps 5 --out $OUT/$s.jsonl < /dev/null >> $LOG 2>&1; rc=$?; last=$(date +%s)
  say "$s end rc=$rc rows $(wc -l < $OUT/$s.jsonl), temp $(temp)"
done
"${PY[@]}" -m bench.nd_genie analyse $OUT/G1.jsonl $OUT/G2.jsonl > $OUT/analysis.json 2>&1
say "M9-S8 done"
