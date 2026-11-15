#!/bin/zsh
# Amendment M9-S6c3: 500 runs per case of 8 MUL_MAT cases ({q4_0,q2_K,q4_K,q5_K} x {n=5,8}, m=4096, k=14336) at default
# threads and at 1 thread, SM8650, G's fixed #6a package (already on the board, checked by sha256). Never deletes anything.
#   nohup caffeinate -dimsu zsh results/nd/run_6c3_sm8650.sh > results/nd/6c3.out 2>&1 < /dev/null &
set -u
cd "${0:A:h}/../.."
export ANDROID_SERIAL=${ANDROID_SERIAL:-ab8f6592}
OUT=results/nd/m9_opaudit3_sm8650; mkdir -p $OUT; LOG=$OUT/m9.log; P=/data/local/tmp/llm/nd_m3/pin-6afix
PKG=$HOME/nd-m3-build/pin-6afix-s/pkg/llama.cpp
FILTER='type_a=(q4_0|q2_K|q4_K|q5_K),type_b=f32,m=4096,n=(5|8),k=14336,'
PY=(env -u PYTHONPATH .venv/bin/python)
say() { echo "$(date '+%F %T') $*" | tee -a $LOG; }
temp() { "${PY[@]}" -m bench.board temp < /dev/null 2>/dev/null | .venv/bin/python -c 'import json,sys; print(json.load(sys.stdin)["cpu_max_c"])'; }
cool() { local c; while true; do c=$(temp); now=$(date +%s); [[ -n $c && $c != None ]] && [ $((now-$1)) -ge 600 ] && awk "BEGIN{exit !($c <= 35.1)}" && break; sleep 30; done; say "cooled to $c C"; }
DEADLINE=$(date -j -f '%Y-%m-%d %H:%M:%S' '2026-11-17 12:00:00' +%s)
say "M9-S6c3 driver start; waiting for the gate stage 1 drivers"
grep -q '^## Amendment M9-S6c3' reports/nd/m9_cause_prereg.md || { say "M9-S6c3 not in the pre-registration; stop"; exit 1; }
while pgrep -f "run_stage1_sm8650.sh|run_stage1b_sm8650.sh|queue_energy_sm8650.sh|run_energy2_sm8650.sh" > /dev/null; do sleep 60; done
while [[ -n "$(adb shell pidof llama-server < /dev/null 2>/dev/null | tr -d '\r')" ]]; do say "a llama-server is running; waiting"; sleep 60; done
soc=$(adb shell getprop ro.soc.model < /dev/null | tr -d '\r'); [[ $soc == SM8650* ]] || { say "board is $soc; stop"; exit 1; }
for f in bin/test-backend-ops lib/libggml-htp-v75.so lib/libggml-hexagon.so; do
  b=$(adb shell sha256sum $P/$f < /dev/null | cut -d' ' -f1); l=$(shasum -a 256 $PKG/$f | cut -d' ' -f1)
  [[ -n $b && $b == $l ]] || { say "$f on the board differs from the laptop package; stop"; exit 1; }
done
say "package checked by sha256"
run_tbo() {   # env reps outfile
  adb shell "cd $P && $1 LD_LIBRARY_PATH=$P/lib ADSP_LIBRARY_PATH=$P/lib timeout 2700 ./bin/test-backend-ops repeat -b HTP0 -r $2 -o MUL_MAT -p '$FILTER' > $P/s6c3.part.txt 2>&1; echo GROUP_END rc=\$? >> $P/s6c3.part.txt" < /dev/null
  adb pull $P/s6c3.part.txt $3 < /dev/null > /dev/null
}
run_tbo "" 2 $OUT/probe.txt
n=$(grep -c '^REPEAT MUL_MAT' $OUT/probe.txt); say "validity probe: $n REPEAT lines, $(grep '^GROUP_END' $OUT/probe.txt)"
[ $n -eq 8 ] || { say "the filter did not select exactly the 8 cases; stop (nothing read)"; exit 1; }
last=$(( $(date +%s) - 600 ))
for arm in D_a T1_a T1_b D_b; do
  [ -s $OUT/$arm.txt ] && grep -q '^GROUP_END' $OUT/$arm.txt && { say "arm $arm done before, skipped"; continue; }
  [ $(date +%s) -lt $DEADLINE ] || { say "deadline: $arm not run"; break; }
  case ${arm%_*} in D) envs="";; T1) envs="GGML_HEXAGON_NHVX=1";; esac
  cool $last; say "arm $arm env '$envs' start, temp $(temp)"
  run_tbo "$envs" 250 $OUT/$arm.txt; last=$(date +%s)
  say "arm $arm end: $(grep '^GROUP_END' $OUT/$arm.txt), REPEAT lines $(grep -c '^REPEAT MUL_MAT' $OUT/$arm.txt), NONDET $(grep -c NONDETERMINISTIC $OUT/$arm.txt), temp $(temp)"
done
"${PY[@]}" -m bench.nd_opaudit rates $OUT/D_a.txt $OUT/T1_a.txt $OUT/T1_b.txt $OUT/D_b.txt > $OUT/rates.json 2>&1
say "M9-S6c3 done"
