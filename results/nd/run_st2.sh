#!/bin/zsh
# Amendment ST-2 (Genie under harsher stress), SM8650 only. Arms in order: A (cap200, 300), T (n-threads 8, 300),
# B (cap60 + a llama-server CPU lane loaded back to back, 300), L (cap60, 900 calls, no cooling inside the arm).
# Cooling between arms as every run (>= 10 min and cpu_max_c <= 35.1). Deletes nothing; an arm with an analysis file is
# skipped (resume).   nohup caffeinate -dimsu zsh results/nd/run_st2.sh > results/nd/st2_sm8650.out 2>&1 < /dev/null &
set -u
cd "${0:A:h}/../.."
export ANDROID_SERIAL=ab8f6592; COOL_C=35.1
OUT=results/nd/st2_sm8650; mkdir -p $OUT; LOG=$OUT/st2.log
PY=(env -u PYTHONPATH .venv/bin/python)
GREQ=reports/data/nd_stress_genie.json; IDS=reports/data/nd_stress_ids.json
MODEL=Llama-3.2-3B-Instruct-Q4_0-pure-embq8.gguf; GB=/data/local/tmp/genie_bundle
say() { echo "$(date '+%F %T') $*" | tee -a $LOG; }
temp() { "${PY[@]}" -m bench.board temp < /dev/null 2>/dev/null | .venv/bin/python -c 'import json,sys; print(json.load(sys.stdin).get("cpu_max_c"))'; }
cool() { local c; while true; do c=$(temp); [[ $c != None ]] && [ $(( $(date +%s) - $1 )) -ge 600 ] && awk "BEGIN{exit !($c <= $COOL_C)}" && break; sleep 30; done; say "cooled to $c C"; }

say "ST-2 driver start"
grep -q '^## Amendment ST-2' reports/nd/m9_cause_prereg.md || { say "ST-2 not in the pre-registration; stop"; exit 1; }
[ "$(shasum -a 256 $GREQ | cut -c1-16)" = a8297448c8e91335 ] && [ "$(shasum -a 256 $IDS | cut -c1-16)" = a3fc2c5309dcc5a5 ] || { say "prompt files differ from the registered sha256; stop"; exit 1; }
[[ "$(adb get-state 2>/dev/null)" == device ]] || { say "board not connected; stop"; exit 1; }
soc=$(adb shell getprop ro.soc.model < /dev/null | tr -d '\r'); [[ $soc == SM8650* ]] || { say "board is $soc; stop"; exit 1; }
for pair in genie_config_nd_cap60.json:351760d607dcc999 genie_config_nd_cap200.json:50db12eb5c0cf3f2 genie_config_nd_cap60_t8.json:46193b9dca952b6b; do
  f=${pair%%:*}; want=${pair##*:}
  got=$(adb shell sha256sum $GB/$f < /dev/null | cut -c1-16)
  [ "$got" = "$want" ] || { say "$f sha $got != $want; stop"; exit 1; }
done
while [[ -n "$(adb shell pidof llama-server genie-t2t-run < /dev/null 2>/dev/null | tr -d '\r')" ]]; do sleep 30; done

last=$(( $(date +%s) - 600 ))
for spec in "A genie_config_nd_cap200.json 25 -" "T genie_config_nd_cap60_t8.json 25 -" "B genie_config_nd_cap60.json 25 load" "L genie_config_nd_cap60.json 75 -"; do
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
  "${PY[@]}" -m bench.nd_genie run $GREQ --session $arm --reps $reps --config $cfg --out $OUT/$arm.jsonl > $OUT/$arm.client.txt 2>&1 < /dev/null; rc=$?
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
say "ST-2 done"
