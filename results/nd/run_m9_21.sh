#!/bin/zsh
# Amendment M9-21: wait sweep on the SM8750 (0/1/5/10/30/100 us), palindromic, 12 arms. Keeps at most one sweep build on
# the board: deletes our own finished build folders (human OK 2026-11-14: pin-srow, pin-swait1/5/10/30) before a push.
# Every push is checked by sha256 and --version.
set -u
cd "${0:A:h}/../.."
export ANDROID_SERIAL=1d9c8f40 COOL_C=36.0 ALLOW_ERRORS=1
OUT=results/nd/m9_sweep_sm8750; mkdir -p $OUT; LOG=$OUT/m9.log
say() { echo "$(date '+%F %T') $*" | tee -a $LOG; }
REQ=reports/data/nd_m9_first20.json; MODEL=Llama-3.2-3B-Instruct-Q4_0-pure-embq8.gguf
B=/data/local/tmp/llm/nd_m3
typeset -A C=(1 644e7cef3 5 b62c3ca97 10 bde0fa447 30 a0ed4b466 100 f7a381369)
DEADLINE=$(date -j -f '%Y-%m-%d %H:%M:%S' '2026-11-15 06:00:00' +%s)
say "M9-21 driver start; waiting for the four builds"
for w in 1 5 10 30; do until [ -s ~/nd-m3-build/pin-swait$w/MANIFEST.sha256 ] && [ -e ~/nd-m3-build/pin-swait$w/pkg/llama.cpp/lib/libggml-htp-v79.so ]; do sleep 30; done; done
[[ "$(adb get-state 2>/dev/null)" == device ]] || { say "SM8750 not connected; stop"; exit 1; }
while [[ -n "$(adb shell pidof llama-server < /dev/null 2>/dev/null | tr -d '\r')" ]]; do sleep 30; done
v100=$(adb shell "LD_LIBRARY_PATH=$B/pin-swait/lib ADSP_LIBRARY_PATH=$B/pin-swait/lib $B/pin-swait/bin/llama-server --version 2>&1" < /dev/null | grep -o "commit [0-9a-f]*" | head -1)
[[ $v100 == "commit f7a381369" ]] || { say "W100 package on the board is not f7a381369 ($v100); stop"; exit 1; }
adb shell "[ -d $B/pin-srow ] && rm -r $B/pin-srow" < /dev/null; say "deleted $B/pin-srow (M9-20 R build, finished; human OK)"
cur=""
push() {   # push sweep build w (1/5/10/30), deleting the previous sweep build first
  local w=$1 L=~/nd-m3-build/pin-swait$1/pkg/llama.cpp P=$B/pin-swait$1
  if [[ -n $cur && $cur != $w ]]; then adb shell "rm -r $B/pin-swait$cur" < /dev/null; say "deleted $B/pin-swait$cur (sweep build; human OK)"; fi
  local free=$(adb shell df -k /data < /dev/null | tail -1 | awk '{print int($4/1024)}')
  [ "$free" -gt 230 ] || { say "board free ${free} MB < 230 MB; stop"; exit 1; }
  adb shell mkdir -p $P/bin < /dev/null
  adb push $L/lib $P/ < /dev/null | tail -1 >> $LOG; adb push $L/bin/llama-server $P/bin/ < /dev/null | tail -1 >> $LOG
  local bs=$(adb shell "cd $P && find . -type f | sort | xargs sha256sum" < /dev/null | tr -d '\r' | tr -s ' ')
  local ls_=$(cd $L && { find ./lib -type f; echo ./bin/llama-server; } | sort | xargs shasum -a 256 | tr -s ' ')
  [[ "$bs" == "$ls_" ]] || { say "W$w push: sha256 mismatch; stop"; exit 1; }
  local ver=$(adb shell "LD_LIBRARY_PATH=$P/lib ADSP_LIBRARY_PATH=$P/lib $P/bin/llama-server --version 2>&1" < /dev/null | grep -o "commit [0-9a-f]*" | head -1)
  [[ $ver == "commit ${C[$w]}" ]] || { say "W$w version check failed ($ver); stop"; exit 1; }
  say "W$w pushed: $(echo "$ls_" | wc -l | tr -d ' ') files equal by sha256; $ver; board free before push ${free} MB"
  cur=$w
}
last=$(date +%s); i=0
for w in 0 1 5 10 30 100 100 30 10 5 1 0; do
  i=$((i+1)); p=A; [ $i -gt 6 ] && p=B; arm=${p}_W$w
  [ -s $OUT/$arm.analysis.json ] && { say "arm $arm: already done, skipped (resume)"; continue; }
  [ $(date +%s) -ge $DEADLINE ] && { say "deadline reached: $arm not run"; break; }
  case $w in 0) build=99b95488c; pkg="";; 100) build=${C[100]}; pkg=$B/pin-swait;; *) [[ $cur == $w ]] || push $w; build=${C[$w]}; pkg=$B/pin-swait$w;; esac
  print "probs $REQ $MODEL npu $arm $OUT/$arm.jsonl $build $pkg" > $OUT/$arm.jobs
  say "arm $arm build $build pkg '${pkg:-pinned}'"
  DEADLINE=$DEADLINE LAST_END=$last zsh bench/nd_queue.sh $OUT/$arm.jobs $LOG; rc=$?; last=$(date +%s)
  [ $rc -eq 0 ] || { say "arm $arm: queue rc=$rc; stop"; exit 1; }
  env -u PYTHONPATH .venv/bin/python -m bench.nd_probs analyse $OUT/$arm.jsonl > $OUT/$arm.analysis.json 2>&1
  hw=$(grep -o "hwinfo: threads [0-9]*, hvx [0-9]*, hmx [0-9]*" $OUT/$arm.lane.log | head -1); bh=$(grep -m1 -o "build [0-9]* ([0-9a-f]*)" $OUT/$arm.lane.log)
  s=$(env -u PYTHONPATH .venv/bin/python -c "
import json,sys; sys.path.insert(0,'.')
from bench.nd_probs import analyse
rows=[json.loads(l) for l in open('$OUT/$arm.jsonl')]
print(list(analyse(rows[2:]).values())[0]['jitter']['share_bit_identical'], sum(r['status']!='ok' for r in rows))")
  say "$arm done: $hw; $bh; primary share, failed: $s"
done
[[ -n $cur ]] && { adb shell "rm -r $B/pin-swait$cur" < /dev/null; say "deleted $B/pin-swait$cur (sweep build; human OK)"; }
say "M9-21 done"
