#!/bin/zsh
# Amendment M9-S104 (7.4): prompt cache on vs off, with the fix (pin-hmxcap, ND_HMX_NHVX=1) and at the default (stock, 6 threads).
# Arms F_n_a F_c_a D_c F_c_b F_n_b; Llama 3.2 3B, 20 agent prompts x 5, date pinned; ND_CACHE_PROMPT=1 on the _c arms.
# Starts after M9-S103. Builds already on the board (version checked); nothing pushed or deleted.
#   nohup caffeinate -dimsu zsh results/nd/run_m9_s104.sh > results/nd/m9_s104.out 2>&1 < /dev/null &
set -u
cd "${0:A:h}/../.."
export ANDROID_SERIAL=1d9c8f40 COOL_C=36.0 ALLOW_ERRORS=1 ND_DATE_STRING="26 Jul 2024"
OUT=results/nd/m9_cache_sm8750; mkdir -p $OUT; LOG=$OUT/m9.log
PY=(env -u PYTHONPATH .venv/bin/python)
REQ=reports/data/nd_m9_first20.json; MODEL=Llama-3.2-3B-Instruct-Q4_0-pure-embq8.gguf
PKG=/data/local/tmp/llm/llama.cpp; HC=/data/local/tmp/llm/nd_m3/pin-hmxcap
WAIT_FOR="run_m9_s101.sh|run_m9_s103.sh"
DEADLINE=$(date -j -f '%Y-%m-%d %H:%M:%S' '2026-11-21 12:00:00' +%s)
say() { echo "$(date '+%F %T') $*" | tee -a $LOG; }
say "M9-S104 driver start; waiting for: $WAIT_FOR"
grep -q '^## Amendment M9-S104' reports/nd/m9_cause_prereg.md || { say "M9-S104 not in the pre-registration; stop"; exit 1; }
grep -q 'CACHE_ENV = "ND_CACHE_PROMPT"' bench/nd_probs.py || { say "nd_probs without the cache switch; stop"; exit 1; }
while pgrep -f "$WAIT_FOR" > /dev/null; do sleep 60; done
[[ "$(adb get-state 2>/dev/null)" == device ]] || { say "SM8750 not connected; stop"; exit 1; }
soc=$(adb shell getprop ro.soc.model < /dev/null | tr -d '\r'); [[ $soc == SM8750* ]] || { say "board is $soc; stop"; exit 1; }
[[ "$(adb shell sha256sum /data/local/tmp/llm/$MODEL < /dev/null | cut -c1-16)" == 5aa3ece50ab33d09 ]] || { say "model sha differs; stop"; exit 1; }
for d in $PKG $HC; do adb shell "LD_LIBRARY_PATH=$d/lib ADSP_LIBRARY_PATH=$d/lib $d/bin/llama-server --version 2>&1" < /dev/null | grep -q 'commit 99b95488c\|commit 29fde96d6' || { say "$d: no build; stop"; exit 1; }; done
while [[ -n "$(adb shell pidof llama-server < /dev/null 2>/dev/null | tr -d '\r')" ]]; do sleep 30; done
temp() { "${PY[@]}" -m bench.board temp 2>/dev/null | "${PY[@]}" -c 'import json,sys; d=json.load(sys.stdin); print(d.get("cpu_max_c"), d.get("npu_max_c"))'; }
last=$(( $(date +%s) - 600 ))
for spec in "F_n_a cap 0" "F_c_a cap 1" "D_c pin 1" "F_c_b cap 1" "F_n_b cap 0"; do
  parts=(${=spec}); arm=$parts[1]; v=$parts[2]; c=$parts[3]
  [ -s $OUT/$arm.jsonl ] && [ $(wc -l < $OUT/$arm.jsonl) -ge 100 ] && { say "arm $arm: done before, skipped"; continue; }
  [ -e $OUT/$arm.jsonl ] && mv $OUT/$arm.jsonl $OUT/$arm.partial.$(date +%s).jsonl
  [ $(date +%s) -ge $DEADLINE ] && { say "deadline reached: $arm not run"; break; }
  while true; do t=$(temp | cut -d' ' -f1); [[ $t != None ]] && [ $(( $(date +%s) - last )) -ge 600 ] && awk "BEGIN{exit !($t <= $COOL_C)}" && break; say "cool cpu_max_c=$t waited=$(( $(date +%s) - last ))s"; sleep 30; done
  case $v in pin) P=$PKG; B=99b95488c; E="";; cap) P=$HC; B=29fde96d6; E="ND_HMX_NHVX=1";; esac
  temp > $OUT/$arm.before.txt
  ND_LANE_ENV="$E" "${PY[@]}" -m bench.board start npu $MODEL $P > $OUT/$arm.start.txt 2>&1 && ! grep -q '"ready_after_s": null' $OUT/$arm.start.txt \
    || { "${PY[@]}" -m bench.board stop > /dev/null 2>&1; say "arm $arm: start failed or never healthy; stop"; exit 1; }
  say "arm $arm start ($v, env '$E', cache $c, build $B)"
  ND_CACHE_PROMPT=$c "${PY[@]}" -m bench.nd_probs run $REQ --url http://localhost:8080 --lane npu --model $MODEL --build $B --session $arm --reps 5 \
      --out $OUT/$arm.jsonl > $OUT/$arm.client.txt 2>&1 < /dev/null
  "${PY[@]}" -m bench.board log npu > $OUT/$arm.lane.log 2>&1; "${PY[@]}" -m bench.board stop > /dev/null 2>&1; last=$(date +%s)
  temp > $OUT/$arm.after.txt
  s=$("${PY[@]}" -c "
import json,re,statistics,sys; sys.path.insert(0,'.')
from bench.nd_tune import record_hash
rows=[json.loads(l) for l in open('$OUT/$arm.jsonl')]
by={}
for r in rows[2:]:
    if r.get('tokens'): by.setdefault(r['id'],set()).add(record_hash(r['tokens']))
pe=[int(m) for m in re.findall(r'prompt eval time = +[0-9.]+ ms / +([0-9]+) tokens', open('$OUT/$arm.lane.log').read())]
print('calls',len(rows),'varying',sum(len(v)>1 for v in by.values()),'failed',sum(r['status']!='ok' for r in rows),
      'unpinned',sum(r.get('date_string')!='26 Jul 2024' for r in rows),'prompt_eval_tokens_median',statistics.median(pe) if pe else None)")
  hw=$(grep -o "hwinfo: threads [0-9]*" $OUT/$arm.lane.log | head -1); cap=$(grep -o "nd hmxcap: HMX matmuls use [0-9]*" $OUT/$arm.lane.log | head -1)
  say "$arm done: $hw ${cap:+; $cap}; $s"
done
say "M9-S104 done"
