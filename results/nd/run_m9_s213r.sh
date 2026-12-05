#!/bin/zsh
# Amendment M9-S213r (reports/nd/m9_cause_prereg.md; design S, run G; M9-G1b driver, six distinct prompts): Genie calls in pairs, concurrent vs sequential, same <= 80 C gate.
# SM8750; M9-G1's engine, files and checks; bench/nd_genie_pair.py (144 steps, 288 calls per mode). Cool start >= 10 min and <= 42.0 C.
# Resumable (the runner skips done steps); deletes nothing. Read: python -m bench.nd_g1b read results/nd/m9_s213r_sm8750/pairs.jsonl
#   nohup caffeinate -dimsu zsh results/nd/run_m9_s213r.sh > results/nd/m9_s213r_sm8750.out 2>&1 < /dev/null &
set -u
cd "${0:A:h}/../.."
export ANDROID_SERIAL=${ANDROID_SERIAL:-1d9c8f40}; COOL_C=${COOL_C_SM8750:-42.0}; HOLD_C=80
OUT=results/nd/m9_s213r_sm8750; mkdir -p $OUT; LOG=$OUT/run.log
PY=(env -u PYTHONPATH .venv/bin/python)
GB=/data/local/tmp/genie_bundle; CFG=genie_config_nd_cap200_sm8750.json; G1400=reports/data/nd_genie_distinct_1400_r.json
say() { echo "$(date '+%F %T') $*" | tee -a $LOG; }
temp() { "${PY[@]}" -m bench.board temp < /dev/null 2>/dev/null | .venv/bin/python -c 'import json,sys; print(json.load(sys.stdin).get("cpu_max_c"))'; }
cool() { local c; while true; do c=$(temp); [[ $c != None ]] && [ $(( $(date +%s) - $1 )) -ge 600 ] && awk "BEGIN{exit !($c <= $COOL_C)}" && break; sleep 30; done; say "cooled to $c C"; }
busy() { [[ -n "$(adb shell pidof llama-server genie-t2t-run bev-decide < /dev/null 2>/dev/null | tr -d '\r')" ]]; }

say "M9-S213r driver start (SM8750)"
grep -q '^## Amendment M9-S213r ' reports/nd/m9_cause_prereg.md || { say "M9-S213r not in the pre-registration; stop"; exit 1; }
[ "$(shasum -a 256 $G1400 | cut -c1-16)" = 7e77906cff224954 ] || { say "distinct prompt set differs; stop"; exit 1; }
[[ "$(adb get-state 2>/dev/null)" == device ]] || { say "board not connected; stop"; exit 1; }
soc=$(adb shell getprop ro.soc.model < /dev/null | tr -d '\r'); [[ $soc == SM8750* ]] || { say "board is $soc; stop"; exit 1; }
got=$(adb shell sha256sum $GB/$CFG < /dev/null | cut -c1-16); [ "$got" = 319fca35cefd07c1 ] || { say "$CFG sha $got != 319fca35cefd07c1; stop"; exit 1; }
for pair in 1:30af6945552a8121 2:9d81ad6765643e58 3:04c4e755c08e3c26; do
  n=${pair%%:*}; want=${pair##*:}
  got=$(adb shell sha256sum $GB/llama_v3_2_1b_instruct_w4a16_DEFAULT_W4A16_part_${n}_of_3.bin < /dev/null | cut -c1-16)
  [ "$got" = "$want" ] || { say "context binary $n sha $got != $want; stop"; exit 1; }
done
while busy; do say "a model process is running on the board; waiting"; sleep 60; done


GEN=(--serial $ANDROID_SERIAL --ld-path /data/local/tmp/qairt/lib/aarch64-android --adsp-path /data/local/tmp/qairt/lib/hexagon-v79/unsigned --config $CFG --hold-c $HOLD_C)
cool $(( $(date +%s) - 600 ))
while busy; do say "a model process is running on the board; waiting"; sleep 60; done
"${PY[@]}" -m bench.board temp > $OUT/before.json 2>&1
say "M9-S213r start cpu_max_c=$(temp)"; t0=$(date +%s)
"${PY[@]}" -m bench.nd_genie_pair run $G1400 ${GEN[@]} --out $OUT/pairs.jsonl > $OUT/client.txt 2>&1 < /dev/null; rc=$?
"${PY[@]}" -m bench.board temp > $OUT/after.json 2>&1
"${PY[@]}" -m bench.nd_g1b read $OUT/pairs.jsonl > $OUT/reading.json 2>&1
say "M9-S213r done rc=$rc after $(( ($(date +%s) - t0) / 60 )) min: $(.venv/bin/python -c "import json; r=json.load(open('$OUT/reading.json')); print(r.get('validity'), r.get('concurrent'), r.get('sequential'), r.get('overlap_share'), r.get('p_two_sided'), r.get('reading'))" 2>&1)"
