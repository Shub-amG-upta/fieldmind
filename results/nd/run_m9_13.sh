#!/bin/zsh
# Amendment M9-13 (reports/nd/m9_cause_prereg.md): current llama.cpp master adde94c11 on the SM8650, NHVX = default, 1, 2, 3,
# two passes. Waits for Shubham's SM8650 driver (run_sm8650_6_1_2.sh) to end and the board to be free.
# Run from the repo root: nohup caffeinate -dimsu zsh results/nd/run_m9_13.sh > results/nd/m9_master_sm8650.out 2>&1 < /dev/null &
set -u
cd "${0:A:h}/../.."
export ANDROID_SERIAL=ab8f6592 ALLOW_ERRORS=1
OUT=results/nd/m9_master_sm8650; mkdir -p $OUT; LOG=$OUT/m9.log
say() { echo "$(date '+%F %T') $*" | tee -a $LOG; }
DEADLINE=$(date -j -f '%Y-%m-%d %H:%M:%S' '2026-11-14 14:00:00' +%s)
MODEL=Llama-3.2-3B-Instruct-Q4_0-pure-embq8.gguf
REQ=reports/data/nd_m9_first20.json
BUILD=adde94c11; PKG=/data/local/tmp/llm/nd_m3/master-adde94c

say "M9-13 driver start; waiting for Shubham's SM8650 driver to end"
while pgrep -f "run_sm8650_6_1_2.sh" > /dev/null; do sleep 60; done
until [[ "$(adb -s $ANDROID_SERIAL get-state 2>/dev/null)" == device ]]; do sleep 30; done
while [[ -n "$(adb shell pidof llama-server < /dev/null 2>/dev/null | tr -d '\r')" ]]; do sleep 30; done
soc=$(adb shell getprop ro.soc.model < /dev/null | tr -d '\r')
ver=$(adb shell "LD_LIBRARY_PATH=$PKG/lib ADSP_LIBRARY_PATH=$PKG/lib $PKG/bin/llama-server --version 2>&1" < /dev/null | grep -o "commit [0-9a-f]*" | head -1)
say "board free: soc $soc; master $ver"
[[ $soc == SM8650* && $ver == "commit $BUILD" ]] || { say "board check failed; stop"; exit 1; }
last=$(date +%s)

for arm in A:D A:1 A:3 A:2 B:2 B:3 B:1 B:D; do
  p=${arm%%:*}; n=${arm#*:}; name=M${p}_nhvx${n}
  [ -s $OUT/$name.analysis.json ] && { say "arm $name: already done, skipped (resume)"; continue; }
  if [ $(date +%s) -ge $DEADLINE ]; then say "deadline reached: $name and later arms not run"; break; fi
  envs=""; [[ $n != D ]] && envs="GGML_HEXAGON_NHVX=$n"
  print "probs $REQ $MODEL npu M${p}${n} $OUT/$name.jsonl $BUILD $PKG" > $OUT/$name.jobs
  say "arm $name env='$envs'"
  ND_LANE_ENV="$envs" DEADLINE=$DEADLINE LAST_END=$last zsh bench/nd_queue.sh $OUT/$name.jobs $LOG
  rc=$?; last=$(date +%s)
  [ $rc -eq 0 ] || { say "arm $name: queue rc=$rc; stopping M9-13"; exit 1; }
  if [ -s $OUT/$name.jsonl ]; then
    env -u PYTHONPATH .venv/bin/python -m bench.nd_probs analyse $OUT/$name.jsonl > $OUT/$name.analysis.json 2>&1
    hw=$(grep -o "hwinfo: threads [0-9]*, hvx [0-9]*, hmx [0-9]*" $OUT/$name.lane.log | head -1)
    s=$(.venv/bin/python -c "import json; print(list(json.load(open('$OUT/$name.analysis.json')).values())[0]['jitter']['share_bit_identical'])")
    say "$name done: $hw; bit-identical share $s"
  fi
done
say "M9-13 done"
