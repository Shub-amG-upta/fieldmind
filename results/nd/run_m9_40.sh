#!/bin/zsh
# Amendment M9-40: 500 runs per case of 4 Q4_0 MUL_MAT cases (m=4096, k=14336, n=3,4,5,8: either side of the HMX
# switch) at default threads and at 1 thread, SM8750. Adapted from Shubham's run_6c3_sm8650.sh. Package already on the
# board (M9-30), checked by sha256. Never deletes anything.
#   nohup caffeinate -dimsu zsh results/nd/run_m9_40.sh > results/nd/m9_40.out 2>&1 < /dev/null &
set -u
cd "${0:A:h}/../.."
export ANDROID_SERIAL=1d9c8f40
OUT=results/nd/m9_opaudit4_sm8750; mkdir -p $OUT; LOG=$OUT/m9.log; P=/data/local/tmp/llm/nd_m3/pin-6afix
PKG=$HOME/nd-m3-build/pin-repeatfix/pkg/llama.cpp
FILTER='type_a=q4_0,type_b=f32,m=4096,n=(3|4|5|8),k=14336,'
PY=(env -u PYTHONPATH .venv/bin/python)
say() { echo "$(date '+%F %T') $*" | tee -a $LOG; }
temp() { "${PY[@]}" -m bench.board temp < /dev/null 2>/dev/null | .venv/bin/python -c 'import json,sys; print(json.load(sys.stdin)["cpu_max_c"])'; }
cool() { local c; while true; do c=$(temp); now=$(date +%s); [[ -n $c && $c != None ]] && [ $((now-$1)) -ge 600 ] && awk "BEGIN{exit !($c <= 36.0)}" && break; sleep 30; done; say "cooled to $c C"; }
DEADLINE=$(date -j -f '%Y-%m-%d %H:%M:%S' '2026-11-17 12:00:00' +%s)
say "M9-40 driver start"
grep -q '^## Amendment M9-40' reports/nd/m9_cause_prereg.md || { say "M9-40 not in the pre-registration; stop"; exit 1; }
[[ "$(adb get-state 2>/dev/null)" == device ]] || { say "SM8750 not connected; stop"; exit 1; }
while [[ -n "$(adb shell pidof llama-server < /dev/null 2>/dev/null | tr -d '\r')" ]]; do say "a llama-server is running; waiting"; sleep 60; done
soc=$(adb shell getprop ro.soc.model < /dev/null | tr -d '\r'); [[ $soc == SM8750* ]] || { say "board is $soc; stop"; exit 1; }
for f in bin/test-backend-ops lib/libggml-htp-v79.so lib/libggml-hexagon.so; do
  b=$(adb shell sha256sum $P/$f < /dev/null | cut -d' ' -f1); l=$(shasum -a 256 $PKG/$f | cut -d' ' -f1)
  [[ -n $b && $b == $l ]] || { say "$f on the board differs from the laptop package; stop"; exit 1; }
done
say "package checked by sha256"
run_tbo() {   # env reps outfile
  adb shell "cd $P && $1 LD_LIBRARY_PATH=$P/lib ADSP_LIBRARY_PATH=$P/lib timeout 2700 ./bin/test-backend-ops repeat -b HTP0 -r $2 -o MUL_MAT -p '$FILTER' > $P/m940.part.txt 2>&1; echo GROUP_END rc=\$? >> $P/m940.part.txt" < /dev/null
  adb pull $P/m940.part.txt $3 < /dev/null > /dev/null
}
run_tbo "" 2 $OUT/probe.txt
n=$(grep -c '^REPEAT MUL_MAT' $OUT/probe.txt); say "validity probe: $n REPEAT lines, $(grep '^GROUP_END' $OUT/probe.txt)"
[ $n -eq 4 ] || { say "the filter did not select exactly the 4 cases; stop (nothing read)"; exit 1; }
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
say "M9-40 done"
