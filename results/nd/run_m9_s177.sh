#!/bin/zsh
# Amendment M9-S177 (reports/nd/m9_cause_prereg.md): stale-read detector at the HMX output copy (pin-stale 7c6832073, G's build on pin-nopipe).
# SM8650 (S) and SM8750 (G, note of 24 Nov in the amendment). Every arm with ND_NOPIPE=1. Palindromic C_a T_a D_a S0_a S60_a | S60_b S0_b D_b C_b; 2-s CPU temperature sampler, its own child,
# stopped by pid, no trap. Scored by bench/nd_s177.py (written before any row is opened). Deletes nothing.
#   nohup caffeinate -dimsu zsh results/nd/run_m9_s177.sh > results/nd/m9_s177_sm8650.out 2>&1 < /dev/null &
set -u
cd "${0:A:h}/../.."
CHIP=${1:-sm8650}
case $CHIP in
  sm8650) export ANDROID_SERIAL=${ANDROID_SERIAL:-ab8f6592} COOL_C=35.1; DEF=4; V=v75; ID=M9-S177
          WAIT_FOR=${WAIT_FOR:-"none-xyz"}; OUT=results/nd/m9_s177_sm8650 ;;
  sm8750) export ANDROID_SERIAL=${ANDROID_SERIAL:-1d9c8f40} COOL_C=${COOL_C_SM8750:-42.0}; DEF=6; V=v79; ID=M9-S177
          WAIT_FOR=${WAIT_FOR:-"none-xyz"}; OUT=results/nd/m9_s177_sm8750 ;;
  *) echo "usage: run_m9_s177.sh sm8650|sm8750"; exit 2 ;;
