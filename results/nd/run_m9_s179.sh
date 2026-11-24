#!/bin/zsh
# Amendment M9-S179 (reports/nd/m9_cause_prereg.md): weight format x model x chip. Models in this order: gem = gemma-3-1b-it-qat (Q4_0, Q8_0, F16),
# qw3 = Qwen3-1.7B (Q4_0, Q8_0), qw05 = Qwen2.5-0.5B-Instruct (Q4_0, Q8_0); per model the palindromic arms of bench/nd_s179.arm_names (C = ND_HMX_NHVX=1,
# D = default), 20 agent prompts x 5, pin-nopipe, default threads, 2-s CPU temperature sampler (own child, stopped by pid, no trap).
# Board space: it pushes a missing file only after checking its sha256 (laptop and board); if space is short it removes ONLY files of this study's own
# list (Q8_0 / F16 files pushed by M9-S178 / S179) whose laptop copy has the registered sha256. Q4_0 files and everything else are never touched.
#   nohup caffeinate -dimsu zsh results/nd/run_m9_s179.sh sm8650|sm8750 > results/nd/m9_s179_<chip>.out 2>&1 < /dev/null &
set -u
cd "${0:A:h}/../.."
CHIP=${1:-sm8650}
case $CHIP in
  sm8650) export ANDROID_SERIAL=${ANDROID_SERIAL:-ab8f6592} COOL_C=35.1; DEF=4; V=v75; ID=M9-S179
          WAIT_FOR=${WAIT_FOR:-"none-xyz"}; OUT=results/nd/m9_s179_sm8650 ;;
  sm8750) export ANDROID_SERIAL=${ANDROID_SERIAL:-1d9c8f40} COOL_C=${COOL_C_SM8750:-42.0}; DEF=6; V=v79; ID=M9-S179
          WAIT_FOR=${WAIT_FOR:-"none-xyz"}; OUT=results/nd/m9_s179_sm8750 ;;
  *) echo "usage: run_m9_s179.sh sm8650|sm8750"; exit 2 ;;
