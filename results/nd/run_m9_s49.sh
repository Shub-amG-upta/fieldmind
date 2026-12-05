#!/bin/zsh
# Amendment M9-S49 (#24): 500 runs per case of the 20 MUL_MAT_CHAIN cases at default threads and at 1 thread, on one
# board. Package pin-s24chain (G's build of e5b5ecbc0), checked by sha256 against results/nd/pin-s24chain.sha256.
# Never pushes or deletes anything on the board.
#   nohup caffeinate -dimsu zsh results/nd/run_m9_s49.sh sm8650 > results/nd/m9_s49_sm8650.out 2>&1 < /dev/null &
set -u
cd "${0:A:h}/../.."
BOARD=${1:-}
case $BOARD in
  sm8650) export ANDROID_SERIAL=${ANDROID_SERIAL:-ab8f6592}; SOC=SM8650; HTP=v75; TMAX=35.1; WAITFOR="run_m9_s4[4568].sh|run_m9_s45.sh";;
  sm8750) export ANDROID_SERIAL=${ANDROID_SERIAL:-1d9c8f40}; SOC=SM8750; HTP=v79; TMAX=36.0; WAITFOR="run_m9_44.sh|run_m9_s46.sh";;
  *) echo "usage: run_m9_s49.sh sm8650|sm8750"; exit 2;;
esac
OUT=results/nd/m9_chain_$BOARD; mkdir -p $OUT; LOG=$OUT/m9.log; P=/data/local/tmp/llm/nd_m3/pin-s24chain
SUMS=results/nd/pin-s24chain.sha256
PY=(env -u PYTHONPATH .venv/bin/python)
say() { echo "$(date '+%F %T') $*" | tee -a $LOG; }
temp() { "${PY[@]}" -m bench.board temp < /dev/null 2>/dev/null | .venv/bin/python -c 'import json,sys; print(json.load(sys.stdin)["cpu_max_c"])'; }
cool() { local c; while true; do c=$(temp); now=$(date +%s); [[ -n $c && $c != None ]] && [ $((now-$1)) -ge 600 ] && awk "BEGIN{exit !($c <= $TMAX)}" && break; sleep 30; done; say "cooled to $c C"; }
DEADLINE=$(date -j -f '%Y-%m-%d %H:%M:%S' '2026-11-20 12:00:00' +%s)
say "M9-S49 driver start ($BOARD); waiting for earlier drivers ($WAITFOR) and any llama-server"
grep -q '^## Amendment M9-S49' reports/nd/m9_cause_prereg.md || { say "M9-S49 not in the pre-registration; stop"; exit 1; }
[ -s $SUMS ] || { say "$SUMS missing (G commits it with the build); stop"; exit 1; }
while pgrep -f "$WAITFOR" > /dev/null; do sleep 60; done
while [[ -n "$(adb shell pidof llama-server test-backend-ops < /dev/null 2>/dev/null | tr -d '\r')" ]]; do say "a llama-server or test-backend-ops is running; waiting"; sleep 60; done
soc=$(adb shell getprop ro.soc.model < /dev/null | tr -d '\r'); [[ $soc == $SOC* ]] || { say "board is $soc, expected $SOC; stop"; exit 1; }
for f in bin/test-backend-ops lib/libggml-hexagon.so lib/libggml-htp-$HTP.so; do
  b=$(adb shell sha256sum $P/$f < /dev/null | cut -d' ' -f1); l=$(awk -v f="$f" '$2==f || $2=="./"f {print $1}' $SUMS)
  [[ -n $b && -n $l && $b == $l ]] || { say "$f: board '$b' vs $SUMS '$l'; stop"; exit 1; }
done
say "package checked by sha256"
run_tbo() {   # env reps outfile
  adb shell "cd $P && $1 LD_LIBRARY_PATH=$P/lib ADSP_LIBRARY_PATH=$P/lib timeout 5400 ./bin/test-backend-ops repeat -b HTP0 -r $2 -o MUL_MAT_CHAIN > $P/s49.part.txt 2>&1; echo GROUP_END rc=\$? >> $P/s49.part.txt" < /dev/null
  adb pull $P/s49.part.txt $3 < /dev/null > /dev/null
}
t0=$(date +%s); run_tbo "" 2 $OUT/probe.txt
n=$(grep -cE '^REPEAT MUL_MAT_CHAIN .* : (identical|NONDETERMINISTIC)' $OUT/probe.txt)
say "validity probe: $n complete REPEAT lines, $(grep '^GROUP_END' $OUT/probe.txt), $(( $(date +%s) - t0 )) s"
[[ $n -eq 20 ]] && grep -q '^GROUP_END rc=0' $OUT/probe.txt || { say "probe is not 20 complete cases with rc=0; stop (nothing read)"; exit 1; }
last=$(( $(date +%s) - 600 ))
for arm in D_a T1_a T1_b D_b; do
  [ -s $OUT/$arm.txt ] && grep -q '^GROUP_END' $OUT/$arm.txt && { say "arm $arm done before, skipped"; continue; }
  [ $(date +%s) -lt $DEADLINE ] || { say "deadline: $arm not run"; break; }
  case ${arm%_*} in D) envs="";; T1) envs="GGML_HEXAGON_NHVX=1";; esac
  cool $last; say "arm $arm env '$envs' start, temp $(temp)"
  run_tbo "$envs" 250 $OUT/$arm.txt; last=$(date +%s)
  say "arm $arm end: $(grep '^GROUP_END' $OUT/$arm.txt), REPEAT lines $(grep -c '^REPEAT MUL_MAT_CHAIN' $OUT/$arm.txt), NONDET $(grep -c NONDETERMINISTIC $OUT/$arm.txt), temp $(temp)"
done
"${PY[@]}" -m bench.nd_opaudit rates $OUT/D_a.txt $OUT/T1_a.txt $OUT/T1_b.txt $OUT/D_b.txt > $OUT/rates.json 2>&1
"${PY[@]}" -m bench.nd_opaudit chain $OUT/D_a.txt $OUT/T1_a.txt $OUT/T1_b.txt $OUT/D_b.txt > $OUT/chain.json 2>&1
say "M9-S49 done ($BOARD): $(grep '"reading"' $OUT/chain.json)"
