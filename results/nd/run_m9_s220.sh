#!/bin/zsh
# Amendment M9-S220 part B (reports/nd/m9_cause_prereg.md): the prompt cache on the board's CPU lane. Pinned build 99b95488c,
# CPU lane (port 8081, --device none -ngl 0), Llama 3.2 3B, nd_s220_cachepairs.json (20 prompts as cold / warm pairs) x 5 reps =
# 200 calls per arm, date pinned. Arms in order: C_n (cache off), C_c (ND_CACHE_PROMPT=1). Cool start before each. Waits for M9-S216.
#   nohup caffeinate -dimsu zsh results/nd/run_m9_s220.sh > results/nd/m9_s220.out 2>&1 < /dev/null &
set -u
cd "${0:A:h}/../.."
export ANDROID_SERIAL=ab8f6592 COOL_C=35.1 ALLOW_ERRORS=1 ND_DATE_STRING="26 Jul 2024"
OUT=results/nd/m9_s220_sm8650; mkdir -p $OUT; LOG=$OUT/m9.log
PY=(env -u PYTHONPATH .venv/bin/python)
REQ=reports/data/nd_s220_cachepairs.json; MODEL=Llama-3.2-3B-Instruct-Q4_0-pure-embq8.gguf; PKG=/data/local/tmp/llm/llama.cpp
say() { echo "$(date '+%F %T') $*" | tee -a $LOG; }
say "M9-S220 B driver start"
grep -q '^## Amendment M9-S220 ' reports/nd/m9_cause_prereg.md || { say "M9-S220 not in the pre-registration; stop"; exit 1; }
[ "$(shasum -a 256 $REQ | cut -c1-16)" = 565c29e25729ed05 ] || { say "$REQ differs; stop"; exit 1; }
S216=$(cat /private/tmp/claude-501/-Users-shubhamgupta-Desktop-field-mind/9260824b-c742-4f8c-b05a-12034367266e/scratchpad/s216.pid 2>/dev/null)
[ -n "$S216" ] && while kill -0 $S216 2>/dev/null; do sleep 60; done
[[ "$(adb get-state 2>/dev/null)" == device ]] || { say "SM8650 not connected; stop"; exit 1; }
soc=$(adb shell getprop ro.soc.model < /dev/null | tr -d '\r'); [[ $soc == SM8650* ]] || { say "board is $soc; stop"; exit 1; }
[[ "$(adb shell sha256sum /data/local/tmp/llm/$MODEL < /dev/null | cut -c1-16)" == 5aa3ece50ab33d09 ]] || { say "model sha differs; stop"; exit 1; }
adb shell "LD_LIBRARY_PATH=$PKG/lib $PKG/bin/llama-server --version 2>&1" < /dev/null | grep -q 'commit 99b95488c' || { say "$PKG: not the pin; stop"; exit 1; }
while [[ -n "$(adb shell pidof llama-server genie-t2t-run app_process < /dev/null 2>/dev/null | tr -d '\r')" ]]; do sleep 30; done
temp() { "${PY[@]}" -m bench.board temp 2>/dev/null | "${PY[@]}" -c 'import json,sys; d=json.load(sys.stdin); print(d.get("cpu_max_c"))'; }
last=$(( $(date +%s) - 600 ))
for spec in "C_n 0" "C_c 1"; do
  arm=${spec%% *}; c=${spec#* }
  [ -s $OUT/$arm.jsonl ] && [ $(wc -l < $OUT/$arm.jsonl) -ge 200 ] && { say "arm $arm: done before, skipped"; continue; }
  while true; do t=$(temp); [[ $t != None ]] && [ $(( $(date +%s) - last )) -ge 600 ] && awk "BEGIN{exit !($t <= $COOL_C)}" && break; sleep 30; done
  "${PY[@]}" -m bench.board start cpu $MODEL > $OUT/$arm.start.txt 2>&1 && ! grep -q '"ready_after_s": null' $OUT/$arm.start.txt \
    || { "${PY[@]}" -m bench.board stop > /dev/null 2>&1; say "arm $arm: CPU lane did not start; stop"; exit 1; }
  say "arm $arm start (CPU lane, cache $c) cpu_max_c=$(temp)"
  ND_CACHE_PROMPT=$c "${PY[@]}" -m bench.nd_probs run $REQ --url http://localhost:8081 --lane cpu --model $MODEL --build 99b95488c --session $arm --reps 5 \
      --out $OUT/$arm.jsonl > $OUT/$arm.client.txt 2>&1 < /dev/null
  "${PY[@]}" -m bench.board log cpu > $OUT/$arm.lane.log 2>&1; "${PY[@]}" -m bench.board stop > /dev/null 2>&1; last=$(date +%s)
  say "$arm done: rows $(wc -l < $OUT/$arm.jsonl | tr -d ' '); warm 1-token evals $(grep -cE 'prompt eval time = .* / +1 tokens' $OUT/$arm.lane.log); cpu_max_c=$(temp)"
done
"${PY[@]}" -m bench.nd_s220 cpu $OUT > $OUT/reading.json 2>&1
say "M9-S220 B done: $(grep '"reading"' $OUT/reading.json)"