esac
export ALLOW_ERRORS=1 ND_DATE_STRING="26 Jul 2024"
mkdir -p $OUT; LOG=$OUT/m9.log
PY=(env -u PYTHONPATH .venv/bin/python)
REQ=reports/data/nd_m9_first20.json
B=/data/local/tmp/llm/nd_m3; P=$B/pin-nopipe; L=$HOME/nd-m3-build/pin-nopipe/pkg/llama.cpp; BT=${BT:-results/nd/m9_s171_build.txt}
say() { echo "$(date '+%F %T') $*" | tee -a $LOG; }
say "$ID driver start ($CHIP); waiting for: $WAIT_FOR"
grep -q "^## Amendment M9-S179" reports/nd/m9_cause_prereg.md || { say "$ID not in the pre-registration; stop"; exit 1; }
while pgrep -f "$WAIT_FOR" > /dev/null; do sleep 60; done
[ -s $BT ] && [ -s $HOME/nd-m3-build/pin-nopipe/MANIFEST.sha256 ] && [ -e $L/lib/libggml-htp-$V.so ] || { say "not run: pin-nopipe (with $V) or $BT is not on this laptop; queue moves on"; exit 0; }
LC=$(head -1 $BT | cut -c1-9)
(cd $L && shasum -a 256 -c ../../MANIFEST.sha256 > /dev/null 2>&1) || { say "pin-nopipe fails its manifest; stop"; exit 1; }
[[ "$(adb get-state 2>/dev/null)" == device ]] || { say "$CHIP not connected; stop"; exit 1; }
soc=$(adb shell getprop ro.soc.model < /dev/null | tr -d '\r'); [[ $soc == ${(U)CHIP}* ]] || { say "board is $soc; stop"; exit 1; }
while [[ -n "$(adb shell pidof llama-server llama-eval-callback test-backend-ops genie-t2t-run < /dev/null 2>/dev/null | tr -d '\r')" ]]; do say "a board process is running; waiting"; sleep 60; done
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
G=/data/local/tmp/llm
LAPTOP_DIRS=($HOME/fieldmind-build/gguf $HOME/Downloads "/Volumes/NO NAME/fieldmind_models")
OWN=(Llama-3.2-3B-Instruct-Q8_0-pure.gguf gemma-3-1b-it-qat-Q8_0-pure.gguf gemma-3-1b-it-qat-F16.gguf Qwen3-1.7B-Q8_0-pure.gguf Qwen2.5-0.5B-Instruct-Q8_0-pure.gguf)
want_sha() { "${PY[@]}" -c "import sys; from bench.board import CANDIDATES as C; print(C[sys.argv[1]])" $1; }
laptop_copy() { local n=$1 s=$2 d; for d in $LAPTOP_DIRS; do [ -s "$d/$n" ] && [[ "$(shasum -a 256 "$d/$n" | cut -d' ' -f1)" == $s ]] && { echo "$d/$n"; return 0; }; done; return 1; }
board_free() { adb shell df -k /data < /dev/null | tail -1 | awk '{print int($4/1024)}'; }
ensure() {   # ensure the board has file $1 with the registered sha256; push it (making room from OWN files if needed)
  local n=$1 s; s=$(want_sha $n) || { say "$n is not in bench.board.CANDIDATES; stop"; return 1; }
  if [[ "$(adb shell "sha256sum $G/$n 2>/dev/null" < /dev/null | tr -d '\r' | cut -d' ' -f1)" == $s ]]; then say "$n on the board, sha256 equal"; return 0; fi
  local src; src=$(laptop_copy $n $s) || { say "$n: no laptop copy with sha256 $s; stop"; return 1; }
  local need=$(( $(stat -f %z "$src") / 1048576 + 600 )) o oc
  for o in $OWN; do
    [ "$(board_free)" -gt "$need" ] && break
    [[ $o == $n ]] && continue
    [[ -n "$(adb shell "ls $G/$o 2>/dev/null" < /dev/null | tr -d '\r')" ]] || continue
    oc=$(laptop_copy $o $(want_sha $o)) || { say "not removing $o: no verified laptop copy"; continue; }
    adb shell rm $G/$o < /dev/null && say "removed $o from the board for space (verified laptop copy: $oc)"
  done
  [ "$(board_free)" -gt "$need" ] || { say "board free $(board_free) MB < ${need} MB for $n even after removing own files; stop"; return 1; }
  adb push "$src" $G/ < /dev/null | tail -1 >> $LOG
  [[ "$(adb shell sha256sum $G/$n < /dev/null | tr -d '\r' | cut -d' ' -f1)" == $s ]] || { say "$n: board sha256 mismatch after push; stop"; return 1; }
  say "$n pushed and checked on the board (sha256 equal)"
}
typeset -A F4 F8 FH
F4[gem]=gemma-3-1b-it-qat-Q4_0-pure-embq8.gguf; F8[gem]=gemma-3-1b-it-qat-Q8_0-pure.gguf; FH[gem]=gemma-3-1b-it-qat-F16.gguf
F4[qw3]=Qwen3-1.7B-Q4_0-pure-embq8.gguf;        F8[qw3]=Qwen3-1.7B-Q8_0-pure.gguf
F4[qw05]=Qwen2.5-0.5B-Instruct-Q4_0-pure-embq8.gguf; F8[qw05]=Qwen2.5-0.5B-Instruct-Q8_0-pure.gguf
last=$(( $(date +%s) - 600 ))
for mk in gem qw3 qw05; do
  case $mk in gem) codes=48h ;; *) codes=48 ;; esac
  MOUT=$OUT/$mk; mkdir -p $MOUT
  ok=1
  for c in 4 8 h; do
    [[ $codes == *$c* ]] || continue
    case $c in 4) f=${F4[$mk]} ;; 8) f=${F8[$mk]} ;; h) f=${FH[$mk]} ;; esac
    if [[ $c == 4 ]]; then [[ -n "$(adb shell "ls $G/$f 2>/dev/null" < /dev/null | tr -d '\r')" ]] || { say "$f (Q4_0) is not on the board; model $mk skipped"; ok=0; }
    else ensure $f || ok=0; fi
  done
  [ $ok -eq 1 ] || { say "model $mk skipped (files not ready); next model"; continue; }
  for arm in $("${PY[@]}" -c "from bench.nd_s179 import arm_names; print(' '.join(arm_names('$codes')))"); do
    c=${arm[2]}; kind=${arm[1]}
    case $c in 4) MODEL=${F4[$mk]} ;; 8) MODEL=${F8[$mk]} ;; h) MODEL=${FH[$mk]} ;; esac
    [ -s $MOUT/$arm.jsonl ] && { say "$mk $arm: done before, skipped"; continue; }
    h=$(date +%H%M); while [ $h -ge 2020 ] && [ $h -lt 2100 ]; do sleep 60; h=$(date +%H%M); done   # board midnight window
    print "probs $REQ $MODEL npu $arm $MOUT/$arm.jsonl $LC $P" > $MOUT/$arm.jobs
    envs=""; [[ $kind == C ]] && envs="ND_HMX_NHVX=1"
    say "$mk arm $arm ($MODEL) env '$envs'"
    ND_LANE_ENV="$envs" REPS=5 LAST_END=$last zsh bench/nd_queue.sh $MOUT/$arm.jobs $LOG; rc=$?; last=$(date +%s)
    [ $rc -eq 0 ] || { say "$mk arm $arm: queue rc=$rc; stop"; exit 1; }
    "${PY[@]}" -m bench.nd_probs analyse $MOUT/$arm.jsonl > $MOUT/$arm.analysis.json 2>&1
    hw=$(grep -o "hwinfo: threads [0-9]*" $MOUT/$arm.lane.log | head -1)
    [[ $hw == "hwinfo: threads $DEF" ]] || say "$mk $arm: thread count not $DEF ($hw): arm not valid"
    s=$("${PY[@]}" -c "
import json,sys; sys.path.insert(0,'.')
from bench.nd_s135 import arm_stats
print(arm_stats([json.loads(l) for l in open('$MOUT/$arm.jsonl')]))")
    say "$mk $arm done: $hw; $s"
  done
  "${PY[@]}" -m bench.nd_s179 read $MOUT $DEF $codes > $MOUT/reading.json 2>&1 || say "$mk: scorer failed, rows kept"
  say "$mk reading: $("${PY[@]}" -c "import json; print(json.load(open('$MOUT/reading.json')).get('reading'))" 2>&1)"
done
kill $SAMPLER 2>/dev/null; say "temperature sampler stopped"
say "$ID done"
