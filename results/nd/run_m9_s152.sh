#!/bin/zsh
# Amendments M9-S152 (SM8650, S) and M9-S153 (SM8750, G) (reports/nd/m9_cause_prereg.md; task 11.41): is the race a work-queue
# worker re-running a task it already ran? pin-wqonce package (built by G) at the default threads; palindromic arms
# D_a W_a B_a C_a C_b B_b W_b D_b (D nothing set, repeat counter on; W ND_WQ_ONCE=1; B ND_WQ_CBAR=1; C ND_HMX_NHVX=1), Llama 3.2 3B,
# 20 agent prompts x 5, date pinned. Copy of run_m9_s137.sh (needs G's build record results/nd/m9_s152_build.txt + the package).
# Pushes pin-wqonce to /data/local/tmp/llm/nd_m3/pin-wqonce (sha256 + --version); deletes nothing; no trap (nd_queue stops
# its own server after each arm). Called by results/nd/chain_s_sm8650_v2.sh, or by hand:
#   nohup caffeinate -dimsu zsh results/nd/run_m9_s152.sh sm8650 > results/nd/m9_s152_sm8650.out 2>&1 < /dev/null &
#   (G) WAIT_FOR=<pattern> nohup caffeinate -dimsu zsh results/nd/run_m9_s152.sh sm8750 > results/nd/m9_s153_sm8750.out 2>&1 < /dev/null &
set -u
cd "${0:A:h}/../.."
CHIP=${1:-sm8650}
case $CHIP in
  sm8650) export ANDROID_SERIAL=${ANDROID_SERIAL:-ab8f6592} COOL_C=35.1; DEF=4; V=v75; ID=M9-S152
          WAIT_FOR=${WAIT_FOR:-"none-xyz"}; OUT=results/nd/m9_s152_sm8650 ;;
  sm8750) export ANDROID_SERIAL=${ANDROID_SERIAL:-1d9c8f40} COOL_C=36.0; DEF=6; V=v79; ID=M9-S153
          WAIT_FOR=${WAIT_FOR:-"none-xyz"}; OUT=results/nd/m9_s153_sm8750 ;;
  *) echo "usage: run_m9_s152.sh sm8650|sm8750"; exit 2 ;;
