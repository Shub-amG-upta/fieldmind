#!/bin/zsh
# Amendment M9-S52 (#26, length part): Qualcomm Genie (the M9-S8 bundle) on M9-S38's prompts cut to 50-1,900 tokens,
# passes GA (order A) and GB (reversed), 330 calls each, SM8650. Waits for M9-S49 and M9-S55 (order changed before any run) and any board process. Never deletes.
#   nohup caffeinate -dimsu zsh results/nd/run_m9_s52.sh > results/nd/m9_s52.out 2>&1 < /dev/null &
set -u
cd "${0:A:h}/../.."
export ANDROID_SERIAL=ab8f6592; COOL=35.1
OUT=results/nd/m9_genielen_sm8650; mkdir -p $OUT; LOG=$OUT/m9.log
PY=(env -u PYTHONPATH .venv/bin/python); REQ=reports/data/nd_genie_length_requests.json
REQ_SHA=99b3e14470b04e447ef3df4ad2b3ad4e57558891e3abc921c8a8d103fb802f88
CFG_SHA=351760d607dcc999f87f2343da208bf8a15ca30ebf2cb25b7d256fbf065deacb
DEADLINE=$(date -j -f '%Y-%m-%d %H:%M:%S' '2026-11-20 12:00:00' +%s)
say() { echo "$(date '+%F %T') $*" | tee -a $LOG; }
temp() { "${PY[@]}" -m bench.board temp < /dev/null 2>/dev/null | .venv/bin/python -c 'import json,sys; print(json.load(sys.stdin)["cpu_max_c"])'; }
cool() { local c; while true; do c=$(temp); now=$(date +%s); [[ -n $c && $c != None ]] && [ $((now-$1)) -ge 600 ] && awk "BEGIN{exit !($c <= $COOL)}" && break; sleep 30; done; say "cooled to $c C"; }
say "M9-S52 driver start; waiting for the earlier SM8650 drivers and any board process"
grep -q '^## Amendment M9-S52' reports/nd/m9_cause_prereg.md || { say "M9-S52 not in the pre-registration; stop"; exit 1; }
[[ $(shasum -a 256 $REQ | cut -d' ' -f1) == $REQ_SHA ]] || { say "request file sha256 differs; stop"; exit 1; }
while pgrep -f "run_m9_s4[4-9].sh|run_m9_s55.sh" > /dev/null; do sleep 60; done
[[ "$(adb get-state 2>/dev/null)" == device ]] || { say "SM8650 not connected; stop"; exit 1; }
soc=$(adb shell getprop ro.soc.model < /dev/null | tr -d '\r'); [[ $soc == SM8650* ]] || { say "board is $soc; stop"; exit 1; }
while [[ -n "$(adb shell pidof llama-server test-backend-ops genie-t2t-run < /dev/null 2>/dev/null | tr -d '\r')" ]]; do say "a board process is running; waiting"; sleep 60; done
b=$(adb shell sha256sum /data/local/tmp/genie_bundle/genie_config_nd_cap60.json < /dev/null | cut -d' ' -f1)
[[ $b == $CFG_SHA ]] || { say "Genie config sha256 differs ($b); stop"; exit 1; }
say "request file and Genie config checked by sha256"
last=$(( $(date +%s) - 600 ))
for pass in GA GB; do
  out=$OUT/$pass.jsonl; [ -s $out ] && [ $(wc -l < $out) -ge 330 ] && { say "$pass done before, skipped"; continue; }
  [ $(date +%s) -lt $DEADLINE ] || { say "deadline: $pass not run"; break; }
  cool $last
  "${PY[@]}" -m bench.board temp < /dev/null > $OUT/$pass.before.json 2>/dev/null
  say "$pass start, temp $(temp)"
  "${PY[@]}" -m bench.nd_genie run $REQ --order ${pass#G} --session $pass --reps 5 --out $out < /dev/null >> $LOG 2>&1
  "${PY[@]}" -m bench.board temp < /dev/null > $OUT/$pass.after.json 2>/dev/null
  last=$(date +%s); say "$pass end: rows $(wc -l < $out | tr -d ' '), temp $(temp)"
done
"${PY[@]}" -m bench.nd_genie analyse-lengths $OUT/GA.jsonl $OUT/GB.jsonl > $OUT/result.json 2>&1
say "M9-S52 done: $(.venv/bin/python -c 'import json; print(json.load(open("'$OUT'/result.json"))["reading"])' 2>/dev/null)"
