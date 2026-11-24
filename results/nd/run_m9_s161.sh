#!/bin/zsh
# M9-S161 (2.7 redo): is the "@" garbage carried in the slot's KV between calls? Stock package, 6 threads, 3B, 600 calls per arm (30 reps),
# arms N_a E_a E_b N_b; server with --slot-save-path (needed for erase; nothing saved); E: ND_ERASE_SLOT=1 (erase slot 0 after every call).
#   nohup caffeinate -dimsu zsh results/nd/run_m9_s161.sh > results/nd/m9_s161.out 2>&1 < /dev/null &
set -u
cd "${0:A:h}/../.."
export ANDROID_SERIAL=1d9c8f40 COOL_C=${COOL_C_SM8750:-36.0} ALLOW_ERRORS=1 ND_DATE_STRING="26 Jul 2024"
OUT=results/nd/m9_s161_sm8750; mkdir -p $OUT; LOG=$OUT/m9.log
PY=(env -u PYTHONPATH .venv/bin/python)
REQ=reports/data/nd_m9_first20.json; MODEL=Llama-3.2-3B-Instruct-Q4_0-pure-embq8.gguf; SLOTS=/data/local/tmp/llm/nd_slots/
DEADLINE=$(date -j -f '%Y-%m-%d %H:%M:%S' '2026-11-28 12:00:00' +%s)
say() { echo "$(date '+%F %T') $*" | tee -a $LOG; }
say "M9-S161 driver start"
grep -q '^\*\*M9-S161 (2.7 redo' reports/nd/m9_cause_prereg.md || { say "M9-S161 not in the pre-registration; stop"; exit 1; }
grep -q 'ERASE_ENV = "ND_ERASE_SLOT"' bench/nd_probs.py || { say "nd_probs without the erase switch; stop"; exit 1; }
[[ "$(adb get-state 2>/dev/null)" == device ]] || { say "SM8750 not connected; stop"; exit 1; }
soc=$(adb shell getprop ro.soc.model < /dev/null | tr -d '\r'); [[ $soc == SM8750* ]] || { say "board is $soc; stop"; exit 1; }
WAIT_FOR=${WAIT_FOR:-"run_m9_s160.sh"}
while pgrep -f "$WAIT_FOR" > /dev/null; do sleep 60; done
while [[ -n "$(adb shell pidof llama-server llama-perplexity < /dev/null 2>/dev/null | tr -d '\r')" ]]; do sleep 30; done
adb shell mkdir -p $SLOTS < /dev/null
temp() { "${PY[@]}" -m bench.board temp 2>/dev/null | "${PY[@]}" -c 'import json,sys; d=json.load(sys.stdin); print(d.get("cpu_max_c"), d.get("npu_max_c"))'; }
last=$(( $(date +%s) - 600 ))
for arm in N_a E_a E_b N_b; do
  [ -s $OUT/$arm.jsonl ] && [ $(wc -l < $OUT/$arm.jsonl) -ge 600 ] && { say "arm $arm: done before, skipped"; continue; }
  [ -e $OUT/$arm.jsonl ] && mv $OUT/$arm.jsonl $OUT/$arm.partial.$(date +%s).jsonl
  [ $(date +%s) -ge $DEADLINE ] && { say "deadline reached: $arm not run"; break; }
  while true; do t=$(temp | cut -d' ' -f1); [[ $t != None ]] && [ $(( $(date +%s) - last )) -ge 600 ] && awk "BEGIN{exit !($t <= $COOL_C)}" && break; say "cool cpu_max_c=$t waited=$(( $(date +%s) - last ))s"; sleep 30; done
  er=0; [[ $arm == E_* ]] && er=1
  ND_LANE_ARGS="--slot-save-path $SLOTS" "${PY[@]}" -m bench.board start npu $MODEL > $OUT/$arm.start.txt 2>&1 && ! grep -q '"ready_after_s": null' $OUT/$arm.start.txt \
    || { "${PY[@]}" -m bench.board stop > /dev/null 2>&1; say "arm $arm: start failed or never healthy; stop"; exit 1; }
  say "arm $arm start (erase $er) temps $(temp)"
  ND_ERASE_SLOT=$er "${PY[@]}" -m bench.nd_probs run $REQ --url http://localhost:8080 --lane npu --model $MODEL --build 99b95488c --session $arm \
      --reps 30 --out $OUT/$arm.jsonl > $OUT/$arm.client.txt 2>&1 < /dev/null
  "${PY[@]}" -m bench.board log npu > $OUT/$arm.lane.log 2>&1; "${PY[@]}" -m bench.board stop > /dev/null 2>&1; last=$(date +%s)
  s=$("${PY[@]}" -c "
import json,sys; sys.path.insert(0,'.')
from bench.nd_tune import odd_calls
rows=[json.loads(l) for l in open('$OUT/$arm.jsonl')]
g=[(r.get('status')!='ok') or any(t.get('logprob') is None for t in (r.get('tokens') or [])) for r in rows]
bursts=0; run=0
for x in g+[False]:
    if x: run+=1
    else:
        bursts+= run>=2; run=0
print('calls',len(rows),'garbage',sum(g),'bursts',bursts,'erased',sum(r.get('slot_erased') is True for r in rows),'odd',odd_calls(rows)['odd'],'failed',sum(r['status']!='ok' for r in rows),'unpinned',sum(r.get('date_string')!='26 Jul 2024' for r in rows))")
  say "$arm done: $(grep -o 'hwinfo: threads [0-9]*' $OUT/$arm.lane.log | head -1); $s; temps after $(temp)"
done
say "M9-S161 done"
