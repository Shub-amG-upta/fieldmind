#!/bin/zsh
# Amendment M9-S178 (reports/nd/m9_cause_prereg.md): quantization x chip. Llama 3.2 3B in Q4_0 and Q8_0 on pin-nopipe, default threads,
# palindromic C4_a D4_a D8_a C8_a | C8_b D8_b D4_b C4_b (C = ND_HMX_NHVX=1), 20 agent prompts x 5, 2-s CPU temperature sampler (own child, stopped
# by pid, no trap). Pushes the Q8_0 file to the board only if it is missing, after checking its sha256 on the laptop and the board's free space.
# Deletes nothing. Scorer bench/nd_s178.py.
#   Q8_GGUF=<path to Llama-3.2-3B-Instruct-Q8_0-pure.gguf> nohup caffeinate -dimsu zsh results/nd/run_m9_s178.sh sm8650|sm8750 > results/nd/m9_s178_<chip>.out 2>&1 < /dev/null &
set -u
cd "${0:A:h}/../.."
CHIP=${1:-sm8650}
case $CHIP in
  sm8650) export ANDROID_SERIAL=${ANDROID_SERIAL:-ab8f6592} COOL_C=35.1; DEF=4; V=v75; ID=M9-S178
          WAIT_FOR=${WAIT_FOR:-"none-xyz"}; OUT=results/nd/m9_s178_sm8650 ;;
  sm8750) export ANDROID_SERIAL=${ANDROID_SERIAL:-1d9c8f40} COOL_C=${COOL_C_SM8750:-42.0}; DEF=6; V=v79; ID=M9-S178
          WAIT_FOR=${WAIT_FOR:-"none-xyz"}; OUT=${M9_S178_OUT:-results/nd/m9_s178_sm8750} ;;   # M9_S178_OUT: the r2 rerun writes to results/nd/m9_s178_sm8750_r2 (unset = unchanged)
  *) echo "usage: run_m9_s178.sh sm8650|sm8750"; exit 2 ;;
esac
export ALLOW_ERRORS=1 ND_DATE_STRING="26 Jul 2024"
mkdir -p $OUT; LOG=$OUT/m9.log
PY=(env -u PYTHONPATH .venv/bin/python)
REQ=reports/data/nd_m9_first20.json; M4=Llama-3.2-3B-Instruct-Q4_0-pure-embq8.gguf; M8=Llama-3.2-3B-Instruct-Q8_0-pure.gguf
Q8SHA=d91f61aba2e998c3fbfb46a4cd0710e8ed4c9b9fca2d4290f6dfc80ad0738fc2; Q8_GGUF=${Q8_GGUF:-$HOME/Downloads/$M8}
B=/data/local/tmp/llm/nd_m3; P=$B/pin-nopipe; L=$HOME/nd-m3-build/pin-nopipe/pkg/llama.cpp; BT=${BT:-results/nd/m9_s171_build.txt}
say() { echo "$(date '+%F %T') $*" | tee -a $LOG; }
say "$ID driver start ($CHIP); waiting for: $WAIT_FOR"
grep -q "^## Amendment M9-S178" reports/nd/m9_cause_prereg.md || { say "$ID not in the pre-registration; stop"; exit 1; }
while pgrep -f "$WAIT_FOR" > /dev/null; do sleep 60; done
[ -s $BT ] && [ -s $HOME/nd-m3-build/pin-nopipe/MANIFEST.sha256 ] && [ -e $L/lib/libggml-htp-$V.so ] || { say "not run: pin-nopipe (with $V) or $BT is not on this laptop; queue moves on"; exit 0; }
LC=$(head -1 $BT | cut -c1-9)
(cd $L && shasum -a 256 -c ../../MANIFEST.sha256 > /dev/null 2>&1) || { say "pin-nopipe fails its manifest; stop"; exit 1; }
[[ "$(adb get-state 2>/dev/null)" == device ]] || { say "$CHIP not connected; stop"; exit 1; }
soc=$(adb shell getprop ro.soc.model < /dev/null | tr -d '\r'); [[ $soc == ${(U)CHIP}* ]] || { say "board is $soc; stop"; exit 1; }
while [[ -n "$(adb shell pidof llama-server llama-eval-callback test-backend-ops genie-t2t-run bev-decide < /dev/null 2>/dev/null | tr -d '\r')" ]]; do say "a board process is running; waiting"; sleep 60; done
free=$(adb shell df -k /data < /dev/null | tail -1 | awk '{print int($4/1024)}'); [ "$free" -gt 500 ] || { say "board free ${free} MB < 500 MB; stop"; exit 1; }
adb shell mkdir -p $P/bin < /dev/null
adb push $L/lib $P/ < /dev/null | tail -1 >> $LOG; adb push $L/bin/llama-server $P/bin/ < /dev/null | tail -1 >> $LOG
bs=$(adb shell "cd $P && find . -type f | sort | xargs sha256sum" < /dev/null | tr -d '\r' | tr -s ' ')
ls_=$(cd $L && { find ./lib -type f; echo ./bin/llama-server; } | sort | xargs shasum -a 256 | tr -s ' ')
[[ "$bs" == "$ls_" ]] || { say "pin-nopipe push: sha256 mismatch; stop"; exit 1; }
ver=$(adb shell "LD_LIBRARY_PATH=$P/lib ADSP_LIBRARY_PATH=$P/lib $P/bin/llama-server --version 2>&1" < /dev/null | grep -o "commit [0-9a-f]*" | head -1)
[[ $ver == "commit $LC"* ]] || { say "pin-nopipe version check failed ($ver, want $LC); stop"; exit 1; }
say "pin-nopipe pushed: $(echo "$ls_" | wc -l | tr -d ' ') files equal by sha256; $ver; board free before push ${free} MB"
DRV=$$; ( while kill -0 $DRV 2>/dev/null; do c=$("${PY[@]}" -m bench.board temp < /dev/null 2>/dev/null | .venv/bin/python -c 'import json,sys; print(json.load(sys.stdin).get("cpu_max_c"))' 2>/dev/null); echo "$(date +%s) ${c:-None}" >> $OUT/temps.tsv; sleep 2; done ) &
SAMPLER=$!; say "temperature sampler started (pid $SAMPLER, every 2 s)"
last=$(( $(date +%s) - 600 ))
G=/data/local/tmp/llm
if [[ -z "$(adb shell "ls $G/$M8 2>/dev/null" < /dev/null | tr -d '\r')" ]]; then
  [ -s "$Q8_GGUF" ] || { say "not run: $M8 is not on the board and not at $Q8_GGUF; queue moves on"; exit 0; }
  ls8=$(shasum -a 256 "$Q8_GGUF" | cut -d' ' -f1); [[ $ls8 == $Q8SHA ]] || { say "laptop $M8 sha256 $ls8 != $Q8SHA; stop"; exit 1; }
  need=$(( $(stat -f %z "$Q8_GGUF") / 1048576 + 500 )); free=$(adb shell df -k /data < /dev/null | tail -1 | awk '{print int($4/1024)}')
  [ "$free" -gt "$need" ] || { say "board free ${free} MB < ${need} MB needed for $M8; stop (nothing deleted)"; exit 1; }
  adb push "$Q8_GGUF" $G/ < /dev/null | tail -1 >> $LOG
  bs8=$(adb shell sha256sum $G/$M8 < /dev/null | tr -d '\r' | cut -d' ' -f1); [[ $bs8 == $Q8SHA ]] || { say "board $M8 sha256 mismatch after push; stop"; exit 1; }
  say "$M8 pushed and checked on the board (sha256 equal)"
