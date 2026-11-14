#!/bin/zsh
# Amendment M9-16: patch P1 (syncht at every HVX/HMX hand-off) on the SM8750. Waits for the Docker build, pushes it (every
# file checked by sha256), checks --version, then P1A (patched), B0 (pinned control), P1B (patched), default 6 HVX threads.
set -u
cd "${0:A:h}/../.."
export ANDROID_SERIAL=1d9c8f40 COOL_C=36.0 ALLOW_ERRORS=1
OUT=results/nd/m9_p1_sm8750; mkdir -p $OUT; LOG=$OUT/m9.log
say() { echo "$(date '+%F %T') $*" | tee -a $LOG; }
REQ=reports/data/nd_m9_first20.json; MODEL=Llama-3.2-3B-Instruct-Q4_0-pure-embq8.gguf
PCOMMIT=6b32284dd; PKG=/data/local/tmp/llm/nd_m3/pin-syncht; LPKG=~/nd-m3-build/pin-syncht/pkg/llama.cpp
DEADLINE=$(date -j -f '%Y-%m-%d %H:%M:%S' '2026-11-14 20:00:00' +%s)
say "M9-16 driver start; waiting for the P1 build"
until [ -s ~/nd-m3-build/pin-syncht/MANIFEST.sha256 ] && [ -e $LPKG/lib/libggml-htp-v79.so ]; do sleep 30; done
[[ "$(adb get-state 2>/dev/null)" == device ]] || { say "SM8750 not connected; stop"; exit 1; }
while [[ -n "$(adb shell pidof llama-server < /dev/null 2>/dev/null | tr -d '\r')" ]]; do sleep 30; done
adb shell mkdir -p /data/local/tmp/llm/nd_m3 < /dev/null
adb push $LPKG $PKG < /dev/null | tail -1 | tee -a $LOG
b=$(adb shell "cd $PKG && find . -type f | sort | xargs sha256sum" < /dev/null | tr -d '\r' | tr -s ' ')
l=$(cd $LPKG && find . -type f | sort | xargs shasum -a 256 | tr -s ' ')
[[ "$b" == "$l" ]] || { say "P1 push: sha256 mismatch; stop"; exit 1; }
ver=$(adb shell "LD_LIBRARY_PATH=$PKG/lib ADSP_LIBRARY_PATH=$PKG/lib $PKG/bin/llama-server --version 2>&1" < /dev/null | grep -o "commit [0-9a-f]*" | head -1)
say "P1 pushed: $(echo "$l" | wc -l | tr -d ' ') files equal by sha256; $ver"
[[ $ver == "commit $PCOMMIT" ]] || { say "P1 version check failed; stop"; exit 1; }
last=$(date +%s)
for arm in P1A:$PCOMMIT:$PKG B0:99b95488c: P1B:$PCOMMIT:$PKG; do
  name=${arm%%:*}; rest=${arm#*:}; build=${rest%%:*}; pkg=${rest#*:}
  [ -s $OUT/$name.analysis.json ] && { say "arm $name: already done, skipped (resume)"; continue; }
  [ $(date +%s) -ge $DEADLINE ] && { say "deadline reached: $name not run"; break; }
  print "probs $REQ $MODEL npu $name $OUT/$name.jsonl $build $pkg" > $OUT/$name.jobs
  say "arm $name build $build pkg '${pkg:-pinned}'"
  DEADLINE=$DEADLINE LAST_END=$last zsh bench/nd_queue.sh $OUT/$name.jobs $LOG; rc=$?; last=$(date +%s)
  [ $rc -eq 0 ] || { say "arm $name: queue rc=$rc; stop"; exit 1; }
  env -u PYTHONPATH .venv/bin/python -m bench.nd_probs analyse $OUT/$name.jsonl > $OUT/$name.analysis.json 2>&1
  hw=$(grep -o "hwinfo: threads [0-9]*, hvx [0-9]*, hmx [0-9]*" $OUT/$name.lane.log | head -1)
  s=$(.venv/bin/python -c "import json; print(list(json.load(open('$OUT/$name.analysis.json')).values())[0]['jitter']['share_bit_identical'])")
  say "$name done: $hw; all-calls share $s"
done
say "M9-16 done"
