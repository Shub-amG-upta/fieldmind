#!/bin/zsh
# M9-S201 (guard v2, SM8650 only): this file = run_m9_s183.sh with the S201 runner and scorer, the S201 output folder and registration check.
# Amendments M9-S183 (SM8650, S) / M9-S184 (SM8750, G) (reports/nd/m9_cause_prereg.md): ndguard end to end on the released fix kit (pin-fixkit).
# Arms C_a D_a G1_a G3_a G1c_a | G1c_b G3_b G1_b D_b C_b, 5 blocks of the 20 agent prompts, Llama 3.2 3B Q4_0, default threads (SM8650 4, SM8750 6), date pinned,
# cooling (SM8650 <= 35.1 C, SM8750 <= 42.0 C) and >= 10 min, 2-s CPU temperature sampler (own child, stopped by pid, no trap). Per arm bench/nd_s183_run.py
# (the released ndguard code is the guard). Pushes pin-fixkit to the board after the laptop copy matches tools/ndguard/fixkit/MANIFEST.sha256; deletes nothing.
# Refuses to start if tools/ndguard or the S183 scorer / runner has uncommitted changes. Scorer bench/nd_s183.py.
#   nohup caffeinate -dimsu zsh results/nd/run_m9_s183.sh sm8650|sm8750 > results/nd/m9_s183_<chip>.out 2>&1 < /dev/null &
set -u
cd "${0:A:h}/../.."
CHIP=${1:-sm8650}
case $CHIP in
  sm8650) export ANDROID_SERIAL=${ANDROID_SERIAL:-ab8f6592} COOL_C=35.1; DEF=4; V=v75; ID=M9-S201; OUT=results/nd/m9_s201_sm8650 ;;
  *) echo "usage: run_m9_s183.sh sm8650|sm8750"; exit 2 ;;
esac
export ALLOW_ERRORS=1 ND_DATE_STRING="26 Jul 2024"
WAIT_FOR=${WAIT_FOR:-"none-xyz"}
mkdir -p $OUT; LOG=$OUT/m9.log
PY=(env -u PYTHONPATH .venv/bin/python)
MODEL=Llama-3.2-3B-Instruct-Q4_0-pure-embq8.gguf
B=/data/local/tmp/llm/nd_m3; P=$B/pin-fixkit; L=$HOME/nd-m3-build/pin-fixkit/pkg/llama.cpp; KITC=6da564e17
say() { echo "$(date '+%F %T') $*" | tee -a $LOG; }
say "$ID driver start ($CHIP); waiting for: $WAIT_FOR"
grep -q "^### M9-S201 (D2)" reports/nd/m9_cause_prereg.md || { say "$ID not in the pre-registration; stop"; exit 1; }
while pgrep -f "$WAIT_FOR" > /dev/null; do sleep 60; done
[ -e $L/lib/libggml-htp-$V.so ] || { say "not run: pin-fixkit (with $V) is not on this laptop ($L); queue moves on"; exit 0; }
dirty=$(git status --porcelain tools/ndguard bench/nd_s183.py bench/nd_s183_run.py bench/nd_s201.py bench/nd_s201_run.py | head -3)
[ -z "$dirty" ] || { say "uncommitted changes in the ndguard code or the S183 scorer / runner ($dirty); stop"; exit 1; }
NDC=$(git rev-parse HEAD); say "ndguard commit $NDC (tools/ndguard and the scorer / runner clean)"
ls_=$(cd $L && { find ./lib -type f; echo ./bin/llama-server; } | sort | xargs shasum -a 256 | tr -s ' ')
want=$(tr -s ' ' < tools/ndguard/fixkit/MANIFEST.sha256)
[[ "$ls_" == "$want" ]] || { say "pin-fixkit on this laptop differs from tools/ndguard/fixkit/MANIFEST.sha256; stop"; exit 1; }
[[ "$(adb get-state 2>/dev/null)" == device ]] || { say "$CHIP not connected; stop"; exit 1; }
soc=$(adb shell getprop ro.soc.model < /dev/null | tr -d '\r'); [[ $soc == ${(U)CHIP}* ]] || { say "board is $soc; stop"; exit 1; }
while [[ -n "$(adb shell pidof llama-server llama-eval-callback test-backend-ops genie-t2t-run < /dev/null 2>/dev/null | tr -d '\r')" ]]; do say "a board process is running; waiting"; sleep 60; done
free=$(adb shell df -k /data < /dev/null | tail -1 | awk '{print int($4/1024)}'); [ "$free" -gt 500 ] || { say "board free ${free} MB < 500 MB; stop"; exit 1; }
pkg_ok() { local bs; bs=$(adb shell "cd $P 2>/dev/null && find . -type f | sort | xargs sha256sum" < /dev/null 2>/dev/null | tr -d '\r' | tr -s ' '); [[ "$bs" == "$ls_" ]]; }
if ! pkg_ok; then
  adb shell mkdir -p $P/bin < /dev/null
  adb push $L/lib $P/ < /dev/null | tail -1 >> $LOG; adb push $L/bin/llama-server $P/bin/ < /dev/null | tail -1 >> $LOG
  pkg_ok || { say "pin-fixkit push: sha256 mismatch; stop"; exit 1; }
