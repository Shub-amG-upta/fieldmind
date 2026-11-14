#!/bin/zsh
# Amendment M9-17: stage-by-stage single-thread patches on the SM8750. Waits for the three builds, pushes bin/llama-server
# and lib/ of each (enough for a lane; every pushed file checked by sha256; full packages do not fit beside the others),
# checks --version, then arms S-act, S-deq, S-out, B0 (pinned), S-out, S-deq, S-act at the default 6 HVX threads.
set -u
cd "${0:A:h}/../.."
export ANDROID_SERIAL=1d9c8f40 COOL_C=36.0 ALLOW_ERRORS=1
OUT=results/nd/m9_stage_sm8750; mkdir -p $OUT; LOG=$OUT/m9.log
say() { echo "$(date '+%F %T') $*" | tee -a $LOG; }
REQ=reports/data/nd_m9_first20.json; MODEL=Llama-3.2-3B-Instruct-Q4_0-pure-embq8.gguf
typeset -A C=(act b843b3b57 deq 04ba154d5 out f4532b96c)
DEADLINE=$(date -j -f '%Y-%m-%d %H:%M:%S' '2026-11-14 22:00:00' +%s)
say "M9-17 driver start; waiting for the three builds"
for st in act deq out; do until [ -s ~/nd-m3-build/pin-s$st/MANIFEST.sha256 ] && [ -e ~/nd-m3-build/pin-s$st/pkg/llama.cpp/lib/libggml-htp-v79.so ]; do sleep 30; done; done
while pgrep -f "results/nd/run_m9_18.sh" > /dev/null; do sleep 30; done   # M9-18 uses the board first
sleep 60; while pgrep -f "results/nd/run_energy_sm8750.sh" > /dev/null; do sleep 30; done   # then the fuel-gauge run (energy_fuelgauge_prereg.md)
[[ "$(adb get-state 2>/dev/null)" == device ]] || { say "SM8750 not connected; stop"; exit 1; }
while [[ -n "$(adb shell pidof llama-server < /dev/null 2>/dev/null | tr -d '\r')" ]]; do sleep 30; done
for st in act deq out; do
  L=~/nd-m3-build/pin-s$st/pkg/llama.cpp; P=/data/local/tmp/llm/nd_m3/pin-s$st
  adb shell mkdir -p $P/bin < /dev/null
  adb push $L/lib $P/ < /dev/null | tail -1 | tee -a $LOG; adb push $L/bin/llama-server $P/bin/ < /dev/null | tail -1 | tee -a $LOG
  b=$(adb shell "cd $P && find . -type f | sort | xargs sha256sum" < /dev/null | tr -d '\r' | tr -s ' ')
  l=$(cd $L && { find ./lib -type f; echo ./bin/llama-server; } | sort | xargs shasum -a 256 | tr -s ' ')
  [[ "$b" == "$l" ]] || { say "S-$st push: sha256 mismatch; stop"; exit 1; }
  ver=$(adb shell "LD_LIBRARY_PATH=$P/lib ADSP_LIBRARY_PATH=$P/lib $P/bin/llama-server --version 2>&1" < /dev/null | grep -o "commit [0-9a-f]*" | head -1)
  say "S-$st pushed: $(echo "$l" | wc -l | tr -d ' ') files equal by sha256; $ver"
  [[ $ver == "commit ${C[$st]}" ]] || { say "S-$st version check failed; stop"; exit 1; }
done
say "board free after pushes: $(adb shell df -h /data < /dev/null | tail -1 | tr -s ' ' | cut -d' ' -f4)"
last=$(date +%s)
for arm in A_act A_deq A_out B0 B_out B_deq B_act; do
  [ -s $OUT/$arm.analysis.json ] && { say "arm $arm: already done, skipped (resume)"; continue; }
  [ $(date +%s) -ge $DEADLINE ] && { say "deadline reached: $arm not run"; break; }
  if [[ $arm == B0 ]]; then build=99b95488c; pkg=""; else st=${arm#*_}; build=${C[$st]}; pkg=/data/local/tmp/llm/nd_m3/pin-s$st; fi
  print "probs $REQ $MODEL npu $arm $OUT/$arm.jsonl $build $pkg" > $OUT/$arm.jobs
  say "arm $arm build $build pkg '${pkg:-pinned}'"
  DEADLINE=$DEADLINE LAST_END=$last zsh bench/nd_queue.sh $OUT/$arm.jobs $LOG; rc=$?; last=$(date +%s)
  [ $rc -eq 0 ] || { say "arm $arm: queue rc=$rc; stop"; exit 1; }
  env -u PYTHONPATH .venv/bin/python -m bench.nd_probs analyse $OUT/$arm.jsonl > $OUT/$arm.analysis.json 2>&1
  hw=$(grep -o "hwinfo: threads [0-9]*, hvx [0-9]*, hmx [0-9]*" $OUT/$arm.lane.log | head -1)
  s=$(.venv/bin/python -c "import json; print(list(json.load(open('$OUT/$arm.analysis.json')).values())[0]['jitter']['share_bit_identical'])")
  say "$arm done: $hw; all-calls share $s"
done
say "M9-17 done"
