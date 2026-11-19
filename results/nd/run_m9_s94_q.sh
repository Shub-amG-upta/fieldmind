#!/bin/zsh
# _q copy (20 Nov 04:56, Shubham: queue by importance): identical to run_m9_s94.sh except DEADLINE (start cutoff) moved to 21 Nov 06:00.
# Amendment M9-S94 (7.5 / B3, v75): long prompts (L, nd_long27.json) and multi-turn chats (M, nd_multiturn20.json),
# default vs GGML_HEXAGON_NHVX=1, palindromic D_a F_a F_b D_b, each arm L then M; date pinned if honoured. Deletes nothing.
#   nohup caffeinate -dimsu zsh results/nd/run_m9_s94.sh > results/nd/m9_s94.out 2>&1 < /dev/null &
set -u
cd "${0:A:h}/../.."
export ANDROID_SERIAL=ab8f6592 COOL_C=35.1 ALLOW_ERRORS=1
OUT=results/nd/m9_longprompt_sm8650; mkdir -p $OUT; LOG=$OUT/m9.log
PY=(env -u PYTHONPATH .venv/bin/python)
MODEL=Llama-3.2-3B-Instruct-Q4_0-pure-embq8.gguf
DEADLINE=$(date -j -f '%Y-%m-%d %H:%M:%S' '2026-11-21 06:00:00' +%s)
say() { echo "$(date '+%F %T') $*" | tee -a $LOG; }
say "M9-S94 driver start"
grep -q '^## Amendment M9-S94' reports/nd/m9_cause_prereg.md || { say "M9-S94 not in the pre-registration; stop"; exit 1; }
for f in reports/data/nd_long27.json reports/data/nd_multiturn20.json; do [ -s $f ] || { say "$f missing; stop"; exit 1; }; done
grep -q 'req.get("messages")' bench/nd_probs.py || { say "nd_probs without multi-turn support; stop"; exit 1; }
[[ "$(adb get-state 2>/dev/null)" == device ]] || { say "SM8650 not connected; stop"; exit 1; }
soc=$(adb shell getprop ro.soc.model < /dev/null | tr -d '\r'); [[ $soc == SM8650* ]] || { say "board is $soc; stop"; exit 1; }
while [[ -n "$(adb shell pidof llama-server test-backend-ops genie-t2t-run < /dev/null 2>/dev/null | tr -d '\r')" ]]; do sleep 30; done

# 3.3 date check (one start, /apply-template only, no model call), as run_m9_s84.sh
PIN_DATE="26 Jul 2024"
"${PY[@]}" -m bench.board start npu $MODEL > $OUT/datecheck.start.txt 2>&1 || { say "date-check start failed; stop"; exit 1; }
"${PY[@]}" - "$PIN_DATE" > $OUT/datecheck.json 2>&1 <<'PYEOF'
import json, sys, urllib.request
pin = sys.argv[1]
req = json.load(open('reports/data/nd_m9_first20.json'))['requests'][0]
def render(extra):
    body = {"messages": [{"role": "user", "content": req["prompt"]}]} | extra
    r = urllib.request.Request("http://localhost:8080/apply-template", data=json.dumps(body).encode(),
                               headers={"Content-Type": "application/json"}, method="POST")
    with urllib.request.urlopen(r, timeout=60) as f:
        return json.loads(f.read()).get("prompt", "")
try:
    plain = render({}); pinned = render({"chat_template_kwargs": {"date_string": pin}})
    out = {"plain_date_line": [l for l in plain.splitlines() if "Today Date" in l],
           "pinned_date_line": [l for l in pinned.splitlines() if "Today Date" in l]}
    out["honoured"] = any(pin in l for l in out["pinned_date_line"]) and not any(pin in l for l in out["plain_date_line"])
except Exception as e:
    out = {"error": str(e)[:300], "honoured": False}
