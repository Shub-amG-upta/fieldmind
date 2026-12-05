#!/bin/zsh
# Amendment M9-S208d (M9-S208c unchanged on the SM8750, G: board, threads 6, cool gate 42.0, as M9-S208b). Was: M9-S208c (forward test of S208's post hoc observation; fix arms only, requests 20-39). Was: M9-S208 (7.4 on v75, S): prompt cache on vs off with the fix (pin-hmxcap 29fde96d6, ND_HMX_NHVX=1) and at the default
# (pinned stock, 4 threads). Arms F_n_a F_c_a D_c_a D_c_b F_c_b F_n_b; 20 agent prompts as cold/warm pairs x 5 reps (200 calls per arm),
# date pinned; ND_CACHE_PROMPT=1 on the _c arms. Builds already on the board (version checked); nothing pushed or deleted. Scorer bench/nd_s208.py.
#   nohup caffeinate -dimsu zsh results/nd/run_m9_s208d.sh > results/nd/m9_s208d.out 2>&1 < /dev/null &
set -u
cd "${0:A:h}/../.."
export ANDROID_SERIAL=1d9c8f40 COOL_C=42.0 ALLOW_ERRORS=1 ND_DATE_STRING="26 Jul 2024"
OUT=results/nd/m9_s208d_sm8750; mkdir -p $OUT; LOG=$OUT/m9.log
PY=(env -u PYTHONPATH .venv/bin/python)
REQ=reports/data/nd_s208c_cachepairs.json; MODEL=Llama-3.2-3B-Instruct-Q4_0-pure-embq8.gguf
PKG=/data/local/tmp/llm/llama.cpp; HC=/data/local/tmp/llm/nd_m3/pin-hmxcap
WAIT_FOR=${WAIT_FOR:-"queue_g_sm8750_v42"}
SAFE_C=90.0
say() { echo "$(date '+%F %T') $*" | tee -a $LOG; }
say "M9-S208d driver start; waiting for: $WAIT_FOR"
grep -q '^## Amendment M9-S208d' reports/nd/m9_cause_prereg.md || { say "M9-S208d not in the pre-registration; stop"; exit 1; }
[ "$(shasum -a 256 $REQ | cut -c1-16)" = 7ae1dd924bbe5fd6 ] || { say "$REQ differs from the registered file; stop"; exit 1; }
grep -q 'CACHE_ENV = "ND_CACHE_PROMPT"' bench/nd_probs.py || { say "nd_probs without the cache switch; stop"; exit 1; }
while pgrep -f "$WAIT_FOR" > /dev/null; do sleep 60; done
[[ "$(adb get-state 2>/dev/null)" == device ]] || { say "SM8750 not connected; stop"; exit 1; }
soc=$(adb shell getprop ro.soc.model < /dev/null | tr -d '\r'); [[ $soc == SM8750* ]] || { say "board is $soc; stop"; exit 1; }
[[ "$(adb shell sha256sum /data/local/tmp/llm/$MODEL < /dev/null | cut -c1-16)" == 5aa3ece50ab33d09 ]] || { say "model sha differs; stop"; exit 1; }
adb shell "LD_LIBRARY_PATH=$PKG/lib ADSP_LIBRARY_PATH=$PKG/lib $PKG/bin/llama-server --version 2>&1" < /dev/null | grep -q 'commit 99b95488c' || { say "$PKG: not the pin; stop"; exit 1; }
adb shell "LD_LIBRARY_PATH=$HC/lib ADSP_LIBRARY_PATH=$HC/lib $HC/bin/llama-server --version 2>&1" < /dev/null | grep -q 'commit 29fde96d6' || { say "$HC: not pin-hmxcap; stop"; exit 1; }
while [[ -n "$(adb shell pidof llama-server genie-t2t-run < /dev/null 2>/dev/null | tr -d '\r')" ]]; do sleep 30; done
temp() { "${PY[@]}" -m bench.board temp 2>/dev/null | "${PY[@]}" -c 'import json,sys; d=json.load(sys.stdin); print(d.get("cpu_max_c"), d.get("npu_max_c"))'; }
say "chip before: $(temp)"
last=$(date +%s)
for spec in "F_n_a cap 0" "F_c_a cap 1" "F_c_b cap 1" "F_n_b cap 0"; do
  parts=(${=spec}); arm=$parts[1]; v=$parts[2]; c=$parts[3]
  [ -s $OUT/$arm.jsonl ] && [ $(wc -l < $OUT/$arm.jsonl) -ge 200 ] && { say "arm $arm: done before, skipped"; continue; }
  [ -e $OUT/$arm.jsonl ] && mv $OUT/$arm.jsonl $OUT/$arm.partial.$(date +%s).jsonl
  while true; do t=$(temp | cut -d' ' -f1); [[ $t != None ]] && [ $(( $(date +%s) - last )) -ge 600 ] && awk "BEGIN{exit !($t <= $COOL_C)}" && break; sleep 30; done
  case $v in pin) P=$PKG; B=99b95488c; E="";; cap) P=$HC; B=29fde96d6; E="ND_HMX_NHVX=1";; esac
  temp > $OUT/$arm.before.txt
  ND_LANE_ENV="$E" "${PY[@]}" -m bench.board start npu $MODEL $P > $OUT/$arm.start.txt 2>&1 && ! grep -q '"ready_after_s": null' $OUT/$arm.start.txt \
    || { "${PY[@]}" -m bench.board stop > /dev/null 2>&1; say "arm $arm: start failed or never healthy; stop"; exit 1; }
  say "arm $arm start ($v, env '$E', cache $c, build $B, chip $(cat $OUT/$arm.before.txt))"
  ND_CACHE_PROMPT=$c "${PY[@]}" -m bench.nd_probs run $REQ --url http://localhost:8080 --lane npu --model $MODEL --build $B --session $arm --reps 5 \
      --out $OUT/$arm.jsonl > $OUT/$arm.client.txt 2>&1 < /dev/null
  "${PY[@]}" -m bench.board log npu > $OUT/$arm.lane.log 2>&1; "${PY[@]}" -m bench.board stop > /dev/null 2>&1; last=$(date +%s)
  temp > $OUT/$arm.after.txt
  say "$arm done: rows $(wc -l < $OUT/$arm.jsonl | tr -d ' '); chip after $(cat $OUT/$arm.after.txt)"
  t=$(cut -d' ' -f1 $OUT/$arm.after.txt); [[ $t != None ]] && awk "BEGIN{exit !($t >= $SAFE_C)}" && { say "safety: chip $t C after $arm; stop"; break; }
done
"${PY[@]}" -m bench.nd_s208 read-c $OUT 6 > $OUT/reading.json 2>&1
say "M9-S208d done: $(grep '"reading"' $OUT/reading.json)"
