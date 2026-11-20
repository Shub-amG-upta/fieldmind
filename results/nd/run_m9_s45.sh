#!/bin/zsh
# Amendment M9-S45 (#25, reports/nd/m9_cause_prereg.md): M9-S38's prompt-length sweep at another board / thread count:
# S45a = SM8750 at 3 threads (G), S45b = SM8650 at 2 threads (S). 12 lengths 50-2,500 tokens, Llama 3.2 3B Q4_0, pinned,
# two passes (LA order A, LB reversed), a new server for each. Run from the nd-paper repo root. Never deletes anything.
#   nohup caffeinate -dimsu zsh results/nd/run_m9_s45.sh sm8650 2 > results/nd/m9_s45_sm8650.out 2>&1 < /dev/null &
set -u
cd "${0:A:h}/../.."
BOARD=${1:?usage: run_m9_s45.sh sm8650|sm8750 NHVX}; NT=${2:?usage: run_m9_s45.sh BOARD NHVX}
case $BOARD in
  sm8650) export ANDROID_SERIAL=ab8f6592; COOL=35.1; WAIT_FOR="run_m9_s42.sh|run_m9_s44.sh";;
  sm8750) export ANDROID_SERIAL=1d9c8f40; COOL=36.0; WAIT_FOR="run_m9_42.sh|run_m9_43.sh|run_m9_s44.sh";;
  *) echo "unknown board $BOARD"; exit 1;;
esac
OUT=results/nd/length_${BOARD}_t$NT; mkdir -p $OUT; LOG=$OUT/run.log
PY=(env -u PYTHONPATH .venv/bin/python); REQ=reports/data/nd_length_sources.json; MODEL=Llama-3.2-3B-Instruct-Q4_0-pure-embq8.gguf
ENVS="GGML_HEXAGON_NHVX=$NT"; URL=http://127.0.0.1:8080
say() { echo "$(date '+%F %T') $*" | tee -a $LOG; }
temp() { "${PY[@]}" -m bench.board temp < /dev/null 2>/dev/null | .venv/bin/python -c 'import json,sys; print(json.load(sys.stdin)["cpu_max_c"])'; }
cool() { local c; while true; do c=$(temp); now=$(date +%s); [[ -n $c && $c != None ]] && [ $((now-$1)) -ge 600 ] && awk "BEGIN{exit !($c <= $COOL)}" && break; sleep 30; done; say "cooled to $c C"; }
say "M9-S45 length sweep driver start ($BOARD, $NT threads); waiting for: $WAIT_FOR"
grep -q '^## Amendment M9-S45' reports/nd/m9_cause_prereg.md 2>/dev/null || { say "pre-registration missing; stop"; exit 1; }
[[ "$(adb get-state 2>/dev/null)" == device ]] || { say "board not connected; stop"; exit 1; }
soc=$(adb shell getprop ro.soc.model < /dev/null | tr -d '\r'); [[ $soc == ${(U)BOARD}* ]] || { say "board is $soc, not $BOARD; stop"; exit 1; }
while pgrep -f "$WAIT_FOR" > /dev/null; do sleep 60; done
while [[ -n "$(adb shell pidof llama-server < /dev/null 2>/dev/null | tr -d '\r')" ]]; do say "a llama-server is running; waiting"; sleep 60; done
last=$(( $(date +%s) - 600 ))
for pass in LA LB; do
  out=$OUT/$pass.jsonl; [ -s $out ] && { say "$pass done before, skipped"; continue; }
  cool $last
  ND_LANE_ENV="$ENVS" "${PY[@]}" -m bench.board start npu $MODEL < /dev/null > $OUT/$pass.start.txt 2>&1 || { say "$pass: start failed; stop"; exit 1; }
  ok=0; for i in {1..150}; do curl -s -m 2 $URL/health | grep -q ok && { ok=1; break; }; sleep 2; done
  [ $ok = 1 ] || { say "$pass: lane not healthy; stop"; exit 1; }
  "${PY[@]}" -m bench.board log npu < /dev/null > $OUT/$pass.lane.log 2>&1
  hw=$(grep -o "hwinfo: threads [0-9]*" $OUT/$pass.lane.log | head -1); off=$(grep -o 'offloaded [0-9/]* layers' $OUT/$pass.lane.log | head -1)
  say "$pass start: $hw; $off; temp $(temp)"
  [[ $hw == "hwinfo: threads $NT" ]] || { say "$pass: thread count not $NT; stop"; "${PY[@]}" -m bench.board stop < /dev/null > /dev/null; exit 1; }
  if [ ! -s $OUT/ids.json ]; then
    "${PY[@]}" -m bench.nd_length_sweep prepare $REQ --url $URL --out $OUT/ids.json < /dev/null >> $LOG 2>&1 || { say "prepare failed; stop"; exit 1; }
  fi
  ord=${pass#L}
  "${PY[@]}" -m bench.nd_length_sweep run $OUT/ids.json --url $URL --session $pass --order $ord --reps 5 --out $out < /dev/null >> $LOG 2>&1
  "${PY[@]}" -m bench.board stop < /dev/null > /dev/null
  last=$(date +%s); say "$pass end: rows $(wc -l < $out), temp $(temp)"
done
"${PY[@]}" -m bench.nd_length_sweep analyse $OUT/LA.jsonl $OUT/LB.jsonl > $OUT/summary.json 2>&1
say "length sweep driver done: $(.venv/bin/python -c 'import json; print(json.load(open("'$OUT'/summary.json"))["reading"])' 2>/dev/null)"