fi
for spec in "C4_a cap 4" "D4_a def 4" "D8_a def 8" "C8_a cap 8" "C8_b cap 8" "D8_b def 8" "D4_b def 4" "C4_b cap 4"; do
  arm=${spec%% *}; rest=${spec#* }; v=${rest%% *}; q=${rest#* }; [[ $q == 8 ]] && MODEL=$M8 || MODEL=$M4
  [ -s $OUT/$arm.jsonl ] && { say "arm $arm: done before, skipped"; continue; }
  h=$(date +%H%M); while [ $h -ge 2020 ] && [ $h -lt 2100 ]; do sleep 60; h=$(date +%H%M); done   # board midnight window
  print "probs $REQ $MODEL npu $arm $OUT/$arm.jsonl $LC $P" > $OUT/$arm.jobs
  envs=""; reps=5; [[ $v == cap ]] && envs="ND_HMX_NHVX=1"
  say "arm $arm ($v, $MODEL) env '$envs'"
  ND_LANE_ENV="$envs" REPS=$reps LAST_END=$last zsh bench/nd_queue.sh $OUT/$arm.jobs $LOG; rc=$?; last=$(date +%s)
  [ $rc -eq 0 ] || { say "arm $arm: queue rc=$rc; stop"; exit 1; }
  "${PY[@]}" -m bench.nd_probs analyse $OUT/$arm.jsonl > $OUT/$arm.analysis.json 2>&1
  hw=$(grep -o "hwinfo: threads [0-9]*" $OUT/$arm.lane.log | head -1)
  [[ $hw == "hwinfo: threads $DEF" ]] || say "$arm: thread count not $DEF ($hw): arm not valid"
  grep -m1 -E "nd s171:" $OUT/$arm.lane.log | tee -a $LOG > /dev/null || say "$arm: 'nd s171:' line MISSING from the lane log (arm void)"
  s=$("${PY[@]}" -c "
import json,sys; sys.path.insert(0,'.')
from bench.nd_s135 import arm_stats
print(arm_stats([json.loads(l) for l in open('$OUT/$arm.jsonl')]))")
  say "$arm done: $hw; $s"
done
kill $SAMPLER 2>/dev/null; say "temperature sampler stopped"
"${PY[@]}" -m bench.nd_s178 read $OUT $DEF > $OUT/reading.json 2>&1 || say "scorer failed: rows kept"
say "$ID done"
