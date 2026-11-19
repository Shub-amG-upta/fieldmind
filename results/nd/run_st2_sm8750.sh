#!/bin/zsh
# ST-2 note G4: SM8750 copy (G) of S's ST-2 (Genie under harsher stress), Llama 3.2 1B bundle. Arms: T (n-threads 8, 300),
# B (cap60 + a loaded llama-server CPU lane, 300), L (cap60, 900 calls), A2 (cap200 on the 6 1,400-token prompts, 300).
# Cooling between arms as every run (>= 10 min and cpu_max_c <= 36.0). Deletes nothing; an arm with an analysis file is
# skipped (resume).   nohup caffeinate -dimsu zsh results/nd/run_st2_sm8750.sh > results/nd/st2_sm8750.out 2>&1 < /dev/null &
set -u
cd "${0:A:h}/../.."
export ANDROID_SERIAL=1d9c8f40; COOL_C=36.0
OUT=results/nd/st2_sm8750; mkdir -p $OUT; LOG=$OUT/st2.log
PY=(env -u PYTHONPATH .venv/bin/python)
GREQ=reports/data/nd_stress_genie.json; IDS=reports/data/nd_stress_ids.json
MODEL=Llama-3.2-3B-Instruct-Q4_0-pure-embq8.gguf; GB=/data/local/tmp/genie_bundle
say() { echo "$(date '+%F %T') $*" | tee -a $LOG; }
temp() { "${PY[@]}" -m bench.board temp < /dev/null 2>/dev/null | .venv/bin/python -c 'import json,sys; print(json.load(sys.stdin).get("cpu_max_c"))'; }
cool() { local c; while true; do c=$(temp); [[ $c != None ]] && [ $(( $(date +%s) - $1 )) -ge 600 ] && awk "BEGIN{exit !($c <= $COOL_C)}" && break; sleep 30; done; say "cooled to $c C"; }

say "ST-2 G4 driver start (SM8750)"; GEN=(--serial $ANDROID_SERIAL --ld-path /data/local/tmp/qairt/lib/aarch64-android --adsp-path /data/local/tmp/qairt/lib/hexagon-v79/unsigned); G1400=reports/data/nd_stress_genie_1400.json
grep -q 'ST-2 note G4' reports/nd/m9_cause_prereg.md || { say "note G4 not in the pre-registration; stop"; exit 1; }
[ "$(shasum -a 256 $G1400 | cut -c1-16)" = 53128df5dbe61353 ] || { say "1,400 set differs; stop"; exit 1; }
while pgrep -f "run_m9_s95.sh|chain_s95.sh|run_st1g_sm8750.sh" > /dev/null; do sleep 60; done
[ "$(shasum -a 256 $GREQ | cut -c1-16)" = a8297448c8e91335 ] && [ "$(shasum -a 256 $IDS | cut -c1-16)" = a3fc2c5309dcc5a5 ] || { say "prompt files differ from the registered sha256; stop"; exit 1; }
[[ "$(adb get-state 2>/dev/null)" == device ]] || { say "board not connected; stop"; exit 1; }
soc=$(adb shell getprop ro.soc.model < /dev/null | tr -d '\r'); [[ $soc == SM8750* ]] || { say "board is $soc; stop"; exit 1; }
for pair in genie_config_nd_cap60_sm8750.json:c219bd22fa06f029 genie_config_nd_cap200_sm8750.json:319fca35cefd07c1 genie_config_nd_cap60_t8_sm8750.json:4eb5efa9b0687b2c; do
  f=${pair%%:*}; want=${pair##*:}
  got=$(adb shell sha256sum $GB/$f < /dev/null | cut -c1-16)
  [ "$got" = "$want" ] || { say "$f sha $got != $want; stop"; exit 1; }
done
while [[ -n "$(adb shell pidof llama-server genie-t2t-run < /dev/null 2>/dev/null | tr -d '\r')" ]]; do sleep 30; done

last=$(( $(date +%s) - 600 ))
for spec in "T genie_config_nd_cap60_t8_sm8750.json 25 -" "B genie_config_nd_cap60_sm8750.json 25 load" "L genie_config_nd_cap60_sm8750.json 75 -" "A2 genie_config_nd_cap200_sm8750.json 50 a1400"; do
  parts=(${=spec}); arm=$parts[1]; cfg=$parts[2]; reps=$parts[3]; extra=$parts[4]
  [ -s $OUT/$arm.analysis.json ] && { say "arm $arm: done before, skipped"; continue; }
  cool $last
  "${PY[@]}" -m bench.board temp > $OUT/$arm.before.json 2>&1
  lpid=""
  if [[ $extra == load ]]; then
    "${PY[@]}" -m bench.board start cpu $MODEL > $OUT/$arm.loadstart.txt 2>&1 < /dev/null || { say "arm $arm: CPU lane start failed; stop"; exit 1; }
    ok=0; for i in {1..150}; do curl -s -m 2 http://127.0.0.1:8081/health | grep -q ok && { ok=1; break; }; sleep 2; done
    [ $ok = 1 ] || { say "arm $arm: CPU lane not healthy; stop"; "${PY[@]}" -m bench.board stop > /dev/null; exit 1; }
    "${PY[@]}" -m bench.nd_stress run $IDS --url http://127.0.0.1:8081 --session ${arm}load --reps 50 --out $OUT/${arm}_load.jsonl --lane cpu --temp-every 1000000 > $OUT/${arm}_load.client.txt 2>&1 < /dev/null &
    lpid=$!
    sleep 20
  fi
  say "arm $arm start (Genie $cfg, reps $reps${lpid:+, CPU load pid $lpid}) cpu_max_c=$(temp)"
  req=$GREQ; [[ $extra == a1400 ]] && req=$G1400
  "${PY[@]}" -m bench.nd_genie run $req --session $arm --reps $reps --config $cfg ${GEN[@]} --out $OUT/$arm.jsonl > $OUT/$arm.client.txt 2>&1 < /dev/null; rc=$?
  if [[ -n $lpid ]]; then
    kill $lpid 2>/dev/null; sleep 2
    "${PY[@]}" -m bench.board stop > /dev/null 2>&1
    say "arm $arm: CPU load calls during the arm: $(wc -l < $OUT/${arm}_load.jsonl | tr -d ' ')"
  fi
  last=$(date +%s)
  "${PY[@]}" -m bench.board temp > $OUT/$arm.after.json 2>&1
  "${PY[@]}" -m bench.nd_stress analyse $OUT/$arm.jsonl > $OUT/$arm.analysis.json 2>&1
  say "arm $arm end rc=$rc: $(.venv/bin/python -c "import json; d=list(json.load(open('$OUT/$arm.analysis.json')).values())[0]; d.pop('varying_ids'); print(d)") cpu_max_c=$(temp)"
done
say "ST-2 G4 done (SM8750)"
