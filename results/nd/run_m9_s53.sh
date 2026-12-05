#!/bin/zsh
# Amendment M9-S53 (#36): M9-S38's length sweep at 3 HVX threads for each of the six M9-S46 models on the SM8750 (G runs).
# Per model: push (sha256 vs the build record), prepare with that model's server, passes LA and LB (a fresh server
# each), then delete only the model file this driver pushed. Waits for M9-S54 (and M9-44, M9-S49).
#   nohup caffeinate -dimsu zsh results/nd/run_m9_s53.sh > results/nd/m9_s53.out 2>&1 < /dev/null &
set -u
cd "${0:A:h}/../.."
export ANDROID_SERIAL=1d9c8f40; COOL=36.0
OUT=results/nd/m9_fixlong_sm8750; mkdir -p $OUT; LOG=$OUT/m9.log
MJ=results/nd/m9_sweep_models; GG=${BUILD:-$HOME/fieldmind-build}/gguf; BD=/data/local/tmp/llm
PY=(env -u PYTHONPATH .venv/bin/python); REQ=reports/data/nd_length_sources.json; URL=http://127.0.0.1:8080
NAMES=(Qwen3-0.6B Llama-3.2-1B-Instruct Qwen2.5-1.5B-Instruct SmolLM2-1.7B-Instruct gemma-2-2b-it Qwen2.5-3B-Instruct)
DEADLINE=$(date -j -f '%Y-%m-%d %H:%M:%S' '2026-11-20 12:00:00' +%s)
say() { echo "$(date '+%F %T') $*" | tee -a $LOG; }
jget() { "${PY[@]}" -c "import json; print(json.load(open('$1'))['$2'])"; }
temp() { "${PY[@]}" -m bench.board temp < /dev/null 2>/dev/null | .venv/bin/python -c 'import json,sys; print(json.load(sys.stdin)["cpu_max_c"])'; }
cool() { local c; while true; do c=$(temp); now=$(date +%s); [[ -n $c && $c != None ]] && [ $((now-$1)) -ge 600 ] && awk "BEGIN{exit !($c <= $COOL)}" && break; sleep 30; done; say "cooled to $c C"; }
lane_down() { "${PY[@]}" -m bench.board stop < /dev/null > /dev/null 2>&1; }
say "M9-S53 driver start; waiting for M9-44, M9-S49, M9-S54"
grep -q '^## Amendment M9-S53' reports/nd/m9_cause_prereg.md || { say "M9-S53 not in the pre-registration; stop"; exit 1; }
while pgrep -f "run_m9_44.sh|run_m9_s49.sh|run_m9_s54.sh" > /dev/null; do sleep 60; done
[[ "$(adb get-state 2>/dev/null)" == device ]] || { say "SM8750 not connected; stop"; exit 1; }
soc=$(adb shell getprop ro.soc.model < /dev/null | tr -d '\r'); [[ $soc == SM8750* ]] || { say "board is $soc; stop"; exit 1; }
while [[ -n "$(adb shell pidof llama-server test-backend-ops < /dev/null 2>/dev/null | tr -d '\r')" ]]; do sleep 30; done
last=$(( $(date +%s) - 600 ))
for name in $NAMES; do
  [ $(date +%s) -ge $DEADLINE ] && { say "deadline reached: $name not run"; break; }
  [ -s $OUT/LA_$name.jsonl ] && [ -s $OUT/LB_$name.jsonl ] && grep -q "^$name: LB end" $LOG && { say "$name: done before, skipped"; continue; }
  file=$(jget $MJ/$name.json file); want=$(jget $MJ/$name.json sha256); bytes=$(jget $MJ/$name.json bytes)
  [[ "$(shasum -a 256 $GG/$file | cut -d' ' -f1)" == $want ]] || { say "$name: laptop file sha256 differs from the build record; stop"; exit 1; }
  free=$(adb shell df -k $BD < /dev/null | tail -1 | awk '{print int($4/1024)}'); needm=$(( bytes / 1048576 + 300 ))
  [ "$free" -ge $needm ] || { say "$name: board free ${free} MB < ${needm} MB needed; stop (free space first)"; exit 1; }
  adb push $GG/$file $BD/ < /dev/null | tail -1 >> $LOG
  [[ "$(adb shell sha256sum $BD/$file < /dev/null | cut -d' ' -f1)" == $want ]] || { say "$name: board sha256 mismatch; stop"; exit 1; }
  say "$name: pushed $file, sha256 equal; board free before push ${free} MB"
  for pass in LA LB; do
    out=$OUT/${pass}_$name.jsonl
    cool $last
    ND_LANE_ENV="GGML_HEXAGON_NHVX=3" "${PY[@]}" -m bench.board start npu $file < /dev/null > $OUT/${pass}_$name.start.txt 2>&1 || { say "$name $pass: start failed; stop"; exit 1; }
    ok=0; for i in {1..150}; do curl -s -m 2 $URL/health | grep -q ok && { ok=1; break; }; sleep 2; done
    [ $ok = 1 ] || { say "$name $pass: lane not healthy; stop"; lane_down; exit 1; }
    "${PY[@]}" -m bench.board log npu < /dev/null > $OUT/${pass}_$name.lane.log 2>&1
    hw=$(grep -o "hwinfo: threads [0-9]*" $OUT/${pass}_$name.lane.log | head -1); off=$(grep -o 'offloaded [0-9]*/[0-9]* layers' $OUT/${pass}_$name.lane.log | head -1)
    say "$name: $pass start: $hw; $off; temp $(temp)"
    [[ $hw == "hwinfo: threads 3" ]] || { say "$name $pass: thread count not 3; stop"; lane_down; exit 1; }
    if [ ! -s $OUT/ids_$name.json ]; then
      if ! "${PY[@]}" -m bench.nd_length_sweep prepare $REQ --url $URL --out $OUT/ids_$name.json < /dev/null >> $LOG 2>&1; then
        say "$name: prepare refused (sources shorter than 2,500 tokens with this tokenizer?): not run"; lane_down; rm -f $OUT/ids_$name.json; break
      fi
    fi
    rm -f $out
    "${PY[@]}" -m bench.nd_length_sweep run $OUT/ids_$name.json --url $URL --session $pass --order ${pass#L} --reps 5 --model $file --out $out < /dev/null >> $LOG 2>&1
    lane_down; last=$(date +%s); say "$name: $pass end: rows $(wc -l < $out | tr -d ' '), temp $(temp)"
  done
  adb shell rm $BD/$file < /dev/null; say "$name: deleted $BD/$file (pushed by this driver)"
done
"${PY[@]}" -m bench.nd_length_sweep fixlong $OUT/L?_*.jsonl > $OUT/result.json 2>&1
say "M9-S53 done: $(.venv/bin/python -c 'import json; d=json.load(open("'$OUT'/result.json")); print(d["holds"], "of", len(d["readings"]), "hold;", d["readings"])' 2>/dev/null)"
