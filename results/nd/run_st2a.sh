#!/bin/zsh
# Amendment ST-2a: arm A rerun (cap200) with the 1,400-token prompts only, 50 reps x 6 = 300 calls, SM8650. Same checks and
# cooling as run_st2.sh. Deletes nothing; skipped if A2.analysis.json exists.
#   run by chain_sm8650_i.sh after run_st2.sh
set -u
cd "${0:A:h}/../.."
export ANDROID_SERIAL=ab8f6592; COOL_C=35.1
OUT=results/nd/st2_sm8650; mkdir -p $OUT; LOG=$OUT/st2.log
PY=(env -u PYTHONPATH .venv/bin/python)
GREQ=reports/data/nd_stress_genie_1400.json; GB=/data/local/tmp/genie_bundle; CFG=genie_config_nd_cap200.json
say() { echo "$(date '+%F %T') $*" | tee -a $LOG; }
temp() { "${PY[@]}" -m bench.board temp < /dev/null 2>/dev/null | .venv/bin/python -c 'import json,sys; print(json.load(sys.stdin).get("cpu_max_c"))'; }
say "ST-2a driver start"
grep -q '^## Amendment ST-2a' reports/nd/m9_cause_prereg.md || { say "ST-2a not in the pre-registration; stop"; exit 1; }
[ "$(shasum -a 256 $GREQ | cut -c1-16)" = 53128df5dbe61353 ] || { say "prompt file differs from the registered sha256; stop"; exit 1; }
[ -s $OUT/A2.analysis.json ] && { say "arm A2: done before, skipped"; exit 0; }
[[ "$(adb get-state 2>/dev/null)" == device ]] || { say "board not connected; stop"; exit 1; }
soc=$(adb shell getprop ro.soc.model < /dev/null | tr -d '\r'); [[ $soc == SM8650* ]] || { say "board is $soc; stop"; exit 1; }
got=$(adb shell sha256sum $GB/$CFG < /dev/null | cut -c1-16); [ "$got" = 50db12eb5c0cf3f2 ] || { say "$CFG sha $got; stop"; exit 1; }
while [[ -n "$(adb shell pidof llama-server genie-t2t-run < /dev/null 2>/dev/null | tr -d '\r')" ]]; do sleep 30; done
start=$(date +%s)
while true; do c=$(temp); [[ $c != None ]] && [ $(( $(date +%s) - start )) -ge 600 ] && awk "BEGIN{exit !($c <= $COOL_C)}" && break; sleep 30; done
say "cooled to $c C"
"${PY[@]}" -m bench.board temp > $OUT/A2.before.json 2>&1
say "arm A2 start (Genie $CFG, 1,400-token prompts, reps 50) cpu_max_c=$(temp)"
"${PY[@]}" -m bench.nd_genie run $GREQ --session A2 --reps 50 --config $CFG --out $OUT/A2.jsonl > $OUT/A2.client.txt 2>&1 < /dev/null; rc=$?
"${PY[@]}" -m bench.board temp > $OUT/A2.after.json 2>&1
"${PY[@]}" -m bench.nd_stress analyse $OUT/A2.jsonl > $OUT/A2.analysis.json 2>&1
say "arm A2 end rc=$rc: $(.venv/bin/python -c "import json; d=list(json.load(open('$OUT/A2.analysis.json')).values())[0]; d.pop('varying_ids'); print(d)") cpu_max_c=$(temp)"
say "ST-2a done"
