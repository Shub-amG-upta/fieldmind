#!/bin/zsh
# Amendment M9-S121 (reports/nd/m9_cause_prereg.md; design S, driver and run G): does keeping the chip cool fix Qualcomm Genie?
# SM8750, ST-2 arm A2 exactly (Genie, Llama 3.2 1B bundle, cap-200 config, the six 1,400-token prompts x 50 = 300 calls per arm).
#   C  cool start, then every call starts only at cpu_max_c <= 80 C (bench.nd_genie run --hold-c 80, polled every 5 s)
#   B  cool start, back to back (the ST-2 A2 repeat; positive control)
# Both arms log the start temperature of every call on its row (--temp-each-call). Cool start = >= 10 min idle and <= 36.0 C.
# Waits for the driver whose pid is $1 (M9-S118's) to exit. Deletes nothing; an arm with an analysis file is skipped (resume).
#   nohup caffeinate -dimsu zsh results/nd/run_m9_s121.sh <pid> > results/nd/m9_s121_sm8750.out 2>&1 < /dev/null &
set -u
cd "${0:A:h}/../.."
export ANDROID_SERIAL=1d9c8f40; COOL_C=36.0; HOLD_C=80
OUT=results/nd/m9_s121_sm8750; mkdir -p $OUT; LOG=$OUT/run.log
PY=(env -u PYTHONPATH .venv/bin/python)
GB=/data/local/tmp/genie_bundle; CFG=genie_config_nd_cap200_sm8750.json; G1400=reports/data/nd_stress_genie_1400.json
GEN=(--serial $ANDROID_SERIAL --ld-path /data/local/tmp/qairt/lib/aarch64-android --adsp-path /data/local/tmp/qairt/lib/hexagon-v79/unsigned --config $CFG)
say() { echo "$(date '+%F %T') $*" | tee -a $LOG; }
temp() { "${PY[@]}" -m bench.board temp < /dev/null 2>/dev/null | .venv/bin/python -c 'import json,sys; print(json.load(sys.stdin).get("cpu_max_c"))'; }
cool() { local c; while true; do c=$(temp); [[ $c != None ]] && [ $(( $(date +%s) - $1 )) -ge 600 ] && awk "BEGIN{exit !($c <= $COOL_C)}" && break; sleep 30; done; say "cooled to $c C"; }

WAITP=${1:-}
say "M9-S121 driver start (SM8750); waiting for pid ${WAITP:-none}"
grep -q '^## Amendment M9-S121' reports/nd/m9_cause_prereg.md && grep -q '^\*\*M9-S121 runner note 1' reports/nd/m9_cause_prereg.md || { say "M9-S121 or its runner note 1 not in the pre-registration; stop"; exit 1; }
[ "$(shasum -a 256 $G1400 | cut -c1-16)" = 53128df5dbe61353 ] || { say "1,400 set differs; stop"; exit 1; }
[[ -n $WAITP ]] && while kill -0 $WAITP 2>/dev/null; do sleep 60; done
[[ "$(adb get-state 2>/dev/null)" == device ]] || { say "board not connected; stop"; exit 1; }
soc=$(adb shell getprop ro.soc.model < /dev/null | tr -d '\r'); [[ $soc == SM8750* ]] || { say "board is $soc; stop"; exit 1; }
got=$(adb shell sha256sum $GB/$CFG < /dev/null | cut -c1-16); [ "$got" = 319fca35cefd07c1 ] || { say "$CFG sha $got != 319fca35cefd07c1 (ST-2 A2's); stop"; exit 1; }
while [[ -n "$(adb shell pidof llama-server llama-perplexity genie-t2t-run app_process < /dev/null 2>/dev/null | tr -d '\r')" ]]; do say "a model process is running; waiting"; sleep 60; done

last=$(( $(date +%s) - 600 ))
for spec in "C hold" "B free"; do
  read -r arm mode <<< "$spec"
  [ -s $OUT/$arm.analysis.json ] && { say "arm $arm: done before, skipped"; continue; }
  cool $last
  "${PY[@]}" -m bench.board temp > $OUT/$arm.before.json 2>&1
  hold=(); [[ $mode == hold ]] && hold=(--hold-c $HOLD_C)
  say "arm $arm start ($mode${hold:+, every call at cpu <= $HOLD_C C}) cpu_max_c=$(temp)"
  t0=$(date +%s)
  "${PY[@]}" -m bench.nd_genie run $G1400 --session $arm --reps 50 ${GEN[@]} ${hold[@]} --temp-each-call --out $OUT/$arm.jsonl > $OUT/$arm.client.txt 2>&1 < /dev/null; rc=$?
  last=$(date +%s)
  "${PY[@]}" -m bench.board temp > $OUT/$arm.after.json 2>&1
  "${PY[@]}" -m bench.nd_stress analyse $OUT/$arm.jsonl > $OUT/$arm.analysis.json 2>&1
  say "arm $arm end rc=$rc after $(( (last - t0) / 60 )) min: $(.venv/bin/python -c "
import json; d=list(json.load(open('$OUT/$arm.analysis.json')).values())[0]; d.pop('varying_ids', None)
rows=[json.loads(l) for l in open('$OUT/$arm.jsonl')]; st=[r['start_cpu_c'] for r in rows if r.get('start_cpu_c') is not None]
print(d, '| start cpu min/median/max', min(st), sorted(st)[len(st)//2], max(st), '| waited', round(sum(r.get('hold_wait_s', 0) for r in rows)/60, 1), 'min')")"
done
oc=$(.venv/bin/python -c "import json; print(list(json.load(open('$OUT/C.analysis.json')).values())[0]['odd'])")
ob=$(.venv/bin/python -c "import json; print(list(json.load(open('$OUT/B.analysis.json')).values())[0]['odd'])")
if [ $ob -lt 5 ] && [ $oc -eq 0 ]; then rd="3 no reading (B < 5 odd)"
elif [ $oc -ge 1 ]; then rd="2 heat is not the whole cause (C >= 1 odd)$([ $ob -lt 5 ] && echo '; note B < 5 odd as well')"
else rd="1 staying below 80 C fixes Genie"; fi
say "M9-S121 done: C odd $oc, B odd $ob -> reading $rd"