esac
export ALLOW_ERRORS=1 ND_DATE_STRING="26 Jul 2024"
mkdir -p $OUT; LOG=$OUT/m9.log
PY=(env -u PYTHONPATH .venv/bin/python)
REQ=reports/data/nd_m9_first20.json; MODEL=Llama-3.2-3B-Instruct-Q4_0-pure-embq8.gguf
B=/data/local/tmp/llm/nd_m3; P=$B/pin-stale; L=$HOME/nd-m3-build/pin-stale/pkg/llama.cpp; BT=${BT:-results/nd/m9_s177_build.txt}
say() { echo "$(date '+%F %T') $*" | tee -a $LOG; }
say "$ID driver start ($CHIP); waiting for: $WAIT_FOR"
grep -q "^## Amendment M9-S177" reports/nd/m9_cause_prereg.md || { say "$ID not in the pre-registration; stop"; exit 1; }
while pgrep -f "$WAIT_FOR" > /dev/null; do sleep 60; done
[ -s $BT ] && [ -s $HOME/nd-m3-build/pin-stale/MANIFEST.sha256 ] && [ -e $L/lib/libggml-htp-$V.so ] || { say "not run: pin-stale (with $V) or $BT is not on this laptop; queue moves on"; exit 0; }
LC=$(head -1 $BT | cut -c1-9)
(cd $L && shasum -a 256 -c ../../MANIFEST.sha256 > /dev/null 2>&1) || { say "pin-stale fails its manifest; stop"; exit 1; }
[[ "$(adb get-state 2>/dev/null)" == device ]] || { say "$CHIP not connected; stop"; exit 1; }
soc=$(adb shell getprop ro.soc.model < /dev/null | tr -d '\r'); [[ $soc == ${(U)CHIP}* ]] || { say "board is $soc; stop"; exit 1; }
while [[ -n "$(adb shell pidof llama-server llama-eval-callback test-backend-ops genie-t2t-run < /dev/null 2>/dev/null | tr -d '\r')" ]]; do say "a board process is running; waiting"; sleep 60; done
free=$(adb shell df -k /data < /dev/null | tail -1 | awk '{print int($4/1024)}'); [ "$free" -gt 500 ] || { say "board free ${free} MB < 500 MB; stop"; exit 1; }
adb shell mkdir -p $P/bin < /dev/null
adb push $L/lib $P/ < /dev/null | tail -1 >> $LOG; adb push $L/bin/llama-server $P/bin/ < /dev/null | tail -1 >> $LOG
bs=$(adb shell "cd $P && find . -type f | sort | xargs sha256sum" < /dev/null | tr -d '\r' | tr -s ' ')
ls_=$(cd $L && { find ./lib -type f; echo ./bin/llama-server; } | sort | xargs shasum -a 256 | tr -s ' ')
[[ "$bs" == "$ls_" ]] || { say "pin-stale push: sha256 mismatch; stop"; exit 1; }
ver=$(adb shell "LD_LIBRARY_PATH=$P/lib ADSP_LIBRARY_PATH=$P/lib $P/bin/llama-server --version 2>&1" < /dev/null | grep -o "commit [0-9a-f]*" | head -1)
[[ $ver == "commit $LC"* ]] || { say "pin-stale version check failed ($ver, want $LC); stop"; exit 1; }
say "pin-stale pushed: $(echo "$ls_" | wc -l | tr -d ' ') files equal by sha256; $ver; board free before push ${free} MB"
DRV=$$; ( while kill -0 $DRV 2>/dev/null; do c=$("${PY[@]}" -m bench.board temp < /dev/null 2>/dev/null | .venv/bin/python -c 'import json,sys; print(json.load(sys.stdin).get("cpu_max_c"))' 2>/dev/null); echo "$(date +%s) ${c:-None}" >> $OUT/temps.tsv; sleep 2; done ) &
SAMPLER=$!; say "temperature sampler started (pid $SAMPLER, every 2 s)"
last=$(( $(date +%s) - 600 ))
for spec in "C_a cap" "T_a self" "D_a off" "S0_a s0" "S60_a s60" "S60_b s60" "S0_b s0" "D_b off" "C_b cap"; do
  arm=${spec%% *}; v=${spec#* }
  [ -s $OUT/$arm.jsonl ] && { say "arm $arm: done before, skipped"; continue; }
  h=$(date +%H%M); while [ $h -ge 2020 ] && [ $h -lt 2100 ]; do sleep 60; h=$(date +%H%M); done   # board midnight window
  print "probs $REQ $MODEL npu $arm $OUT/$arm.jsonl $LC $P" > $OUT/$arm.jobs
  case $v in
    cap)  envs="ND_NOPIPE=1 ND_HMX_NHVX=1 ND_STALE=1"; reps=5 ;;
    self) envs="ND_NOPIPE=1 ND_STALE=1 ND_STALE_SELFTEST=1"; reps=1 ;;
    off)  envs="ND_NOPIPE=1"; reps=8 ;;
    s0)   envs="ND_NOPIPE=1 ND_STALE=1"; reps=8 ;;
    s60)  envs="ND_NOPIPE=1 ND_STALE=1 ND_LINE=out ND_LINE_US=60"; reps=8 ;;
  esac
  say "arm $arm ($v) env '$envs'"
  ND_LANE_ENV="$envs" REPS=$reps LAST_END=$last zsh bench/nd_queue.sh $OUT/$arm.jobs $LOG; rc=$?; last=$(date +%s)
  [ $rc -eq 0 ] || { say "arm $arm: queue rc=$rc; stop"; exit 1; }
  "${PY[@]}" -m bench.nd_probs analyse $OUT/$arm.jsonl > $OUT/$arm.analysis.json 2>&1
  hw=$(grep -o "hwinfo: threads [0-9]*" $OUT/$arm.lane.log | head -1)
  [[ $hw == "hwinfo: threads $DEF" ]] || say "$arm: thread count not $DEF ($hw): arm not valid"
  grep -m1 -E "nd stale: ND_STALE=" $OUT/$arm.lane.log | tee -a $LOG > /dev/null || say "$arm: 'nd stale: ND_STALE=' line MISSING from the lane log (arm void)"
  say "$arm stale lines: $(grep -c 'nd stale: chunks' $OUT/$arm.lane.log)"
  s=$("${PY[@]}" -c "
import json,sys; sys.path.insert(0,'.')
from bench.nd_s135 import arm_stats
print(arm_stats([json.loads(l) for l in open('$OUT/$arm.jsonl')]))")
  say "$arm done: $hw; $s"
done
kill $SAMPLER 2>/dev/null; say "temperature sampler stopped"
"${PY[@]}" -m bench.nd_s177 read $OUT $DEF > $OUT/reading.json 2>&1 || say "scorer bench.nd_s177 not ready or failed: rows kept, score by hand later"
say "$ID done"
