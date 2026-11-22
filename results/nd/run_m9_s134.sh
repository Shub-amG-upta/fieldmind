#!/bin/zsh
# Amendment M9-S134 (reports/nd/m9_cause_prereg.md): M9-S131 on the SM8750 (G runs): CPU load at the DEFAULT threads (6). M9-S87's design and driver
# (arms Q_a quiet, L_a load, L_b load, Q_b quiet; load = a second llama-server on the CPU lane answering a continuous loop),
# with the NPU lane at the default (4 HVX threads). Primary measure: odd calls by reply text (bench.nd_s131). NOTE: the trap
# below stops every board server on INT / TERM (as M9-S87's); stop this driver only between arms. Deletes nothing.
#   ANDROID_SERIAL=<serial> nohup caffeinate -dimsu zsh results/nd/run_m9_s134.sh > results/nd/m9_s134_sm8750.out 2>&1 < /dev/null &
set -u
cd "${0:A:h}/../.."
[[ -n ${ANDROID_SERIAL:-} ]] || { echo "set ANDROID_SERIAL to the SM8750's serial"; exit 1; }; export ANDROID_SERIAL; COOL=36.0
OUT=results/nd/m9_s134_sm8750; mkdir -p $OUT; LOG=$OUT/m9.log
PY=(env -u PYTHONPATH .venv/bin/python); REQ=reports/data/nd_m9_first20.json; MODEL=Llama-3.2-3B-Instruct-Q4_0-pure-embq8.gguf
NPU=http://127.0.0.1:8080; CPU=http://127.0.0.1:8081
WAIT_FOR=${WAIT_FOR:-"none-xyz"}
say() { echo "$(date '+%F %T') $*" | tee -a $LOG; }
temp() { "${PY[@]}" -m bench.board temp < /dev/null 2>/dev/null | .venv/bin/python -c 'import json,sys; print(json.load(sys.stdin)["cpu_max_c"])'; }
cool() { local c; while true; do c=$(temp); now=$(date +%s); [[ -n $c && $c != None ]] && [ $((now-$1)) -ge 600 ] && awk "BEGIN{exit !($c <= $COOL)}" && break; sleep 30; done; say "cooled to $c C"; }
healthy() { local ok=0; for i in {1..150}; do curl -s -m 2 $1/health | grep -q ok && { ok=1; break; }; sleep 2; done; [ $ok = 1 ]; }
stop_all() { [[ -n ${LP:-} ]] && kill $LP 2>/dev/null; LP=""; "${PY[@]}" -m bench.board stop < /dev/null > /dev/null 2>&1; }
trap 'stop_all; exit' INT TERM
say "M9-S134 driver start; waiting for: $WAIT_FOR"
grep -q '^## Amendments M9-S132, M9-S133, M9-S134' reports/nd/m9_cause_prereg.md || { say "M9-S134 not in the pre-registration; stop"; exit 1; }
while pgrep -f "$WAIT_FOR" > /dev/null; do sleep 60; done
[[ "$(adb get-state 2>/dev/null)" == device ]] || { say "SM8750 not connected; stop"; exit 1; }
soc=$(adb shell getprop ro.soc.model < /dev/null | tr -d '\r'); [[ $soc == SM8750* ]] || { say "board is $soc; stop"; exit 1; }
while [[ -n "$(adb shell pidof llama-server test-backend-ops genie-t2t-run < /dev/null 2>/dev/null | tr -d '\r')" ]]; do say "a board process is running; waiting"; sleep 60; done
last=$(( $(date +%s) - 600 )); LP=""
for spec in "Q_a quiet" "L_a load" "L_b load" "Q_b quiet"; do
  arm=${spec%% *}; mode=${spec#* }; out=$OUT/$arm.jsonl
  [ -s $OUT/$arm.analysis.json ] && { say "arm $arm: already done, skipped (resume)"; continue; }
  h=$(date +%H%M); while [ $h -ge 2020 ] && [ $h -lt 2100 ]; do sleep 60; h=$(date +%H%M); done   # board midnight window
  cool $last; "${PY[@]}" -m bench.board temp < /dev/null > $OUT/$arm.before.json 2>/dev/null
  ND_LANE_ENV="" "${PY[@]}" -m bench.board start npu $MODEL < /dev/null > $OUT/$arm.start.txt 2>&1 || { say "$arm: NPU start failed; stop"; stop_all; exit 1; }
  healthy $NPU || { say "$arm: NPU lane not healthy; stop"; stop_all; exit 1; }
  if [[ $mode == load ]]; then
    "${PY[@]}" -m bench.board start cpu $MODEL < /dev/null > $OUT/$arm.cpu_start.txt 2>&1 || { say "$arm: CPU lane start failed; stop"; stop_all; exit 1; }
    healthy $CPU || { say "$arm: CPU lane not healthy; stop"; stop_all; exit 1; }
    "${PY[@]}" -m bench.nd_probs run $REQ --url $CPU --lane cpu --model $MODEL --build 99b95488c --session ${arm}_load --reps 1000 --out $OUT/$arm.load.jsonl < /dev/null > $OUT/$arm.load_client.txt 2>&1 &
    LP=$!
    sleep 20; n0=$( [ -s $OUT/$arm.load.jsonl ] && wc -l < $OUT/$arm.load.jsonl | tr -d ' ' || echo 0)
    kill -0 $LP 2>/dev/null || { say "$arm: load client died before the arm; stop"; stop_all; exit 1; }
    say "$arm: load running (CPU lane up, load client pid $LP, $n0 load calls so far)"
  fi
  say "arm $arm ($mode) start, temp $(temp)"
  "${PY[@]}" -m bench.nd_probs run $REQ --url $NPU --lane npu --model $MODEL --build 99b95488c --session $arm --reps 15 --out $out < /dev/null > $OUT/$arm.client.txt 2>&1
  nl=0; if [[ $mode == load ]]; then nl=$(wc -l < $OUT/$arm.load.jsonl | tr -d ' '); kill $LP 2>/dev/null; LP=""; "${PY[@]}" -m bench.board log cpu < /dev/null > $OUT/$arm.cpu_lane.log 2>&1; fi
  "${PY[@]}" -m bench.board temp < /dev/null > $OUT/$arm.after.json 2>/dev/null
  "${PY[@]}" -m bench.board log npu < /dev/null > $OUT/$arm.lane.log 2>&1
  stop_all; last=$(date +%s)
  "${PY[@]}" -m bench.nd_probs analyse $out > $OUT/$arm.analysis.json 2>&1
  hw=$(grep -o "hwinfo: threads [0-9]*, hvx [0-9]*" $OUT/$arm.lane.log | head -1)
  s=$("${PY[@]}" -c "
import json,sys,statistics; sys.path.insert(0,'.')
from bench.nd_tune import odd_calls
rows=[json.loads(l) for l in open('$out')]
o=odd_calls(rows)
print('odd', o['odd'], 'of', o['calls'], 'failed', sum(r['status']!='ok' for r in rows), 'median_s', round(statistics.median(r['latency_ms'] for r in rows)/1000,2))")
  say "$arm done ($mode): $hw; load calls during the arm $nl; $s"
done
"${PY[@]}" -m bench.nd_s131 read Q=$OUT/Q_a.jsonl,$OUT/Q_b.jsonl L=$OUT/L_a.jsonl,$OUT/L_b.jsonl > $OUT/reading.json 2>&1
say "M9-S134 done: $(tr -d '\n' < $OUT/reading.json | cut -c1-300)"
