#!/bin/zsh
# Task #6c / amendment M9-S6c2: run_6c_sm8650.sh with G's fixed #6a harness (63ec5dac9 on 55dac3750), perf cases included.
# Waits for G's tarball (AirDrop to ~/Downloads), checks its sha256 (TASKS 08:05) and that it holds only llama.cpp/...
# paths, unpacks it into a new folder, checks every file against results/nd/m9_opaudit2/6afix_package_files.sha256, then
# pushes to a NEW board folder (pin-6afix) and checks board against laptop. Arms D_a T1_a T1_b D_b (D = default HVX
# threads, T1 = GGML_HEXAGON_NHVX=1), per operation group (GROUP_MIN minutes each). Never deletes anything.
#   nohup caffeinate -dimsu zsh results/nd/run_6c2_sm8650.sh > results/nd/6c2.out 2>&1 < /dev/null &
set -u
cd "${0:A:h}/../.."
export ANDROID_SERIAL=${ANDROID_SERIAL:-ab8f6592}
TARBALL=${TARBALL:-$HOME/Downloads/pin-6afix-63ec5dac9-pkg.tar.gz}; TAR_SHA=95ee5545c197aa88a5c0a4535d8aa39d48eabba4dacce60daf845daff4436153
UNPACK=$HOME/nd-m3-build/pin-6afix-s/pkg; PKG=$UNPACK/llama.cpp; FILES_SHA=$PWD/results/nd/m9_opaudit2/6afix_package_files.sha256; BACKEND=${BACKEND:-HTP0}; REPS=${REPS:-10}
OUT=results/nd/m9_opaudit2_sm8650; mkdir -p $OUT; LOG=$OUT/m9.log; P=/data/local/tmp/llm/nd_m3/pin-6afix
PY=(env -u PYTHONPATH .venv/bin/python)
say() { echo "$(date '+%F %T') $*" | tee -a $LOG; }
temp() { "${PY[@]}" -m bench.board temp < /dev/null 2>/dev/null | .venv/bin/python -c 'import json,sys; print(json.load(sys.stdin)["cpu_max_c"])'; }
cool() { local c; while true; do c=$(temp); now=$(date +%s); [[ -n $c && $c != None ]] && [ $((now-$1)) -ge 600 ] && awk "BEGIN{exit !($c <= 35.1)}" && break; sleep 30; done; say "cooled to $c C"; }
say "M9-S6c2 driver start"
grep -q '^## Amendment M9-S6c2' reports/nd/m9_cause_prereg.md || { say "M9-S6c2 not in the pre-registration; stop"; exit 1; }
[ -s $FILES_SHA ] || { say "per-file checksums missing ($FILES_SHA); stop"; exit 1; }
if [ ! -x $PKG/bin/test-backend-ops ]; then
  say "waiting for $TARBALL"
  until [ -s $TARBALL ] && [ "$(shasum -a 256 $TARBALL | cut -d' ' -f1)" = $TAR_SHA ]; do sleep 30; done
  say "tarball sha256 ok ($TAR_SHA)"
  bad=$(tar -tzf $TARBALL | grep -vE '^(\./)?llama\.cpp(/|$)' | head -3); trav=$(tar -tzf $TARBALL | grep -E '(^/|(^|/)\.\.(/|$))' | head -3)
  [[ -z $bad && -z $trav ]] || { say "tarball holds unexpected paths: $bad $trav; stop"; exit 1; }
  [ -e $UNPACK ] && { say "$UNPACK exists but has no test-backend-ops; stop (nothing deleted)"; exit 1; }
  mkdir -p $UNPACK && tar -xzf $TARBALL -C $UNPACK || { say "unpack failed; stop"; exit 1; }
fi
( cd $UNPACK && shasum -a 256 -c $FILES_SHA > /dev/null ) || { say "package files differ from $FILES_SHA; stop"; exit 1; }
want=$(awk '{print $2}' $FILES_SHA | grep -E '^llama\.cpp/(lib/|bin/test-backend-ops$)' | sort); have=$(cd $UNPACK && { find llama.cpp/lib -type f; echo llama.cpp/bin/test-backend-ops; } | sort)
[[ "$want" == "$have" ]] || { say "package file list differs from $FILES_SHA; stop"; exit 1; }
say "package: $(echo "$have" | wc -l | tr -d ' ') files equal to G's checksums"
[ -x $PKG/bin/test-backend-ops ] && [ -e $PKG/lib/libggml-htp-v75.so ] || { say "package incomplete at $PKG; stop"; exit 1; }
while pgrep -f "run_m9_s31.sh|run_speed_sm8650.sh|run_6c_sm8650.sh|run_m9_s8.sh|run_a9c_cpu.sh|run_12_sm8650.sh|run_h5_npu.sh" > /dev/null; do sleep 60; done
adb shell "[ -e $P ]" < /dev/null && { say "board folder $P exists; stop (nothing deleted or overwritten)"; exit 1; }
while [[ -n "$(adb shell pidof llama-server < /dev/null 2>/dev/null | tr -d '\r')" ]]; do say "a llama-server is running; waiting"; sleep 60; done
soc=$(adb shell getprop ro.soc.model < /dev/null | tr -d '\r'); [[ $soc == SM8650* ]] || { say "board is $soc; stop"; exit 1; }
need=$(du -sk $PKG/lib $PKG/bin/test-backend-ops | awk '{s+=$1} END {print int(s/1024)+50}')
free=$(adb shell df -k /data < /dev/null | tail -1 | awk '{print int($4/1024)}')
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
GROUP_MIN=${GROUP_MIN:-45}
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
ARMS_=($OUT/D_a.txt $OUT/T1_a.txt $OUT/T1_b.txt $OUT/D_b.txt); OLD=results/nd/m9_opaudit_sm8650
"${PY[@]}" -m bench.nd_opaudit summarise $ARMS_ --common > $OUT/summary.json 2>&1
"${PY[@]}" -m bench.nd_opaudit summarise $ARMS_ --exclude-cases-in $OLD/D_a.txt $OLD/T1_a.txt $OLD/T1_b.txt $OLD/D_b.txt > $OUT/summary_new_cases.json 2>&1
say "M9-S6c2 done"
