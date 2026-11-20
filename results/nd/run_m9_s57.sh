#!/bin/zsh
# Amendment M9-S57 (#39): M9-S38's prompt-length sweep on the SM8650 at 1 HVX thread (12 lengths 50-2,500 tokens,
# Llama 3.2 3B Q4_0, pinned, passes LA / LB, a new server each). Runs after M9-S50, before M9-S51. Never deletes anything.
#   nohup caffeinate -dimsu zsh results/nd/run_m9_s57.sh > results/nd/m9_s57.out 2>&1 < /dev/null &
set -u
cd "${0:A:h}/../.."
BOARD=sm8650; NT=1
case $BOARD in
  sm8650) export ANDROID_SERIAL=ab8f6592; COOL=35.1; WAIT_FOR="run_m9_s4[4-9].sh|run_m9_s50.sh";;
  sm8750) export ANDROID_SERIAL=1d9c8f40; COOL=36.0; WAIT_FOR="run_m9_42.sh|run_m9_43.sh|run_m9_s44.sh";;
  *) echo "unknown board $BOARD"; exit 1;;
esac
OUT=results/nd/m9_onethread_long_sm8650; mkdir -p $OUT; LOG=$OUT/run.log
PY=(env -u PYTHONPATH .venv/bin/python); REQ=reports/data/nd_length_sources.json; MODEL=Llama-3.2-3B-Instruct-Q4_0-pure-embq8.gguf
ENVS="GGML_HEXAGON_NHVX=$NT"; URL=http://127.0.0.1:8080
say() { echo "$(date '+%F %T') $*" | tee -a $LOG; }
temp() { "${PY[@]}" -m bench.board temp < /dev/null 2>/dev/null | .venv/bin/python -c 'import json,sys; print(json.load(sys.stdin)["cpu_max_c"])'; }
cool() { local c; while true; do c=$(temp); now=$(date +%s); [[ -n $c && $c != None ]] && [ $((now-$1)) -ge 600 ] && awk "BEGIN{exit !($c <= $COOL)}" && break; sleep 30; done; say "cooled to $c C"; }
say "M9-S57 driver start ($BOARD, $NT thread); waiting for: $WAIT_FOR"
grep -q '^## Amendment M9-S57' reports/nd/m9_cause_prereg.md 2>/dev/null || { say "pre-registration missing; stop"; exit 1; }
[[ "$(adb get-state 2>/dev/null)" == device ]] || { say "board not connected; stop"; exit 1; }
soc=$(adb shell getprop ro.soc.model < /dev/null | tr -d '\r'); [[ $soc == ${(U)BOARD}* ]] || { say "board is $soc, not $BOARD; stop"; exit 1; }
while pgrep -f "$WAIT_FOR" > /dev/null; do sleep 60; done
while [[ -n "$(adb shell pidof llama-server test-backend-ops genie-t2t-run < /dev/null 2>/dev/null | tr -d '\r')" ]]; do say "a board process is running; waiting"; sleep 60; done
last=$(( $(date +%s) - 600 ))
for pass in LA LB; do
  out=$OUT/${pass}_1thread.jsonl; [ -s $out ] && [ $(wc -l < $out) -ge 360 ] && { say "$pass done before, skipped"; continue; }; rm -f $out
  cool $last
  "${PY[@]}" -m bench.board temp < /dev/null > $OUT/$pass.before.json 2>/dev/null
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
  "${PY[@]}" -m bench.board temp < /dev/null > $OUT/$pass.after.json 2>/dev/null
  last=$(date +%s); say "$pass end: rows $(wc -l < $out | tr -d ' '), temp $(temp)"
done
"${PY[@]}" -m bench.nd_length_sweep analyse $OUT/LA_1thread.jsonl $OUT/LB_1thread.jsonl > $OUT/summary.json 2>&1
"${PY[@]}" -m bench.nd_length_sweep fixlong $OUT/LA_1thread.jsonl $OUT/LB_1thread.jsonl > $OUT/result.json 2>&1
say "M9-S57 done: $(.venv/bin/python -c 'import json; d=json.load(open("'$OUT'/result.json")); print(d["readings"], [(p["varying"], p["long_varying"], p["first_only"]) for p in d["models"]["1thread"]])' 2>/dev/null)"
