#!/bin/zsh
# Amendment M9-22: the wait test on the SM8650 (v75). Run on the laptop the SM8650 is plugged into, from the nd-paper repo
# root. Needs the W package (commit f7a381369) at $W_PKG (default ~/nd-m3-build/pin-swait/pkg/llama.cpp).
# Pushes it to the board (sha256 and --version checked; never deletes anything), then arms W, Bf, B0, Wf, Wf, B0, Bf, W.
#   nohup caffeinate -dimsu zsh results/nd/run_m9_22.sh > results/nd/m9_22.out 2>&1 < /dev/null &
set -u
cd "${0:A:h}/../.."
export ANDROID_SERIAL=${ANDROID_SERIAL:-ab8f6592} ALLOW_ERRORS=1     # cooling: nd_queue default (35.1 C), the SM8650 rule
OUT=results/nd/m9_wait_sm8650; mkdir -p $OUT; LOG=$OUT/m9.log
say() { echo "$(date '+%F %T') $*" | tee -a $LOG; }
REQ=reports/data/nd_m9_first20.json; MODEL=Llama-3.2-3B-Instruct-Q4_0-pure-embq8.gguf
W=f7a381369; L=${W_PKG:-~/nd-m3-build/pin-swait/pkg/llama.cpp}; P=/data/local/tmp/llm/nd_m3/pin-swait
DEADLINE=$(( $(date +%s) + ${HOURS:-10} * 3600 ))
say "M9-22 driver start"
[ -e $L/lib/libggml-htp-v75.so ] || { say "W package not found at $L (needs lib/libggml-htp-v75.so); stop"; exit 1; }
[[ "$(adb get-state 2>/dev/null)" == device ]] || { say "board $ANDROID_SERIAL not connected; stop"; exit 1; }
soc=$(adb shell getprop ro.soc.model < /dev/null | tr -d '\r'); [[ $soc == SM8650* ]] || { say "board is $soc, not SM8650; stop"; exit 1; }
while [[ -n "$(adb shell pidof llama-server < /dev/null 2>/dev/null | tr -d '\r')" ]]; do say "a llama-server is running on the board; waiting"; sleep 60; done
need=$(du -sk $L/lib $L/bin/llama-server | awk '{s+=$1} END {print int(s/1024)+50}')
free=$(adb shell df -k /data < /dev/null | tail -1 | awk '{print int($4/1024)}')
say "board $soc free ${free} MB, need about ${need} MB"
[ "$free" -gt "$need" ] || { say "not enough board space; stop (nothing deleted; ask Gagan)"; exit 1; }
adb shell mkdir -p $P/bin < /dev/null
adb push $L/lib $P/ < /dev/null | tail -1 | tee -a $LOG; adb push $L/bin/llama-server $P/bin/ < /dev/null | tail -1 | tee -a $LOG
bs=$(adb shell "cd $P && find . -type f | sort | xargs sha256sum" < /dev/null | tr -d '\r' | tr -s ' ')
ls_=$(cd $L && { find ./lib -type f; echo ./bin/llama-server; } | sort | xargs shasum -a 256 | tr -s ' ')
[[ "$bs" == "$ls_" ]] || { say "push: sha256 mismatch; stop"; exit 1; }
ver=$(adb shell "LD_LIBRARY_PATH=$P/lib ADSP_LIBRARY_PATH=$P/lib $P/bin/llama-server --version 2>&1" < /dev/null | grep -o "commit [0-9a-f]*" | head -1)
say "W pushed: $(echo "$ls_" | wc -l | tr -d ' ') files equal by sha256; $ver"
[[ $ver == "commit $W" ]] || { say "version check failed; stop"; exit 1; }
last=$(( $(date +%s) - 600 ))
for arm in W_a Bf_a B0_a Wf_a Wf_b B0_b Bf_b W_b; do
  [ -s $OUT/$arm.analysis.json ] && { say "arm $arm: already done, skipped (resume)"; continue; }
  [ $(date +%s) -ge $DEADLINE ] && { say "deadline reached: $arm not run"; break; }
  case ${arm%_*} in W) build=$W; pkg=$P; args="";; Wf) build=$W; pkg=$P; args="-fa off";; B0) build=99b95488c; pkg=""; args="";; Bf) build=99b95488c; pkg=""; args="-fa off";; esac
  print "probs $REQ $MODEL npu $arm $OUT/$arm.jsonl $build $pkg" > $OUT/$arm.jobs
  say "arm $arm build $build pkg '${pkg:-pinned}' args '$args'"
  ND_LANE_ARGS="$args" DEADLINE=$DEADLINE LAST_END=$last zsh bench/nd_queue.sh $OUT/$arm.jobs $LOG; rc=$?; last=$(date +%s)
  [ $rc -eq 0 ] || { say "arm $arm: queue rc=$rc; stop"; exit 1; }
  env -u PYTHONPATH .venv/bin/python -m bench.nd_probs analyse $OUT/$arm.jsonl > $OUT/$arm.analysis.json 2>&1
  hw=$(grep -o "hwinfo: threads [0-9]*, hvx [0-9]*, hmx [0-9]*\|n-hvx [0-9]*" $OUT/$arm.lane.log | head -1); bh=$(grep -m1 -o "build [0-9]* ([0-9a-f]*)" $OUT/$arm.lane.log)
  fa=$(grep -m1 -o "flash_attn *= *[a-z0-9]*" $OUT/$arm.lane.log)
  s=$(env -u PYTHONPATH .venv/bin/python -c "
import json,sys; sys.path.insert(0,'.')
from bench.nd_probs import analyse
rows=[json.loads(l) for l in open('$OUT/$arm.jsonl')]
print(list(analyse(rows[2:]).values())[0]['jitter']['share_bit_identical'], sum(r['status']!='ok' for r in rows))")
  say "$arm done: $hw; $bh; $fa; primary share, failed: $s"
done
say "M9-22 done"
