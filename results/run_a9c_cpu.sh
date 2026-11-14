#!/bin/zsh
# Amendment A9c (reports/reading_test_prereg.md): the A9 one-word test on the SM8650's CPU lane, to see whether the
# larger remaining 4-bit shift on the NPU comes from the NPU path. Llama 3B q4 then q8, per_case_ci, the first 150 TEP
# requests. Waits for #12 to finish (its RUNLOG line "#12 driver done"); #6c's driver waits for this one.
#   nohup caffeinate -dimsu zsh results/run_a9c_cpu.sh > results/echo/a9c.out 2>&1 < /dev/null &
set -u
cd "${0:A:h}/.."
export ANDROID_SERIAL=${BOARD_SERIAL:-ab8f6592}
VPY=$PWD/.venv/bin/python; PY=(env -u PYTHONPATH $VPY)
LOG=results/echo/RUNLOG_a9c.txt; E=results/echo; TEP=reports/data/reading_requests_tep.json
say() { echo "$(date '+%F %T') $*" | tee -a $LOG; }
temp() { "${PY[@]}" -m bench.board temp < /dev/null 2>/dev/null | $VPY -c 'import json,sys; print(json.load(sys.stdin)["cpu_max_c"])'; }
cool() { local c; while true; do c=$(temp); now=$(date +%s); [[ -n $c && $c != None ]] && [ $((now-$1)) -ge 600 ] && awk "BEGIN{exit !($c <= 35.1)}" && break; sleep 30; done; say "cooled to $c C"; }
say "A9c driver start (waits for #12)"
grep -q '^### A9c' reports/reading_test_prereg.md || { say "A9c not in the pre-registration; stop"; exit 1; }
until grep -q "#12 driver done" results/echo/RUNLOG_12.txt 2>/dev/null; do sleep 30; done
while [[ -n "$(adb shell pidof llama-server < /dev/null 2>/dev/null | tr -d '\r')" ]]; do sleep 20; done
last=$(( $(date +%s) - 600 ))
for spec in "Llama-3.2-3B-Instruct-Q4_0-pure-embq8.gguf|cpu8650_q4_0" "Llama-3.2-3B-Instruct-Q8_0-pure.gguf|cpu8650_q8_0"; do
  model=${spec%%|*}; label=${spec#*|}; out=$E/reading_per_case_ci_${label}_tep.jsonl
  cool $last
  "${PY[@]}" -m bench.board stop < /dev/null > /dev/null
  "${PY[@]}" -m bench.board start cpu $model < /dev/null > $E/lane_a9c_$label.txt 2>&1 || { say "$label: start failed; stop"; exit 1; }
  ok=0; for i in {1..150}; do curl -s -m 2 http://127.0.0.1:8081/health | grep -q ok && { ok=1; break; }; sleep 2; done
  [ $ok = 1 ] || { say "$label: CPU lane not healthy; stop"; exit 1; }
  say "$label start (CPU lane), temp $(temp)"
  "${PY[@]}" bench/reading_test.py run per_case $TEP --form per_case_ci --url http://127.0.0.1:8081 --lane cpu \
      --model $model --label $label --out $out --limit 150 < /dev/null >> $LOG 2>&1
  last=$(date +%s); say "$label end rc=$?, rows $(wc -l < $out), failed $(grep -vc '"status": "ok"' $out), temp $(temp)"
done
"${PY[@]}" -m bench.board stop < /dev/null > /dev/null
say "A9c driver done (not scored)"
