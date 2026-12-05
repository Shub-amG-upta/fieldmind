#!/bin/zsh
# Amendment M9-S163 (1.6, SM8650, S) (reports/nd/m9_cause_prereg.md, "Amendments M9-S160 to M9-S163"): server pinned to fixed cores.
# pin-hmxsel at the default 4 threads; palindromic arms D_a P2_a P1_a C_a C_b P1_b P2_b D_b (P2: whole server under taskset 1c = cpu2-4,
# P1: taskset 03 = cpu0-1, C: ND_HMX_NHVX=1). Llama 3.2 3B, 20 agent prompts x 5, date pinned. Copy of run_m9_s135.sh's flow; the
# server threads' Cpus_allowed_list is sampled from /proc every 30 s (first sample 60 s after the server appears). Deletes nothing.
#   nohup caffeinate -dimsu zsh results/nd/run_m9_s163.sh > results/nd/m9_s163_sm8650.out 2>&1 < /dev/null &
set -u
cd "${0:A:h}/../.."
CHIP=sm8650; export ANDROID_SERIAL=${ANDROID_SERIAL:-ab8f6592} COOL_C=35.1; DEF=4; V=v75; ID=M9-S163
WAIT_FOR=${WAIT_FOR:-"run_m9_s162.sh"}; OUT=results/nd/m9_s163_sm8650
export ALLOW_ERRORS=1 ND_DATE_STRING="26 Jul 2024"
mkdir -p $OUT; LOG=$OUT/m9.log
PY=(env -u PYTHONPATH .venv/bin/python)
REQ=reports/data/nd_m9_first20.json; MODEL=Llama-3.2-3B-Instruct-Q4_0-pure-embq8.gguf
B=/data/local/tmp/llm/nd_m3; P=$B/pin-hmxsel; L=$HOME/nd-m3-build/pin-hmxsel/pkg/llama.cpp; BT=results/nd/m9_s135_build.txt
say() { echo "$(date '+%F %T') $*" | tee -a $LOG; }
say "$ID driver start ($CHIP); waiting for: $WAIT_FOR"
grep -q "^## Amendments M9-S160 to M9-S163" reports/nd/m9_cause_prereg.md || { say "$ID not in the pre-registration; stop"; exit 1; }
while pgrep -f "$WAIT_FOR" > /dev/null; do sleep 60; done
[ -s $BT ] && [ -s $HOME/nd-m3-build/pin-hmxsel/MANIFEST.sha256 ] && [ -e $L/lib/libggml-htp-$V.so ] || { say "not run: pin-hmxsel (with $V) or $BT is not on this laptop; queue moves on"; exit 0; }
LC=$(head -1 $BT | cut -c1-9)
(cd $L && shasum -a 256 -c ../../MANIFEST.sha256 > /dev/null 2>&1) || { say "pin-hmxsel fails its manifest; stop"; exit 1; }
[[ "$(adb get-state 2>/dev/null)" == device ]] || { say "$CHIP not connected; stop"; exit 1; }
soc=$(adb shell getprop ro.soc.model < /dev/null | tr -d '\r'); [[ $soc == ${(U)CHIP}* ]] || { say "board is $soc; stop"; exit 1; }
while [[ -n "$(adb shell pidof llama-server llama-eval-callback test-backend-ops genie-t2t-run < /dev/null 2>/dev/null | tr -d '\r')" ]]; do say "a board process is running; waiting"; sleep 60; done
free=$(adb shell df -k /data < /dev/null | tail -1 | awk '{print int($4/1024)}'); [ "$free" -gt 500 ] || { say "board free ${free} MB < 500 MB; stop"; exit 1; }
adb shell mkdir -p $P/bin < /dev/null
adb push $L/lib $P/ < /dev/null | tail -1 >> $LOG; adb push $L/bin/llama-server $P/bin/ < /dev/null | tail -1 >> $LOG
bs=$(adb shell "cd $P && find . -type f | sort | xargs sha256sum" < /dev/null | tr -d '\r' | tr -s ' ')
ls_=$(cd $L && { find ./lib -type f; echo ./bin/llama-server; } | sort | xargs shasum -a 256 | tr -s ' ')
[[ "$bs" == "$ls_" ]] || { say "pin-hmxsel push: sha256 mismatch; stop"; exit 1; }
ver=$(adb shell "LD_LIBRARY_PATH=$P/lib ADSP_LIBRARY_PATH=$P/lib $P/bin/llama-server --version 2>&1" < /dev/null | grep -o "commit [0-9a-f]*" | head -1)
[[ $ver == "commit $LC"* ]] || { say "pin-hmxsel version check failed ($ver, want $LC); stop"; exit 1; }
say "pin-hmxsel pushed: $(echo "$ls_" | wc -l | tr -d ' ') files equal by sha256; $ver; board free before push ${free} MB"
last=$(( $(date +%s) - 600 ))
for spec in "D_a none" "P2_a 1c" "P1_a 03" "C_a all" "C_b all" "P1_b 03" "P2_b 1c" "D_b none"; do
  arm=${spec%% *}; v=${spec#* }
  [ -s $OUT/$arm.jsonl ] && { say "arm $arm: done before, skipped"; continue; }
  h=$(date +%H%M); while [ $h -ge 2020 ] && [ $h -lt 2100 ]; do sleep 60; h=$(date +%H%M); done   # board midnight window
  print "probs $REQ $MODEL npu $arm $OUT/$arm.jsonl $LC $P" > $OUT/$arm.jobs
  envs=""; [[ $v == all ]] && envs="ND_HMX_NHVX=1"; [[ $v == 1c || $v == 03 ]] && envs="ND_TASKSET=$v"
  say "arm $arm ($v) env '$envs'"
  [ -e $OUT/$arm.cpus_allowed.txt ] && mv $OUT/$arm.cpus_allowed.txt $OUT/$arm.cpus_allowed.$(date +%s).txt
  ( sleep 60; for i in {1..240}; do p=$(adb shell pidof llama-server < /dev/null 2>/dev/null | tr -d '\r'); [ -n "$p" ] && adb shell "grep -h Cpus_allowed_list /proc/$p/task/*/status" < /dev/null 2>/dev/null | tr -d '\r' >> $OUT/$arm.cpus_allowed.txt; sleep 30; done ) &
  CP=$!
  ND_LANE_ENV="$envs" REPS=5 LAST_END=$last zsh bench/nd_queue.sh $OUT/$arm.jobs $LOG; rc=$?; last=$(date +%s)
  kill $CP 2>/dev/null; wait $CP 2>/dev/null
  [ $rc -eq 0 ] || { say "arm $arm: queue rc=$rc; stop"; exit 1; }
  "${PY[@]}" -m bench.nd_probs analyse $OUT/$arm.jsonl > $OUT/$arm.analysis.json 2>&1
  hw=$(grep -o "hwinfo: threads [0-9]*" $OUT/$arm.lane.log | head -1)
  [[ $hw == "hwinfo: threads $DEF" ]] || say "$arm: thread count not $DEF ($hw): arm not valid"
  [[ $v == all ]] && { grep -m1 "nd hmxcap" $OUT/$arm.lane.log | tee -a $LOG > /dev/null || say "$arm: 'nd hmxcap' line MISSING from the lane log"; }
  [[ $v == 1c || $v == 03 ]] && say "$arm: $(sort $OUT/$arm.cpus_allowed.txt 2>/dev/null | uniq -c | tr '\n' ' ')"
  s=$("${PY[@]}" -c "
import json,sys; sys.path.insert(0,'.')
from bench.nd_s163 import arm_stats
print(arm_stats([json.loads(l) for l in open('$OUT/$arm.jsonl')]))")
  say "$arm done: $hw; $s"
done
"${PY[@]}" -m bench.nd_s163 read $OUT $DEF > $OUT/reading.json 2>&1
say "$ID done: $("${PY[@]}" -c "import json; r=json.load(open('$OUT/reading.json')); print(r.get('validity'), r.get('class'), r.get('reading'))" 2>&1)"
