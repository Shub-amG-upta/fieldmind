#!/bin/zsh
# Amendment M9-S162 (1.5, SM8650, S) (reports/nd/m9_cause_prereg.md, "Amendments M9-S160 to M9-S163"): adaptive determinism.
# pin-hmxsel, default 4 threads, 3B, 20 agent prompts. Per block of 20 calls: a canary (prompt 1 of the file) twice; if the two token records
# differ and the server is not capped, restart it with ND_HMX_NHVX=1 (2 warm-up calls, canary pair again) and go on. Arms AD_a AC_a AC_b AD_b
# (AD starts at the default, AC starts capped). 5 blocks per arm, 2 warm-up calls after every server start (sent, not used). Deletes nothing.
#   nohup caffeinate -dimsu zsh results/nd/run_m9_s162.sh > results/nd/m9_s162_sm8650.out 2>&1 < /dev/null &
set -u
cd "${0:A:h}/../.."
CHIP=${1:-sm8650}   # M9-S170 (G): the same design on the SM8750 with `run_m9_s162.sh sm8750`; no argument = M9-S162 exactly as registered
case $CHIP in
  sm8650) export ANDROID_SERIAL=${ANDROID_SERIAL:-ab8f6592}; COOL_C=35.1; DEF=4; V=v75; ID=M9-S162; SOC=SM8650 ;;
  sm8750) export ANDROID_SERIAL=${ANDROID_SERIAL:-1d9c8f40}; COOL_C=36.0; DEF=6; V=v79; ID=M9-S170; SOC=SM8750 ;;
  *) echo "usage: run_m9_s162.sh [sm8650|sm8750]"; exit 2 ;;