print(json.dumps(out))
PYEOF
"${PY[@]}" -m bench.board stop > /dev/null 2>&1
if grep -q '"honoured": true' $OUT/datecheck.json; then export ND_DATE_STRING="$PIN_DATE"; PINNED=1; say "date check: honoured; arms pin '$PIN_DATE' ($(cat $OUT/datecheck.json))"
else unset ND_DATE_STRING; PINNED=0; say "date check: NOT honoured; arms run unpinned ($(cat $OUT/datecheck.json))"; fi
last=$(( $(date +%s) - 600 ))
for spec in "D_a def" "F_a fix" "F_b fix" "D_b def"; do
  arm=${spec%% *}; v=${spec#* }
  [ $(date +%s) -ge $DEADLINE ] && { say "deadline reached: $arm not run"; break; }
  if [ $PINNED -eq 0 ]; then h=$(date +%H%M); while [ $h -ge 2020 ] && [ $h -lt 2100 ]; do sleep 60; h=$(date +%H%M); done; fi
  envs=""; want=4; [[ $v == fix ]] && { envs="GGML_HEXAGON_NHVX=1"; want=1; }
  : > $OUT/$arm.jobs
  for set in L M; do
    req=reports/data/nd_long27.json; [[ $set == M ]] && req=reports/data/nd_multiturn20.json
    [ -s $OUT/${arm}_$set.analysis.json ] && { say "$arm $set: done before, skipped"; continue; }
    print "probs $req $MODEL npu ${arm}_$set $OUT/${arm}_$set.jsonl 99b95488c" >> $OUT/$arm.jobs
  done
  [ -s $OUT/$arm.jobs ] || continue
  say "arm $arm ($v) env '$envs'"
  ND_LANE_ENV="$envs" REPS=5 DEADLINE=$DEADLINE LAST_END=$last zsh bench/nd_queue.sh $OUT/$arm.jobs $LOG; rc=$?; last=$(date +%s)
  [ $rc -eq 0 ] || { say "arm $arm: queue rc=$rc; stop"; exit 1; }
  for set in L M; do
    f=$OUT/${arm}_$set; [ -s $f.jsonl ] || continue
    [ -s $f.analysis.json ] || "${PY[@]}" -m bench.nd_probs analyse $f.jsonl > $f.analysis.json 2>&1
    hw=$(grep -o "hwinfo: threads [0-9]*" $f.lane.log | head -1)
    [[ $hw == "hwinfo: threads $want" ]] || say "${arm}_$set: thread count not $want ($hw): arm not valid"
    [ $PINNED -eq 1 ] && say "${arm}_$set: rows with the pinned date $(grep -c '"date_string": "26 Jul 2024"' $f.jsonl) / $(wc -l < $f.jsonl)"
    s=$(ND_DATE_STRING= "${PY[@]}" -c "
import json,sys,statistics,re; sys.path.insert(0,'.')
from bench.nd_probs import analyse
from bench.nd_tune import record_hash, odd_calls
rows=[json.loads(l) for l in open('$f.jsonl')]
by={}
for r in rows[2:]:
    if r.get('tokens'): by.setdefault(r['id'],set()).add(record_hash(r['tokens']))
lat=[r['latency_ms'] for r in rows if r.get('latency_ms')]
nulls=sum(1 for r in rows if any(t.get('logprob') is None for t in (r.get('tokens') or [])))
lt=open('$f.lane.log',errors='ignore').read()
pt=[int(x) for x in re.findall(r'prompt eval time = +[\\d.]+ ms / +(\\d+) tokens',lt)]
print('share', list(analyse(rows[2:]).values())[0]['jitter']['share_bit_identical'], 'varying', sum(len(v)>1 for v in by.values()), 'odd', odd_calls(rows)['odd'], 'nulls', nulls, 'failed', sum(r['status']!='ok' for r in rows), 'median_s', round(statistics.median(lat)/1000,3) if lat else None, 'prompt_tokens_median', statistics.median(pt) if pt else None)")
    say "${arm}_$set done: $hw; $s"
  done
done
say "M9-S94 done"
