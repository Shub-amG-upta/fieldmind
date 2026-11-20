#!/bin/zsh
# Amendment M9-S54 (#37): 2,000 calls of Llama 3.2 3B at 3 HVX threads in one session on the SM8750 (G runs).
# Waits for M9-44 and M9-S49. Never pushes or deletes anything.
#   nohup caffeinate -dimsu zsh results/nd/run_m9_s54.sh > results/nd/m9_s54.out 2>&1 < /dev/null &
set -u
cd "${0:A:h}/../.."
export ANDROID_SERIAL=1d9c8f40 COOL_C=36.0 ALLOW_ERRORS=1
OUT=results/nd/m9_soak3_sm8750; mkdir -p $OUT; LOG=$OUT/m9.log
PY=(env -u PYTHONPATH .venv/bin/python)
REQ=reports/data/nd_m9_first20.json; MODEL=Llama-3.2-3B-Instruct-Q4_0-pure-embq8.gguf
DEADLINE=$(date -j -f '%Y-%m-%d %H:%M:%S' '2026-11-20 12:00:00' +%s)
say() { echo "$(date '+%F %T') $*" | tee -a $LOG; }
say "M9-S54 driver start; waiting for M9-44 and M9-S49"
grep -q '^## Amendment M9-S54' reports/nd/m9_cause_prereg.md || { say "M9-S54 not in the pre-registration; stop"; exit 1; }
while pgrep -f "run_m9_44.sh|run_m9_s49.sh" > /dev/null; do sleep 60; done
[[ "$(adb get-state 2>/dev/null)" == device ]] || { say "SM8750 not connected; stop"; exit 1; }
soc=$(adb shell getprop ro.soc.model < /dev/null | tr -d '\r'); [[ $soc == SM8750* ]] || { say "board is $soc; stop"; exit 1; }
while [[ -n "$(adb shell pidof llama-server test-backend-ops < /dev/null 2>/dev/null | tr -d '\r')" ]]; do sleep 30; done
print "probs $REQ $MODEL npu S54 $OUT/S54.jsonl 99b95488c" > $OUT/S54.jobs
ND_LANE_ENV="GGML_HEXAGON_NHVX=3" REPS=100 DEADLINE=$DEADLINE zsh bench/nd_queue.sh $OUT/S54.jobs $LOG
hw=$(grep -o "hwinfo: threads [0-9]*" $OUT/S54.lane.log | head -1); off=$(grep -o 'offloaded [0-9]*/[0-9]* layers' $OUT/S54.lane.log | head -1)
[[ $hw == "hwinfo: threads 3" ]] && say "lane: $hw; $off (valid)" || say "WARNING lane log reads '$hw', not 3 threads"
"${PY[@]}" -c "
import json, sys, collections; sys.path.insert(0, '.')
from bench.nd_tune import odd_calls, record_hash
rows = [json.loads(l) for l in open('$OUT/S54.jsonl')]
o = odd_calls(rows)
first = sum(1 for x in o['odd_calls'] if x['call'] < 1000); second = o['odd'] - first
by = collections.defaultdict(set)
for r in rows[2:]:
    if r.get('tokens'): by[r['id']].add(record_hash(r['tokens']))
n = o['odd']; reading = 'no odd call in 1,998' if n == 0 else 'rare' if n <= 5 else 'not clean at this depth'
res = {'calls': len(rows), 'odd': n, 'odd_first_1000': first, 'odd_second_1000': second, 'failed': o['failed'],
       'prompts_varying': sum(len(v) > 1 for v in by.values()), 'at_replies': sum('@' * 20 in (r.get('reply') or '') for r in rows),
       'odd_calls': o['odd_calls'], 'reading': reading}
json.dump(res, open('$OUT/result.json', 'w'), indent=1); print(reading, n, 'odd of', len(rows) - 2)" > $OUT/reading.txt 2>&1
say "M9-S54 done: $(cat $OUT/reading.txt)"
