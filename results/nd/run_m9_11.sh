#!/bin/zsh
# Amendment M9-11 (reports/nd/m9_cause_prereg.md): HVX thread sweep on the SM8650 (v75), Llama 3.2 3B, NHVX = 1..4,
# two passes in a fixed order. Waits for the SM8650 to be connected, checks it (serial, build commit, v75 library,
# model sha256 is checked by bench.board start), then 8 arms through bench/nd_queue.sh (SM8650 cooling default 35.1 C).
# Run from the repo root: nohup caffeinate -dimsu zsh results/nd/run_m9_11.sh > results/nd/m9_threads_sm8650.out 2>&1 < /dev/null &
set -u
cd "${0:A:h}/../.."
export ANDROID_SERIAL=ab8f6592 ALLOW_ERRORS=1
OUT=results/nd/m9_threads_sm8650; mkdir -p $OUT; LOG=$OUT/m9.log
say() { echo "$(date '+%F %T') $*" | tee -a $LOG; }
DEADLINE=$(date -j -f '%Y-%m-%d %H:%M:%S' '2026-11-14 06:00:00' +%s)
MODEL=Llama-3.2-3B-Instruct-Q4_0-pure-embq8.gguf
REQ=reports/data/nd_m9_first20.json
P=/data/local/tmp/llm/llama.cpp

say "M9-11 driver start; waiting for the SM8650 ($ANDROID_SERIAL)"
until [[ "$(adb -s $ANDROID_SERIAL get-state 2>/dev/null)" == device ]]; do sleep 15; done
soc=$(adb shell getprop ro.soc.model < /dev/null | tr -d '\r')
ver=$(adb shell "LD_LIBRARY_PATH=$P/lib ADSP_LIBRARY_PATH=$P/lib $P/bin/llama-server --version 2>&1" < /dev/null | grep -o "commit [0-9a-f]*" | head -1)
v75=$(adb shell ls $P/lib/libggml-htp-v75.so < /dev/null 2>&1 | tr -d '\r')
up=$(adb shell cat /proc/uptime < /dev/null | cut -d' ' -f1)
say "connected: soc $soc; $ver; v75 lib: $v75; uptime $up s"
[[ $soc == SM8650* && $ver == "commit 99b95488c" && $v75 == "$P/lib/libggml-htp-v75.so" ]] || { say "board check failed; stop"; exit 1; }
[[ -z "$(adb shell pidof llama-server < /dev/null 2>/dev/null | tr -d '\r')" ]] || { say "a llama-server is already running; stop"; exit 1; }
last=$(( $(date +%s) - 600 ))   # board just connected and idle; the cooling rule (temperature) still applies

for arm in A3 A1 A4 A2 B2 B4 B1 B3; do
  p=${arm[1]}; n=${arm[2]}; name=T${p}${n}_nhvx${n}
  [ -s $OUT/$name.analysis.json ] && { say "arm $name: already done, skipped (resume)"; continue; }
  if [ $(date +%s) -ge $DEADLINE ]; then say "deadline reached: $name and later arms not run"; break; fi
  print "probs $REQ $MODEL npu T${p}${n} $OUT/$name.jsonl" > $OUT/$name.jobs
  say "arm $name env='GGML_HEXAGON_NHVX=$n'"
  ND_LANE_ENV="GGML_HEXAGON_NHVX=$n" DEADLINE=$DEADLINE LAST_END=$last zsh bench/nd_queue.sh $OUT/$name.jobs $LOG
  rc=$?; last=$(date +%s)
  [ $rc -eq 0 ] || { say "arm $name: queue rc=$rc; stopping M9-11"; exit 1; }
  if [ -s $OUT/$name.jsonl ]; then
    env -u PYTHONPATH .venv/bin/python -m bench.nd_probs analyse $OUT/$name.jsonl > $OUT/$name.analysis.json 2>&1
    hw=$(grep -o "hwinfo: threads [0-9]*, hvx [0-9]*" $OUT/$name.lane.log | head -1)
    s=$(.venv/bin/python -c "import json; print(list(json.load(open('$OUT/$name.analysis.json')).values())[0]['jitter']['share_bit_identical'])")
    say "$name done: $hw; bit-identical share $s"
  fi
done
env -u PYTHONPATH .venv/bin/python results/nd/m9_threads_sm8750/analysis.py --nmax 4 $OUT | tee -a $LOG
say "M9-11 done"
