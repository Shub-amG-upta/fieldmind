#!/bin/zsh
# Task #6b / amendment M9-26: the #6a repeat mode (test-backend-ops repeat, patch 55dac3750) on the SM8750 NPU (v79).
# Adapted from Shubham's run_6c_sm8650.sh (same arms and groups).
# Needs G's #6a build: $PKG/bin/test-backend-ops and $PKG/lib (with libggml-htp-v75.so), and $PKG/../files.sha256 if
# G ships one. Waits for the SM8650 queue (M9-22, M9-13 resume, M9-S8). Arms D_a T1_a T1_b D_b (D = default HVX threads,
# T1 = GGML_HEXAGON_NHVX=1), each run per operation group (GROUP_MIN minutes each). Never deletes anything.
#   PKG=~/nd-m3-build/pin-6a/pkg/llama.cpp nohup caffeinate -dimsu zsh results/nd/run_6c_sm8650.sh > results/nd/6c.out 2>&1 < /dev/null &
set -u
cd "${0:A:h}/../.."
export ANDROID_SERIAL=${ANDROID_SERIAL:-1d9c8f40}
PKG=${PKG:-$HOME/nd-m3-build/pin-repeat/pkg/llama.cpp}; BACKEND=${BACKEND:-HTP0}; REPS=${REPS:-10}
OUT=results/nd/m9_opaudit_sm8750; mkdir -p $OUT; LOG=$OUT/m9.log; P=/data/local/tmp/llm/nd_m3/pin-6a
PY=(env -u PYTHONPATH .venv/bin/python)
say() { echo "$(date '+%F %T') $*" | tee -a $LOG; }
temp() { "${PY[@]}" -m bench.board temp < /dev/null 2>/dev/null | .venv/bin/python -c 'import json,sys; print(json.load(sys.stdin)["cpu_max_c"])'; }
cool() { local c; while true; do c=$(temp); now=$(date +%s); [[ -n $c && $c != None ]] && [ $((now-$1)) -ge 600 ] && awk "BEGIN{exit !($c <= 36.0)}" && break; sleep 30; done; say "cooled to $c C"; }
say "M9-26 driver start"
grep -q '^## Amendment M9-26' reports/nd/m9_cause_prereg.md || { say "M9-26 not in the pre-registration; stop"; exit 1; }
[ -x $PKG/bin/test-backend-ops ] && [ -e $PKG/lib/libggml-htp-v79.so ] || { say "package incomplete at $PKG; stop"; exit 1; }
while pgrep -f "results/nd/run_m9_2[45].sh|results/nd/run_m9_27.sh|results/nd/run_m9_27_29.sh" > /dev/null; do sleep 60; done
while [[ -n "$(adb shell pidof llama-server < /dev/null 2>/dev/null | tr -d '\r')" ]]; do say "a llama-server is running; waiting"; sleep 60; done
soc=$(adb shell getprop ro.soc.model < /dev/null | tr -d '\r'); [[ $soc == SM8750* ]] || { say "board is $soc; stop"; exit 1; }
need=$(du -sk $PKG/lib $PKG/bin/test-backend-ops | awk '{s+=$1} END {print int(s/1024)+50}')
free=$(adb shell df -k /data < /dev/null | tail -1 | awk '{print int($4/1024)}')
if [ "$free" -le "$need" ] && adb shell "[ -d /data/local/tmp/llm/nd_m3/pin-sreadback ]" < /dev/null; then adb shell "rm -r /data/local/tmp/llm/nd_m3/pin-sreadback" < /dev/null; say "deleted pin-sreadback (M9-23 F1, finished; human standing OK)"; free=$(adb shell df -k /data < /dev/null | tail -1 | awk '{print int($4/1024)}'); fi
say "board free ${free} MB, need about ${need} MB"; [ "$free" -gt "$need" ] || { say "not enough space; stop (nothing deleted)"; exit 1; }
adb shell mkdir -p $P/bin < /dev/null
adb push $PKG/lib $P/ < /dev/null | tail -1 | tee -a $LOG; adb push $PKG/bin/test-backend-ops $P/bin/ < /dev/null | tail -1 | tee -a $LOG
bs=$(adb shell "cd $P && find . -type f | sort | xargs sha256sum" < /dev/null | tr -d '\r' | tr -s ' ')
ls_=$(cd $PKG && { find ./lib -type f; echo ./bin/test-backend-ops; } | sort | xargs shasum -a 256 | tr -s ' ')
[[ "$bs" == "$ls_" ]] || { say "push: sha256 mismatch; stop"; exit 1; }
say "pushed $(echo "$ls_" | wc -l | tr -d ' ') files, equal by sha256"
last=$(( $(date +%s) - 600 ))
# Operation groups, one invocation each (G's advice, TASKS #6a status 21:30: a long run crashed on Metal), each capped
# at GROUP_MIN minutes. The arm file is the concatenation of its groups' output.
GROUPS_=(MUL_MAT FLASH_ATTN_EXT MUL_MAT_ID "ADD,MUL,RMS_NORM,ROPE,SOFT_MAX,GET_ROWS,CPY,CONT,SCALE,SILU,SWIGLU,SET_ROWS")
GROUP_MIN=${GROUP_MIN:-30}
for arm in D_a T1_a T1_b D_b; do
  [ -s $OUT/$arm.txt ] && grep -q "^ARM_END" $OUT/$arm.txt && { say "arm $arm done before, skipped"; continue; }
  case ${arm%_*} in D) envs="";; T1) envs="GGML_HEXAGON_NHVX=1";; esac
  cool $last; say "arm $arm env '$envs' start, temp $(temp)"
  : > $OUT/$arm.txt
  for g in $GROUPS_; do
    adb shell "cd $P && $envs LD_LIBRARY_PATH=$P/lib ADSP_LIBRARY_PATH=$P/lib timeout $((GROUP_MIN*60)) ./bin/test-backend-ops repeat -b $BACKEND -r $REPS -o $g > $P/$arm.part.txt 2>&1; echo GROUP_END $g rc=\$? >> $P/$arm.part.txt" < /dev/null
    adb pull $P/$arm.part.txt $OUT/$arm.part.txt < /dev/null > /dev/null; cat $OUT/$arm.part.txt >> $OUT/$arm.txt; rm -f $OUT/$arm.part.txt
    say "arm $arm group $g: $(grep '^GROUP_END' $OUT/$arm.txt | tail -1), REPEAT lines so far $(grep -c '^REPEAT' $OUT/$arm.txt)"
  done
  echo "ARM_END" >> $OUT/$arm.txt; last=$(date +%s)
  say "arm $arm end, temp $(temp)"
done
"${PY[@]}" -m bench.nd_opaudit summarise $OUT/D_a.txt $OUT/T1_a.txt $OUT/T1_b.txt $OUT/D_b.txt > $OUT/summary.json 2>&1
say "M9-26 done"
