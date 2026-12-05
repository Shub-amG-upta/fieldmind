#!/bin/zsh
# Amendment M9-S212 (G, SM8750; Shubham TASKS 2026-11-30 20:45; Gagan "run geniex asked by shubham"): GenieX 0.12.0 (QAIRT 2.51) with the
# 1B bundle. PN = M9-G1b's plan on GenieX; BN = M9-S121 arm B (hot, back to back, 300) on GenieX; PO = M9-G1b on the old Genie (QAIRT 2.45)
# as same-day control. Cool start >= 10 min and <= 42.0 C before each arm. 105 C stop. Resumable; deletes and pushes no package file.
#   nohup caffeinate -dimsu zsh results/nd/run_m9_s212.sh > results/nd/m9_s212.out 2>&1 < /dev/null &
set -u
cd "${0:A:h}/../.."
export ANDROID_SERIAL=1d9c8f40; COOL_C=42.0; HOLD_C=80; STOP_C=105.0
OUT=results/nd/m9_s212_sm8750; mkdir -p $OUT; LOG=$OUT/run.log
PY=(env -u PYTHONPATH .venv/bin/python); ALOG=${TMPDIR%/}/adb.501.log
GB=/data/local/tmp/genie_bundle; CFG=genie_config_nd_cap200_sm8750.json; G1400=reports/data/nd_stress_genie_1400.json; GX=/data/local/tmp/llm/nd_geniex
MAN=$HOME/nd-geniex/v0.12.0/MANIFEST.sha256
say() { echo "$(date '+%F %T') $*" | tee -a $LOG; }
temp() { "${PY[@]}" -m bench.board temp < /dev/null 2>/dev/null | .venv/bin/python -c 'import json,sys; print(json.load(sys.stdin).get("cpu_max_c"))'; }
cool() { local c; while true; do c=$(temp); [[ $c != None ]] && [ $(( $(date +%s) - $1 )) -ge 600 ] && awk "BEGIN{exit !($c <= $COOL_C)}" && break; sleep 30; done; say "cooled to $c C"; }
busy() { [[ -n "$(adb shell pidof llama-server genie-t2t-run geniex-bench bev-decide app_process < /dev/null 2>/dev/null | tr -d '\r')" ]]; }
bsha() { adb shell sha256sum $1 < /dev/null 2>/dev/null | cut -c1-16; }
templog() { local c; while true; do c=$(temp); echo "$(date '+%F %T') $c" >> $OUT/$1.temps.txt
  if [[ $c != None ]] && awk "BEGIN{exit !($c >= $STOP_C)}"; then say "STOP: cpu_max_c $c >= $STOP_C C in $1"; touch $OUT/$1.HOT; pkill -f "m9_s212_sm8750/$1.jsonl"; fi; sleep 15; done; }
say "M9-S212 driver start"
grep -q '^## Amendment M9-S212 ' reports/nd/m9_cause_prereg.md || { say "M9-S212 not in the pre-registration; stop"; exit 1; }
[ "$(shasum -a 256 $G1400 | cut -c1-16)" = 53128df5dbe61353 ] || { say "1,400 set differs; stop"; exit 1; }
[ "$(shasum -a 256 $MAN | cut -c1-16)" = 9689798ae4eb648d ] || { say "GenieX manifest differs; stop"; exit 1; }
[[ "$(adb get-state 2>/dev/null)" == device ]] || { say "board not connected; stop"; exit 1; }
soc=$(adb shell getprop ro.soc.model < /dev/null | tr -d '\r'); [[ $soc == SM8750* ]] || { say "board is $soc; stop"; exit 1; }
adb shell "cd $GX/pkg && find . -type f | sort | xargs sha256sum" < /dev/null | tr -d '\r' | diff -q - $MAN > /dev/null || { say "GenieX package on the board differs from the manifest; stop"; exit 1; }
for p in $GB/$CFG:319fca35cefd07c1 $GB/genie-t2t-run:5e57676cdc1ad302 /data/local/tmp/qairt/lib/aarch64-android/libGenie.so:e9a7608c323ae629 \
  $GX/bundle/genie_config.json:f855682f247892ee $GX/bundle/tokenizer_config.json:f19c8015625be236 $GX/bundle/tokenizer.json:6b9e4e7fb171f92f \
  $GX/bundle/metadata.json:6eb561c45a118e47 $GX/bundle/htp_backend_ext_config.json:09d3b915c784116f; do
  [ "$(bsha ${p%%:*})" = "${p##*:}" ] || { say "${p%%:*} sha256 differs; stop"; exit 1; }