esac
export ALLOW_ERRORS=1 ND_DATE_STRING="26 Jul 2024"
mkdir -p $OUT; LOG=$OUT/m9.log
PY=(env -u PYTHONPATH .venv/bin/python)
REQ=reports/data/nd_m9_first20.json; MODEL=Llama-3.2-3B-Instruct-Q4_0-pure-embq8.gguf
B=/data/local/tmp/llm/nd_m3; P=$B/pin-wqonce; L=$HOME/nd-m3-build/pin-wqonce/pkg/llama.cpp; BT=results/nd/m9_s152_build.txt
say() { echo "$(date '+%F %T') $*" | tee -a $LOG; }
say "$ID driver start ($CHIP); waiting for: $WAIT_FOR"
grep -q "^## Amendments M9-S152 and M9-S153" reports/nd/m9_cause_prereg.md || { say "$ID not in the pre-registration; stop"; exit 1; }
while pgrep -f "$WAIT_FOR" > /dev/null; do sleep 60; done
[ -s $BT ] && [ -s $HOME/nd-m3-build/pin-wqonce/MANIFEST.sha256 ] && [ -e $L/lib/libggml-htp-$V.so ] || { say "not run: pin-wqonce (with $V) or $BT is not on this laptop; queue moves on"; exit 0; }
LC=$(head -1 $BT | cut -c1-9)
(cd $L && shasum -a 256 -c ../../MANIFEST.sha256 > /dev/null 2>&1) || { say "pin-wqonce fails its manifest; stop"; exit 1; }
[[ "$(adb get-state 2>/dev/null)" == device ]] || { say "$CHIP not connected; stop"; exit 1; }
soc=$(adb shell getprop ro.soc.model < /dev/null | tr -d '\r'); [[ $soc == ${(U)CHIP}* ]] || { say "board is $soc; stop"; exit 1; }
while [[ -n "$(adb shell pidof llama-server llama-eval-callback test-backend-ops genie-t2t-run < /dev/null 2>/dev/null | tr -d '\r')" ]]; do say "a board process is running; waiting"; sleep 60; done
free=$(adb shell df -k /data < /dev/null | tail -1 | awk '{print int($4/1024)}'); [ "$free" -gt 500 ] || { say "board free ${free} MB < 500 MB; stop"; exit 1; }
adb shell mkdir -p $P/bin < /dev/null
adb push $L/lib $P/ < /dev/null | tail -1 >> $LOG; adb push $L/bin/llama-server $P/bin/ < /dev/null | tail -1 >> $LOG
bs=$(adb shell "cd $P && find . -type f | sort | xargs sha256sum" < /dev/null | tr -d '\r' | tr -s ' ')
ls_=$(cd $L && { find ./lib -type f; echo ./bin/llama-server; } | sort | xargs shasum -a 256 | tr -s ' ')
[[ "$bs" == "$ls_" ]] || { say "pin-wqonce push: sha256 mismatch; stop"; exit 1; }
ver=$(adb shell "LD_LIBRARY_PATH=$P/lib ADSP_LIBRARY_PATH=$P/lib $P/bin/llama-server --version 2>&1" < /dev/null | grep -o "commit [0-9a-f]*" | head -1)
[[ $ver == "commit $LC"* ]] || { say "pin-wqonce version check failed ($ver, want $LC); stop"; exit 1; }
say "pin-wqonce pushed: $(echo "$ls_" | wc -l | tr -d ' ') files equal by sha256; $ver; board free before push ${free} MB"
last=$(( $(date +%s) - 600 ))
for spec in "D_a none" "W_a once" "B_a cbar" "C_a cap" "C_b cap" "B_b cbar" "W_b once" "D_b none"; do
  arm=${spec%% *}; v=${spec#* }
  [ -s $OUT/$arm.jsonl ] && { say "arm $arm: done before, skipped"; continue; }
  h=$(date +%H%M); while [ $h -ge 2020 ] && [ $h -lt 2100 ]; do sleep 60; h=$(date +%H%M); done   # board midnight window
  print "probs $REQ $MODEL npu $arm $OUT/$arm.jsonl $LC $P" > $OUT/$arm.jobs
  envs=""; [[ $v == cap ]] && envs="ND_HMX_NHVX=1"; [[ $v == once ]] && envs="ND_WQ_ONCE=1"; [[ $v == cbar ]] && envs="ND_WQ_CBAR=1"
  say "arm $arm ($v) env '$envs'"
  ND_LANE_ENV="$envs" REPS=5 LAST_END=$last zsh bench/nd_queue.sh $OUT/$arm.jobs $LOG; rc=$?; last=$(date +%s)
  [ $rc -eq 0 ] || { say "arm $arm: queue rc=$rc; stop"; exit 1; }
  "${PY[@]}" -m bench.nd_probs analyse $OUT/$arm.jsonl > $OUT/$arm.analysis.json 2>&1
  hw=$(grep -o "hwinfo: threads [0-9]*" $OUT/$arm.lane.log | head -1)
  [[ $hw == "hwinfo: threads $DEF" ]] || say "$arm: thread count not $DEF ($hw): arm not valid"
  grep -m1 "nd wq:" $OUT/$arm.lane.log | tee -a $LOG > /dev/null || say "$arm: 'nd wq:' line MISSING from the lane log (arm void)"
  say "$arm counters: $(grep "nd wqdup" $OUT/$arm.lane.log | tail -1)"
  s=$("${PY[@]}" -c "
import json,sys; sys.path.insert(0,'.')
from bench.nd_s135 import arm_stats
print(arm_stats([json.loads(l) for l in open('$OUT/$arm.jsonl')]))")
  say "$arm done: $hw; $s"
done
"${PY[@]}" -m bench.nd_s152 read $OUT $DEF > $OUT/reading.json 2>&1
say "$ID done: $("${PY[@]}" -c "import json; r=json.load(open('$OUT/reading.json')); print(r.get('validity'), r.get('class'), r.get('D_reruns'), r.get('reading'), r.get('R_cbar'))" 2>&1)"
