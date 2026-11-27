#!/bin/zsh
# Amendment M9-S193 (B1 with the final fix, v75): the agent (m6 system, m6 18 dev episodes) at the default vs the HMX cap (pin-hmxcap, ND_HMX_NHVX=1),
# palindromic D_a C_a C_b D_b, date pinned if the board honours it. Deletes nothing; copies each arm's benchmark folder
# to results/nd/m9_agent_sm8650/ for the sync.
#   nohup caffeinate -dimsu zsh results/nd/run_m9_s193.sh > results/nd/m9_s193.out 2>&1 < /dev/null &
set -u
cd "${0:A:h}/../.."
export ANDROID_SERIAL=ab8f6592 COOL_C=35.1
OUT=results/nd/m9_s193_agent_sm8650; mkdir -p $OUT; LOG=$OUT/m9.log
PY=(env -u PYTHONPATH .venv/bin/python)
MODEL=Llama-3.2-3B-Instruct-Q4_0-pure-embq8.gguf
EP=(dev_A03_bfp_suction dev_A04_strainer_choke dev_A05_fcv_caught dev_A06_fcv_seize_repeat dev_B03_tube_leak_slow dev_B04_cbd_left_open dev_B05_tube_leak_repeat dev_C03_wet_coal_mild dev_C04_feeder_trip_caught dev_C05_low_cv_coal dev_C06_wet_coal_repeat dev_D02_low_primary_air dev_D04_low_pa_caught dev_E01_fouling_drift dev_E02_fouling_drift dev_E03_fouling_drift dev_N03_normal dev_N04_normal)
DEADLINE=$(date -j -f '%Y-%m-%d %H:%M:%S' '2026-12-01 08:00:00' +%s)
say() { echo "$(date '+%F %T') $*" | tee -a $LOG; }
say "M9-S193 driver start"
CAP=/data/local/tmp/llm/nd_m3/pin-hmxcap
grep -q '^## Amendment M9-S193' reports/nd/m9_cause_prereg.md || { say "M9-S193 not in the pre-registration; stop"; exit 1; }
for e in $EP; do [ -s data/episodes_dev/$e/timeseries.csv ] || { say "episode $e missing; stop"; exit 1; }; done
grep -q 'def npu_lane_pkg' bench/benchmark.py && grep -q 'def npu_lane_env' bench/benchmark.py && grep -q 'ND_DATE_STRING' fieldmind/runtime/llm_backend.py || { say "agent switches missing; stop"; exit 1; }
[[ "$(adb get-state 2>/dev/null)" == device ]] || { say "SM8650 not connected; stop"; exit 1; }
soc=$(adb shell getprop ro.soc.model < /dev/null | tr -d '\r'); [[ $soc == SM8650* ]] || { say "board is $soc; stop"; exit 1; }
[ "$(adb shell sha256sum $CAP/lib/libggml-hexagon.so < /dev/null | cut -c1-16)" = fec6e353f829c62f ] || { say "pin-hmxcap libggml-hexagon differs or missing; stop"; exit 1; }
while [[ -n "$(adb shell pidof llama-server test-backend-ops genie-t2t-run < /dev/null 2>/dev/null | tr -d '\r')" ]]; do sleep 30; done

temp() { "${PY[@]}" -m bench.board temp 2>/dev/null | "${PY[@]}" -c 'import json,sys; d=json.load(sys.stdin); print(d.get("cpu_max_c"))'; }
cool_between_arms() {   # >= 10 min since the last arm and cpu_max_c <= COOL_C
  local t0=$1
  while true; do
    local c=$(temp)
    say "cool cpu_max_c=$c waited=$(( $(date +%s) - t0 ))s"
    [[ $c != None ]] && [ $(( $(date +%s) - t0 )) -ge 600 ] && awk "BEGIN{exit !($c <= $COOL_C)}" && return
    sleep 30
  done
}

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

last=$(( $(date +%s) - 600 ))
for spec in "D_a def" "C_a cap" "C_b cap" "D_b def"; do
  arm=${spec%% *}; v=${spec#* }; name=m9s193_$arm
  if [ -s results/benchmarks/$name/RESULTS.md ] && [ $(ls results/benchmarks/$name/*summary.json 2>/dev/null | wc -l) -ge ${#EP} ]; then say "arm $arm: done before, skipped"; continue; fi
  [ $(date +%s) -ge $DEADLINE ] && { say "deadline reached: $arm not run"; break; }
  cool_between_arms $last
  if [ $PINNED -eq 0 ]; then h=$(date +%H%M); while [ $h -ge 2020 ] && [ $h -lt 2100 ]; do sleep 60; h=$(date +%H%M); done; fi
  if [[ $v == cap ]]; then export ND_LANE_ENV="ND_HMX_NHVX=1" ND_LANE_PKG=$CAP; else unset ND_LANE_ENV ND_LANE_PKG; fi
  say "arm $arm ($v) start: ND_LANE_ENV='${ND_LANE_ENV:-}' ND_LANE_PKG='${ND_LANE_PKG:-}' ND_DATE_STRING='${ND_DATE_STRING:-}' cpu_max_c=$(temp)"
  env -u PYTHONPATH scripts/benchmark.sh $name ${EP[@]} --overlay configs/bev_ideas.yaml --merge-rule hybrid --plain > $OUT/$arm.out 2>&1; rc=$?
  last=$(date +%s)
  mkdir -p $OUT/$arm; rsync -a results/benchmarks/$name/ $OUT/$arm/
  want=4
  nep=$(ls results/benchmarks/$name/*summary.json 2>/dev/null | wc -l | tr -d ' ')
  okthr=0; for lf in results/benchmarks/$name/*lanes.txt(N); do npu=$(awk '/^== npu/{f=1;next} /^== /{f=0} f' $lf)
    capline=0; print -r -- "$npu" | grep -q "nd hmxcap: HMX matmuls use 1 HVX threads" && capline=1
    print -r -- "$npu" | grep -q "hwinfo: threads $want," && { [[ $v == cap && $capline == 1 ]] || [[ $v == def && $capline == 0 ]]; } && okthr=$((okthr+1)); done
  unus=$("${PY[@]}" -c "
import re
rows=[l.split('|') for l in open('results/benchmarks/$name/RESULTS.md') if l.startswith('|')]
h=[c.strip() for c in rows[0]]; k=h.index('unusable')
print(sum(int(r[k]) for r in rows[2:] if r[k].strip().isdigit()))" 2>/dev/null)
  say "arm $arm end rc=$rc: episodes $nep / ${#EP}; lanes files with threads $want and the right cap line $okthr / $nep; unusable calls ${unus:-?}; cpu_max_c=$(temp)"
  [ $rc -eq 0 ] || { say "arm $arm: benchmark rc=$rc; stop"; exit 1; }
done
if [ -s results/benchmarks/m9s193_D_b/RESULTS.md ] && [ -s results/benchmarks/m9s193_C_b/RESULTS.md ]; then
  for pair in "D_a D_b" "C_a C_b" "D_a C_a"; do a=${pair% *}; b=${pair#* }
    "${PY[@]}" -m bench.nd_decisions results/benchmarks/m9s193_$a results/benchmarks/m9s193_$b --recorded-rule hybrid \
      --rules published,model,hybrid,belief_only --out $OUT/ticks_${a}_${b}.json > $OUT/decisions_${a}_${b}.txt 2>&1
    say "nd_decisions $a vs $b rc=$?"
  done
fi
say "M9-S193 done"
