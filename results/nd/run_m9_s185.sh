#!/bin/zsh
# Amendment M9-S185 (reports/nd/m9_cause_prereg.md): does F16 vary when the chip is hot? SM8750 (G). gemma-3-1b-it-qat in Q4_0 and F16 on pin-nopipe, default 6 threads,
# 12 arms C4_a Ch_a | D4c_a Dhc_a D4h_a Dhh_a | Dhh_b D4h_b Dhc_b D4c_b | Ch_b C4_b, 20 agent prompts x 5 per arm. Hot arms: a heat phase (bench/nd_s185_run.py) to cpu_max_c >= 74.5 C
# or 15 min, then the arm at once; cool arms and C arms: cooling <= 42.0 C and >= 10 min first. 2-s CPU temperature sampler (own child, stopped by pid, no trap).
# Pushes a gemma file to the board only if it is missing, after checking its sha256 on the laptop; deletes nothing. Scorer bench/nd_s185.py.
#   nohup caffeinate -dimsu zsh results/nd/run_m9_s185.sh > results/nd/m9_s185_sm8750.out 2>&1 < /dev/null &
set -u
cd "${0:A:h}/../.."
export ANDROID_SERIAL=${ANDROID_SERIAL:-1d9c8f40} COOL_C=${COOL_C_SM8750:-42.0}; DEF=6; V=v79; ID=M9-S185; OUT=results/nd/m9_s185_sm8750; SOC=SM8750
RETRY_BASELINE=${M9_S185_RETRY_BASELINE:-}
gate=()
if [[ -n $RETRY_BASELINE ]]; then
  [[ $RETRY_BASELINE == 55 || $RETRY_BASELINE == 60 ]] || exit 2
  grep -q '^## Amendment M9-S185 r2 ' reports/nd/m9_cause_prereg.md || exit 1
  ID="M9-S185 r2 (${RETRY_BASELINE} C)"
  OUT=results/nd/m9_s185_sm8750_r2_${RETRY_BASELINE}c
  gate=(--baseline-c "$RETRY_BASELINE")
fi
topup=()   # M9-S185 r3 (amendment, 2026-11-26): hot arms topped up to 74.5 C after the warm-ups; set only by run_m9_s185_r3.sh
if [[ -n ${M9_S185_TOPUP:-} ]]; then
  [[ -n $RETRY_BASELINE ]] || exit 2
  grep -q '^## Amendment M9-S185 r3 ' reports/nd/m9_cause_prereg.md || exit 1
  ID="M9-S185 r3 (${RETRY_BASELINE} C)"
  OUT=results/nd/m9_s185_sm8750_r3_${RETRY_BASELINE}c
  topup=(--topup)
fi
export ALLOW_ERRORS=1 ND_DATE_STRING="26 Jul 2024"
WAIT_FOR=${WAIT_FOR:-"none-xyz"}
if [[ -n $RETRY_BASELINE ]]; then
  mkdir "$OUT" || exit 1   # preserve earlier attempts in full
else
  mkdir -p "$OUT" || exit 1