done
for pair in 1:30af6945552a8121 2:9d81ad6765643e58 3:04c4e755c08e3c26; do n=${pair%%:*}
  for d in $GB $GX/bundle; do [ "$(bsha $d/llama_v3_2_1b_instruct_w4a16_DEFAULT_W4A16_part_${n}_of_3.bin)" = "${pair##*:}" ] || { say "context binary $n under $d differs; stop"; exit 1; }; done
done
say "board files equal the registered sha256s"
last=$(( $(date +%s) - 600 ))
for arm in PN BN PO; do
  [ -e $OUT/$arm.done ] && { say "arm $arm: done before, skipped"; continue; }
  [ -e $OUT/$arm.HOT ] && { say "arm $arm: stopped hot before, not rerun"; continue; }
  cool $last; while busy; do say "a model process is running; waiting"; sleep 60; done
  "${PY[@]}" -m bench.board temp > $OUT/$arm.before.json 2>&1
  n0=$(grep -c '1d9c8f40: connection terminated' $ALOG); say "arm $arm start cpu_max_c=$(temp)"; t0=$(date +%s)
  templog $arm & tl=$!
  case $arm in
    PN) "${PY[@]}" -m bench.nd_geniex pairs $G1400 --hold-c $HOLD_C --out $OUT/PN.jsonl > $OUT/PN.client.txt 2>&1 < /dev/null; rc=$?;;
    BN) "${PY[@]}" -m bench.nd_geniex hot $G1400 --session BN --reps 50 --out $OUT/BN.jsonl > $OUT/BN.client.txt 2>&1 < /dev/null; rc=$?;;
    PO) "${PY[@]}" -m bench.nd_genie_pair run $G1400 --serial $ANDROID_SERIAL --ld-path /data/local/tmp/qairt/lib/aarch64-android --adsp-path /data/local/tmp/qairt/lib/hexagon-v79/unsigned --config $CFG --hold-c $HOLD_C --out $OUT/PO.jsonl > $OUT/PO.client.txt 2>&1 < /dev/null; rc=$?;;
  esac
  kill $tl 2>/dev/null; wait $tl 2>/dev/null; last=$(date +%s)
  "${PY[@]}" -m bench.board temp > $OUT/$arm.after.json 2>&1
  say "arm $arm end rc=$rc after $(( (last - t0) / 60 )) min: rows $(wc -l < $OUT/$arm.jsonl 2>/dev/null | tr -d ' '), adb terminations $(( $(grep -c '1d9c8f40: connection terminated' $ALOG) - n0 ))"
  [ $rc -eq 0 ] || { [ -e $OUT/$arm.HOT ] && continue; say "arm $arm: client failed; stop: $(tail -1 $OUT/$arm.client.txt)"; exit 1; }
  touch $OUT/$arm.done
done
for a in PN PO; do "${PY[@]}" -m bench.nd_g1b read $OUT/$a.jsonl > $OUT/$a.reading.json 2>&1; done
"${PY[@]}" -m bench.nd_stress analyse $OUT/BN.jsonl > $OUT/BN.analysis.json 2>&1
say "M9-S212 done: PN $(tr -d '\n' < $OUT/PN.reading.json) | BN $(tr -d '\n' < $OUT/BN.analysis.json | cut -c1-500) | PO $(tr -d '\n' < $OUT/PO.reading.json)"
