#!/bin/zsh
# Amendment M9-S128 + note 1 (reports/nd/m9_cause_prereg.md): the agent at the default under stress, SM8650. M9-S93's system,
# episodes, benchmark command and date check; arms H_a then H_b at the default (4 threads), BOTH hot: a 120-call warm-up on ST-1's
# long prompts (not counted) right before H_a, H_b straight after H_a with no cooling. Temperature + episodes done every 30 s
# (episodes.tsv). Reading: bench.nd_decisions H_a vs H_b against M9-S93's D_a vs D_b (bench.nd_s128). Deletes nothing.
#   nohup caffeinate -dimsu zsh results/nd/run_m9_s128.sh > results/nd/m9_s128_sm8650.out 2>&1 < /dev/null &
set -u
cd "${0:A:h}/../.."
export ANDROID_SERIAL=${ANDROID_SERIAL:-ab8f6592} COOL_C=35.1
WAIT_FOR=${WAIT_FOR:-"run_m9_s127.sh"}
OUT=results/nd/m9_s128_sm8650; mkdir -p $OUT; LOG=$OUT/m9.log
PY=(env -u PYTHONPATH .venv/bin/python)
MODEL=Llama-3.2-3B-Instruct-Q4_0-pure-embq8.gguf; IDS=reports/data/nd_stress_ids.json
EP=(dev_A03_bfp_suction dev_A04_strainer_choke dev_A05_fcv_caught dev_A06_fcv_seize_repeat dev_B03_tube_leak_slow dev_B04_cbd_left_open dev_B05_tube_leak_repeat dev_C03_wet_coal_mild dev_C04_feeder_trip_caught dev_C05_low_cv_coal dev_C06_wet_coal_repeat dev_D02_low_primary_air dev_D04_low_pa_caught dev_E01_fouling_drift dev_E02_fouling_drift dev_E03_fouling_drift dev_N03_normal dev_N04_normal)
REF=results/nd/m9_agent_sm8650/ticks_D_a_D_b.json
say() { echo "$(date '+%F %T') $*" | tee -a $LOG; }
temp() { "${PY[@]}" -m bench.board temp 2>/dev/null | "${PY[@]}" -c 'import json,sys; d=json.load(sys.stdin); print(d.get("cpu_max_c"))'; }
watch_eps() {   # name: every 30 s, laptop time, episodes completed, cpu_max_c
  while true; do echo "$(date '+%F_%T') $1 $(ls results/benchmarks/$1/*summary.json 2>/dev/null | wc -l | tr -d ' ') $(temp)" >> $OUT/episodes.tsv; sleep 30; done; }
say "M9-S128 driver start; waiting for: $WAIT_FOR"
grep -q 'M9-S128 — the agent at the default under stress' reports/nd/m9_cause_prereg.md && grep -q '^\*\*M9-S128 note 1' reports/nd/m9_cause_prereg.md || { say "M9-S128 (with note 1) not in the pre-registration; stop"; exit 1; }
[ -s $REF ] || { say "M9-S93 reference $REF missing; stop"; exit 1; }
[ "$(shasum -a 256 $IDS | cut -c1-16)" = a3fc2c5309dcc5a5 ] || { say "$IDS differs; stop"; exit 1; }
for e in $EP; do [ -s data/episodes_dev/$e/timeseries.csv ] || { say "episode $e missing; stop"; exit 1; }; done
grep -q 'def npu_lane_env' bench/benchmark.py && grep -q 'ND_DATE_STRING' fieldmind/runtime/llm_backend.py || { say "agent switches missing; stop"; exit 1; }
while pgrep -f "$WAIT_FOR" > /dev/null; do sleep 60; done
[[ "$(adb get-state 2>/dev/null)" == device ]] || { say "SM8650 not connected; stop"; exit 1; }
soc=$(adb shell getprop ro.soc.model < /dev/null | tr -d '\r'); [[ $soc == SM8650* ]] || { say "board is $soc; stop"; exit 1; }
while [[ -n "$(adb shell pidof llama-server test-backend-ops genie-t2t-run app_process < /dev/null 2>/dev/null | tr -d '\r')" ]]; do sleep 30; done

# 3.3 date check (one start, /apply-template only, no model call)
PIN_DATE="26 Jul 2024"
"${PY[@]}" -m bench.board start npu $MODEL > $OUT/datecheck.start.txt 2>&1 || { say "date-check start failed; stop"; exit 1; }
"${PY[@]}" - "$PIN_DATE" > $OUT/datecheck.json 2>&1 <<'PYEOF'
import json, sys, urllib.request
pin = sys.argv[1]
def render(extra):
    body = {"messages": [{"role": "user", "content": "date check"}]} | extra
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

# warm-up (not counted): 120 calls on ST-1's long prompts at the default, then straight into H_a
"${PY[@]}" -m bench.board start npu $MODEL < /dev/null > $OUT/warmup.start.txt 2>&1 || { say "warm-up start failed; stop"; exit 1; }
for i in {1..150}; do curl -s -m 2 http://127.0.0.1:8080/health | grep -q ok && break; sleep 2; done
say "warm-up start cpu_max_c=$(temp)"
"${PY[@]}" -m bench.nd_stress run $IDS --url http://127.0.0.1:8080 --session WARMUP --reps 10 --out $OUT/warmup.jsonl --lane npu --stop-after-fails 3 < /dev/null > $OUT/warmup.client.txt 2>&1
"${PY[@]}" -m bench.board stop < /dev/null > /dev/null 2>&1
say "warm-up end: rows $(wc -l < $OUT/warmup.jsonl | tr -d ' '); cpu_max_c=$(temp)"
unset ND_LANE_ENV
for arm in H_a H_b; do
  name=m9s128_$arm
  say "arm $arm (default, hot, no cooling) start: ND_DATE_STRING='${ND_DATE_STRING:-}' cpu_max_c=$(temp)"
  watch_eps $name & wp=$!
  env -u PYTHONPATH scripts/benchmark.sh $name ${EP[@]} --overlay configs/bev_ideas.yaml --merge-rule hybrid --plain > $OUT/$arm.out 2>&1; rc=$?
  kill $wp 2>/dev/null; wait $wp 2>/dev/null
  mkdir -p $OUT/$arm; rsync -a results/benchmarks/$name/ $OUT/$arm/
  nep=$(ls results/benchmarks/$name/*summary.json 2>/dev/null | wc -l | tr -d ' ')
  okthr=0; for lf in results/benchmarks/$name/*lanes.txt(N); do awk '/^== npu/{f=1;next} /^== /{f=0} f' $lf | grep -q "hwinfo: threads 4," && okthr=$((okthr+1)); done
  say "arm $arm end rc=$rc: episodes $nep / ${#EP}; lanes with 'hwinfo: threads 4' $okthr / $nep; cpu_max_c=$(temp)"
  [ $rc -eq 0 ] || { say "arm $arm: benchmark rc=$rc; stop"; exit 1; }
done
"${PY[@]}" -m bench.nd_decisions results/benchmarks/m9s128_H_a results/benchmarks/m9s128_H_b --recorded-rule hybrid \
  --rules published,model,hybrid,belief_only --out $OUT/ticks_H_a_H_b.json > $OUT/decisions_H_a_H_b.txt 2>&1
"${PY[@]}" -m bench.nd_s128 read $OUT/ticks_H_a_H_b.json $REF > $OUT/reading.json 2>&1
say "M9-S128 done: $(cat $OUT/reading.json | tr -d '\n' | cut -c1-400)"