esac
export ALLOW_ERRORS=1 ND_DATE_STRING="26 Jul 2024"
# M9-S158 runs inside run_m9_s157.sh (there is no run_m9_s158.sh), so that driver is in the wait list
WAIT_FOR=${WAIT_FOR:-"run_m9_s157.sh|run_m9_s159.sh|run_m9_s156.sh|run_m9_s154.sh"}; OUT=results/nd/m9_s162_sm8650; [[ $CHIP == sm8750 ]] && OUT=results/nd/m9_s170_sm8750
mkdir -p $OUT; LOG=$OUT/m9.log
PY=(env -u PYTHONPATH .venv/bin/python)
REQ=reports/data/nd_m9_first20.json; MODEL=Llama-3.2-3B-Instruct-Q4_0-pure-embq8.gguf
B=/data/local/tmp/llm/nd_m3; P=$B/pin-hmxsel; L=$HOME/nd-m3-build/pin-hmxsel/pkg/llama.cpp; BT=results/nd/m9_s135_build.txt
say() { echo "$(date '+%F %T') $*" | tee -a $LOG; }
say "$ID driver start; waiting for: $WAIT_FOR"
grep -q "^## Amendments M9-S160 to M9-S163" reports/nd/m9_cause_prereg.md || { say "$ID not in the pre-registration; stop"; exit 1; }
while pgrep -f "$WAIT_FOR" > /dev/null; do sleep 60; done
[ -s $BT ] && [ -e $L/lib/libggml-htp-$V.so ] || { say "not run: pin-hmxsel is not on this laptop; queue moves on"; exit 0; }
LC=$(head -1 $BT | cut -c1-9)
[[ "$(adb get-state 2>/dev/null)" == device ]] || { say "$SOC not connected; stop"; exit 1; }
soc=$(adb shell getprop ro.soc.model < /dev/null | tr -d '\r'); [[ $soc == $SOC* ]] || { say "board is $soc; stop"; exit 1; }
while [[ -n "$(adb shell pidof llama-server llama-eval-callback test-backend-ops genie-t2t-run < /dev/null 2>/dev/null | tr -d '\r')" ]]; do say "a board process is running; waiting"; sleep 60; done
ls_=$(cd $L && { find ./lib -type f; echo ./bin/llama-server; } | sort | xargs shasum -a 256 | tr -s ' ')
bs=$(adb shell "cd $P 2>/dev/null && find . -type f | sort | xargs sha256sum" < /dev/null 2>/dev/null | tr -d '\r' | tr -s ' ')
[[ "$bs" == "$ls_" ]] || { say "pin-hmxsel on the board differs from the laptop's (M9-S154 pushes it); stop"; exit 1; }
temp() { "${PY[@]}" -m bench.board temp < /dev/null 2>/dev/null | .venv/bin/python -c 'import json,sys; print(json.load(sys.stdin)["cpu_max_c"])'; }
cool() { local c; while true; do c=$(temp); [[ -n $c && $c != None ]] && [ $(( $(date +%s) - $1 )) -ge 600 ] && awk "BEGIN{exit !($c <= $COOL_C)}" && break; sleep 30; done; say "cooled to $c C"; }
healthy() { local i; for i in {1..150}; do curl -s -m 2 http://127.0.0.1:8080/health | grep -q ok && return 0; sleep 2; done; return 1; }
# one-prompt file (the first prompt of REQ)
"${PY[@]}" -c "import json; d=json.load(open('$REQ')); d['requests']=d['requests'][:1]; json.dump(d,open('$OUT/canary.json','w'))"
seg=0; arm=""
start() {   # $1 = "cap" | "none"
  local envs=""; [[ $1 == cap ]] && envs="ND_HMX_NHVX=1"
  ND_LANE_ENV="$envs" "${PY[@]}" -m bench.board start npu $MODEL $P < /dev/null > $OUT/$arm.seg$seg.start.txt 2>&1 && healthy \
    || { "${PY[@]}" -m bench.board stop < /dev/null > /dev/null 2>&1; say "$arm seg $seg: start failed; stop"; exit 1; }
  "${PY[@]}" -m bench.nd_probs run $OUT/canary.json --url http://localhost:8080 --lane npu --model $MODEL --build $LC --session $arm --reps 2 --out $OUT/warm.jsonl > /dev/null 2>&1 < /dev/null
  mv $OUT/warm.jsonl $OUT/$arm.warm$seg.jsonl 2>/dev/null; }
canary() {  # $1 = out file; prints "equal" or "differ"
  "${PY[@]}" -m bench.nd_probs run $OUT/canary.json --url http://localhost:8080 --lane npu --model $MODEL --build $LC --session $arm --reps 2 --out $1 > /dev/null 2>&1 < /dev/null
  "${PY[@]}" -c "
import json
r=[json.loads(l) for l in open('$1')]
k=[json.dumps(x.get('tokens'),sort_keys=True) for x in r if x.get('status')=='ok' and x.get('tokens')]
print('equal' if len(k)==2 and k[0]==k[1] else 'differ')"; }
stop() { "${PY[@]}" -m bench.board log npu < /dev/null > $OUT/$arm.seg$seg.lane.log 2>&1; "${PY[@]}" -m bench.board stop < /dev/null > /dev/null 2>&1; }
last=$(( $(date +%s) - 600 ))
for spec in "AD_a none" "AC_a cap" "AC_b cap" "AD_b none"; do
  arm=${spec%% *}; mode=${spec#* }
  [ -s $OUT/$arm.done ] && { say "arm $arm: done before, skipped"; continue; }
  for f in $OUT/$arm.jsonl $OUT/$arm.events.jsonl; do [ -e $f ] && mv $f $f.partial.$(date +%s); done
  h=$(date +%H%M); while [ $h -ge 2020 ] && [ $h -lt 2100 ]; do sleep 60; h=$(date +%H%M); done
  cool $last; seg=0; start $mode; say "arm $arm ($mode) start"
  for k in {0..4}; do
    c=$(canary $OUT/$arm.canary$k.jsonl); sw=false; after=null
    if [[ $c == differ && $mode == none ]]; then
      stop; seg=$((seg + 1)); mode=cap; start cap; sw=true
      [[ $(canary $OUT/$arm.canary$k.after.jsonl) == equal ]] && after=true || after=false
    fi
    print "{\"block\": $k, \"canary_equal\": $([[ $c == equal ]] && echo true || echo false), \"switched\": $sw, \"canary_after_equal\": $after}" >> $OUT/$arm.events.jsonl
    "${PY[@]}" -m bench.nd_probs run $REQ --url http://localhost:8080 --lane npu --model $MODEL --build $LC --session $arm --reps 1 --out $OUT/$arm.b$k.jsonl > $OUT/$arm.b$k.client.txt 2>&1 < /dev/null
    "${PY[@]}" -c "
import json
with open('$OUT/$arm.jsonl','a') as f:
    for l in open('$OUT/$arm.b$k.jsonl'):
        if l.strip(): r=json.loads(l); r['block']=$k; f.write(json.dumps(r)+'\n')"
    say "$arm block $k: canary $c, switched $sw, cpu $(temp) C"
  done
  stop; last=$(date +%s); echo done > $OUT/$arm.done
done
"${PY[@]}" -m bench.nd_s162 read $OUT $DEF > $OUT/reading.json 2>&1
say "$ID done: $("${PY[@]}" -c "import json; r=json.load(open('$OUT/reading.json')); print(r.get('false_alarms'), r.get('reading'))" 2>&1)"