fi
ver=$(adb shell "LD_LIBRARY_PATH=$P/lib ADSP_LIBRARY_PATH=$P/lib $P/bin/llama-server --version 2>&1" < /dev/null | tr -d '\r')
echo "$ver" | grep -q "$KITC" || { say "pin-fixkit version check failed (no $KITC in: $(echo $ver | tail -c 120)); stop"; exit 1; }
say "pin-fixkit on the board: $(echo "$ls_" | wc -l | tr -d ' ') files equal by sha256 to the manifest; version has $KITC; board free ${free} MB"
temp() { "${PY[@]}" -m bench.board temp < /dev/null 2>/dev/null | .venv/bin/python -c 'import json,sys; print(json.load(sys.stdin)["cpu_max_c"])'; }
cool() { local c; while true; do c=$(temp); [[ -n $c && $c != None ]] && [ $(( $(date +%s) - $1 )) -ge 600 ] && awk "BEGIN{exit !($c <= $COOL_C)}" && break; sleep 30; done; say "cooled to $c C"; }
DRV=$$; ( while kill -0 $DRV 2>/dev/null; do c=$(temp 2>/dev/null); echo "$(date +%s) ${c:-None}" >> $OUT/temps.tsv; sleep 2; done ) &
SAMPLER=$!; say "temperature sampler started (pid $SAMPLER, every 2 s)"
last=$(( $(date +%s) - 600 ))
ARMS=(C_a D_a G1_a G3_a G1c_a G1c_b G3_b G1_b D_b C_b)
for arm in $ARMS; do
  [ -e $OUT/$arm.done ] && { say "arm $arm: done before, skipped"; continue; }
  for f in $OUT/$arm.jsonl $OUT/$arm.events.jsonl; do [ -e $f ] && mv $f $f.partial.$(date +%s); done
  h=$(date +%H%M); while [ $h -ge 2020 ] && [ $h -lt 2100 ]; do sleep 60; h=$(date +%H%M); done   # board midnight window
  cool $last
  pkg_ok && pk=true || pk=false
  "${PY[@]}" -c "
import json, os
p='$OUT/driver_checks.json'; d=json.load(open(p)) if os.path.exists(p) else {'pkg_ok': {}}
d['pkg_ok']['$arm']=('$pk'=='true'); d['ndguard_commit']='$NDC'; d['ndguard_clean']=True
json.dump(d, open(p,'w'), indent=1)"
  [[ $pk == true ]] || { say "arm $arm: pin-fixkit on the board differs from the manifest; stop"; exit 1; }
  say "arm $arm start"
  "${PY[@]}" -m bench.nd_s201_run $arm $OUT $P --build $KITC >> $OUT/$arm.run.txt 2>&1 < /dev/null; rc=$?
  last=$(date +%s)
  [ $rc -eq 2 ] && { say "arm $arm: fatal error (see $OUT/$arm.run.txt); stop"; "${PY[@]}" -m bench.board stop < /dev/null > /dev/null 2>&1; kill $SAMPLER 2>/dev/null; exit 1; }
  say "arm $arm done rc=$rc: $(tail -1 $OUT/$arm.run.txt | cut -c1-160)"
done
kill $SAMPLER 2>/dev/null; say "temperature sampler stopped"
"${PY[@]}" -m bench.nd_s201 read $OUT > $OUT/reading.json 2>&1 || say "scorer failed: rows kept"
say "$ID done: $(tr -d '\n' < $OUT/reading.json | grep -o '"reading": "[^"]*"' | head -1)"