fi
LOG=$OUT/m9.log
PY=(env -u PYTHONPATH .venv/bin/python)
B=/data/local/tmp/llm/nd_m3; P=$B/pin-nopipe; L=$HOME/nd-m3-build/pin-nopipe/pkg/llama.cpp; BT=${BT:-results/nd/m9_s171_build.txt}
G=/data/local/tmp/llm; LAPTOP_DIRS=($HOME/fieldmind-build/gguf $HOME/Downloads "/Volumes/NO NAME/fieldmind_models")
say() { echo "$(date '+%F %T') $*" | tee -a $LOG; }
say "$ID driver start; waiting for: $WAIT_FOR"
grep -q "^## Amendment M9-S185" reports/nd/m9_cause_prereg.md || { say "$ID not in the pre-registration; stop"; exit 1; }
while pgrep -f "$WAIT_FOR" > /dev/null; do sleep 60; done
[ -s $BT ] && [ -s $HOME/nd-m3-build/pin-nopipe/MANIFEST.sha256 ] && [ -e $L/lib/libggml-htp-$V.so ] || {
  say "not run: pin-nopipe (with $V) or $BT is not on this laptop; queue moves on"
  [[ -z $RETRY_BASELINE ]] && exit 0
  exit 1
}
LC=$(head -1 $BT | cut -c1-9)
(cd $L && shasum -a 256 -c ../../MANIFEST.sha256 > /dev/null 2>&1) || { say "pin-nopipe fails its manifest; stop"; exit 1; }
[[ "$(adb get-state 2>/dev/null)" == device ]] || { say "$SOC not connected; stop"; exit 1; }
soc=$(adb shell getprop ro.soc.model < /dev/null | tr -d '\r'); [[ $soc == $SOC* ]] || { say "board is $soc; stop"; exit 1; }
while [[ -n "$(adb shell pidof llama-server llama-eval-callback test-backend-ops genie-t2t-run < /dev/null 2>/dev/null | tr -d '\r')" ]]; do say "a board process is running; waiting"; sleep 60; done
free=$(adb shell df -k /data < /dev/null | tail -1 | awk '{print int($4/1024)}'); [ "$free" -gt 500 ] || { say "board free ${free} MB < 500 MB; stop"; exit 1; }
adb shell mkdir -p $P/bin < /dev/null
adb push $L/lib $P/ < /dev/null | tail -1 >> $LOG; adb push $L/bin/llama-server $P/bin/ < /dev/null | tail -1 >> $LOG
bs=$(adb shell "cd $P && find . -type f | sort | xargs sha256sum" < /dev/null | tr -d '\r' | tr -s ' ')
ls_=$(cd $L && { find ./lib -type f; echo ./bin/llama-server; } | sort | xargs shasum -a 256 | tr -s ' ')
[[ "$bs" == "$ls_" ]] || { say "pin-nopipe push: sha256 mismatch; stop"; exit 1; }
ver=$(adb shell "LD_LIBRARY_PATH=$P/lib ADSP_LIBRARY_PATH=$P/lib $P/bin/llama-server --version 2>&1" < /dev/null | grep -o "commit [0-9a-f]*" | head -1)
[[ $ver == "commit $LC"* ]] || { say "pin-nopipe version check failed ($ver, want $LC); stop"; exit 1; }
say "pin-nopipe on the board: $(echo "$ls_" | wc -l | tr -d ' ') files equal by sha256; $ver"
want_sha() { "${PY[@]}" -c "import sys; from bench.board import CANDIDATES as C; print(C[sys.argv[1]])" $1; }
laptop_copy() { local n=$1 s=$2 d; for d in $LAPTOP_DIRS; do [ -s "$d/$n" ] && [[ "$(shasum -a 256 "$d/$n" | cut -d' ' -f1)" == $s ]] && { echo "$d/$n"; return 0; }; done; return 1; }
ensure() {   # the board has file $1 with the registered sha256; push it if missing (no deletion; stop if there is no room)
  local n=$1 s; s=$(want_sha $n) || { say "$n is not in bench.board.CANDIDATES; stop"; return 1; }
  [[ "$(adb shell "sha256sum $G/$n 2>/dev/null" < /dev/null | tr -d '\r' | cut -d' ' -f1)" == $s ]] && { say "$n on the board, sha256 equal"; return 0; }
  local src; src=$(laptop_copy $n $s) || { say "$n: no laptop copy with sha256 $s; stop"; return 1; }
  local need=$(( $(stat -f %z "$src") / 1048576 + 600 )) fr; fr=$(adb shell df -k /data < /dev/null | tail -1 | awk '{print int($4/1024)}')
  [ "$fr" -gt "$need" ] || { say "board free ${fr} MB < ${need} MB for $n; stop (nothing deleted)"; return 1; }
  adb push "$src" $G/ < /dev/null | tail -1 >> $LOG
  [[ "$(adb shell sha256sum $G/$n < /dev/null | tr -d '\r' | cut -d' ' -f1)" == $s ]] || { say "$n: board sha256 mismatch after push; stop"; return 1; }
  say "$n pushed and checked on the board (sha256 equal)"
}
ensure gemma-3-1b-it-qat-Q4_0-pure-embq8.gguf || exit 1
ensure gemma-3-1b-it-qat-F16.gguf || exit 1
temp() { "${PY[@]}" -m bench.board temp < /dev/null 2>/dev/null | .venv/bin/python -c 'import json,sys; print(json.load(sys.stdin)["cpu_max_c"])'; }
cool() { local c; while true; do c=$(temp); [[ -n $c && $c != None ]] && [ $(( $(date +%s) - $1 )) -ge 600 ] && awk "BEGIN{exit !($c <= $COOL_C)}" && break; sleep 30; done; say "cooled to $c C"; }
DRV=$$; ( while kill -0 $DRV 2>/dev/null; do c=$(temp 2>/dev/null); echo "$(date +%s) ${c:-None}" >> $OUT/temps.tsv; sleep 2; done ) &
SAMPLER=$!; say "temperature sampler started (pid $SAMPLER, every 2 s)"
last=$(( $(date +%s) - 600 ))
ARMS=(C4_a Ch_a D4c_a Dhc_a D4h_a Dhh_a Dhh_b D4h_b Dhc_b D4c_b Ch_b C4_b)
for arm in $ARMS; do
  [ -e $OUT/$arm.done ] && { say "arm $arm: done before, skipped"; continue; }
  for f in $OUT/$arm.jsonl $OUT/$arm.start.json; do [ -e $f ] && mv $f $f.partial.$(date +%s); done
  h=$(date +%H%M); while [ $h -ge 2020 ] && [ $h -lt 2100 ]; do sleep 60; h=$(date +%H%M); done   # board midnight window
  if [[ $arm == *h_? && $arm == D* ]]; then   # hot arm: no cooling; wait only while the chip is at the safety limit
    while c=$(temp); [[ -n $c && $c != None ]] && awk "BEGIN{exit !($c >= 95)}"; do say "cpu $c C >= 95: waiting"; sleep 30; done
  elif [[ -n $RETRY_BASELINE ]]; then
    idle=$(( 600 - ($(date +%s) - last) ))
    (( idle <= 0 )) || sleep "$idle"
  else
    cool $last
  fi
  say "arm $arm start"
  "${PY[@]}" -m bench.nd_s185_run $arm $OUT $P --build $LC "${gate[@]}" "${topup[@]}" >> $OUT/$arm.run.txt 2>&1 < /dev/null; rc=$?
  last=$(date +%s)
  if [[ -n $RETRY_BASELINE && $rc != 0 ]]; then
    say "arm $arm stopped before completion (rc=$rc): $(tail -1 $OUT/$arm.run.txt | cut -c1-220)"
    kill $SAMPLER 2>/dev/null
    exit "$rc"
  fi
  [ $rc -eq 2 ] && { say "arm $arm: fatal error (see $OUT/$arm.run.txt); stop"; "${PY[@]}" -m bench.board stop < /dev/null > /dev/null 2>&1; kill $SAMPLER 2>/dev/null; exit 1; }
  say "arm $arm done rc=$rc: $(tail -1 $OUT/$arm.run.txt | cut -c1-180)"
done
kill $SAMPLER 2>/dev/null; say "temperature sampler stopped"
"${PY[@]}" -m bench.nd_s185 read $OUT $DEF "${gate[@]}" > $OUT/reading.json 2>&1 || {
  say "scorer failed: rows kept"
  [[ -n $RETRY_BASELINE ]] && exit 1
}
say "$ID done: $(tr -d '\n' < $OUT/reading.json | grep -o '"reading": "[^"]*"' | head -1)"
