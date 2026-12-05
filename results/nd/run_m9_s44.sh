#!/bin/zsh
# Amendment M9-S44 (#29): -ub 4 as a fix: repeatability, time and fuel-gauge energy per answer, against the thread fix (T)
# and the 100 us wait (W), with the default (D). Palindromic D U4 T W W T U4 D. Method of run_energy2_sm8650.sh unchanged
# (2 warm-up calls apart, 30 s idle, 60 calls, 30 s idle, fuel-gauge logger through su 0, clock sync), plus server flags.
# Usage (from the nd-paper repo root, on the laptop the board is plugged into):
#   nohup caffeinate -dimsu zsh results/nd/run_m9_s44.sh sm8650 > results/nd/m9_s44_sm8650.out 2>&1 < /dev/null &
# Never deletes anything on the board.
set -u
cd "${0:A:h}/../.."
BOARD=${1:?usage: run_m9_s44.sh sm8650|sm8750}
case $BOARD in
  sm8650) export ANDROID_SERIAL=ab8f6592; COOL=35.1; TSAFE=1; DEF=4; WAIT_FOR="run_m9_s42.sh";;
  sm8750) export ANDROID_SERIAL=1d9c8f40; COOL=36.0; TSAFE=3; DEF=6; WAIT_FOR="run_m9_42.sh|run_m9_43.sh";;
  *) echo "unknown board $BOARD"; exit 1;;
esac
OUT=results/nd/m9_ub4fix_$BOARD; mkdir -p $OUT; LOG=$OUT/run.log; D=/data/local/tmp/llm/energy
WPKG=/data/local/tmp/llm/nd_m3/pin-swait
cp results/nd/energy_fuelgauge_sm8750/fg_log.sh $OUT/fg_log.sh
PY=(env -u PYTHONPATH .venv/bin/python)
MODEL=Llama-3.2-3B-Instruct-Q4_0-pure-embq8.gguf
DEADLINE=$(date -j -f '%Y-%m-%d %H:%M:%S' '2026-11-18 12:00:00' +%s)
say() { echo "$(date '+%F %T') $*" | tee -a $LOG; }
lt() { python3 -c 'import time; print(f"{time.time():.3f}")'; }
sync_clock() { local a b c; a=$(lt); b=$(adb shell cat /proc/uptime < /dev/null | tr -d '\r' | cut -d' ' -f1); c=$(lt); echo "$a,$b,$c"; }
cool() {
  while true; do
    c=$("${PY[@]}" -m bench.board temp 2>/dev/null | .venv/bin/python -c 'import json,sys; print(json.load(sys.stdin)["cpu_max_c"])')
    now=$(date +%s); echo "$(date '+%F %T') cool cpu_max_c=$c waited=$((now-$1))s" >> $LOG
    if [[ $c != None ]] && [ $((now-$1)) -ge 600 ] && awk "BEGIN{exit !($c <= $COOL)}"; then return; fi
    sleep 30
  done
}
say "M9-S44 driver start ($BOARD); waiting for: $WAIT_FOR"
grep -q '^## Amendment M9-S44' reports/nd/m9_cause_prereg.md || { say "M9-S44 not in the pre-registration; stop"; exit 1; }
while pgrep -f "$WAIT_FOR" > /dev/null; do sleep 60; done
[[ "$(adb get-state 2>/dev/null)" == device ]] || { say "$BOARD not connected; stop"; exit 1; }
soc=$(adb shell getprop ro.soc.model < /dev/null | tr -d '\r'); [[ $soc == ${(U)BOARD}* ]] || { say "board is $soc, not $BOARD; stop"; exit 1; }
while [[ -n "$(adb shell pidof llama-server < /dev/null 2>/dev/null | tr -d '\r')" ]]; do sleep 30; done
ver=$(adb shell "LD_LIBRARY_PATH=$WPKG/lib ADSP_LIBRARY_PATH=$WPKG/lib $WPKG/bin/llama-server --version 2>&1" < /dev/null | grep -o "commit [0-9a-f]*" | head -1)
[[ $ver == "commit f7a381369" ]] || { say "W package on the board is not f7a381369 ($ver); stop"; exit 1; }
adb shell mkdir -p $D < /dev/null; adb push $OUT/fg_log.sh $D/ < /dev/null | tail -1
[[ "$(adb shell sha256sum $D/fg_log.sh < /dev/null | cut -d' ' -f1)" == "$(shasum -a 256 $OUT/fg_log.sh | cut -d' ' -f1)" ]] || { say "logger push: sha256 mismatch; stop"; exit 1; }
[[ "$(adb shell su 0 id -u < /dev/null | tr -d '\r')" == 0 ]] || { say "su 0 not available; stop"; exit 1; }
typeset -A ENV=(D "" U4 "" T "GGML_HEXAGON_NHVX=$TSAFE" W "")
typeset -A ARGS=(D "" U4 "-ub 4" T "" W "")
typeset -A PKG=(D "" U4 "" T "" W "$WPKG")
typeset -A NT=(D $DEF U4 $DEF T $TSAFE W $DEF)
last=$(( $(date +%s) - 600 )); i=0
for k in D U4 T W W T U4 D; do
  i=$((i+1)); p=a; [ $i -gt 4 ] && p=b; arm=${k}_$p
  [ -s $OUT/$arm.json ] && { say "arm $arm done before, skipped"; continue; }
  [ $(date +%s) -ge $DEADLINE ] && { say "deadline reached: $arm not run"; break; }
  cool $last
  "${PY[@]}" -m bench.board temp > $OUT/$arm.before.json
  ND_LANE_ENV="${ENV[$k]}" ND_LANE_ARGS="${ARGS[$k]}" "${PY[@]}" -m bench.board start npu $MODEL ${PKG[$k]} > $OUT/$arm.start.txt 2>&1 || { say "start failed $arm"; exit 1; }
  "${PY[@]}" -m bench.board log npu > $OUT/$arm.lane.log 2>&1
  hw=$(grep -o "hwinfo: threads [0-9]*" $OUT/$arm.lane.log | head -1); ub=$(grep -o "n_ubatch *= *[0-9]*" $OUT/$arm.lane.log | head -1)
  [[ $hw == "hwinfo: threads ${NT[$k]}" ]] || { say "$arm: '$hw', expected ${NT[$k]} threads; stop"; "${PY[@]}" -m bench.board stop > /dev/null; exit 1; }
  if [[ $k == U4 ]]; then [[ "$(echo $ub | grep -oE '[0-9]+$')" == 4 ]] || { say "$arm: '$ub', expected n_ubatch = 4; stop"; "${PY[@]}" -m bench.board stop > /dev/null; exit 1; }; fi
  say "arm $arm: $hw; $ub; env '${ENV[$k]}' args '${ARGS[$k]}' pkg '${PKG[$k]:-pinned}': warm-up"
  "${PY[@]}" -m bench.nd_probs run reports/data/nd_m9_first3.json --url http://localhost:8080 --lane npu \
     --model $MODEL --build 99b95488c --session $arm-warm --reps 1 --out $OUT/$arm.warmup.jsonl > $OUT/$arm.warmup.txt 2>&1 < /dev/null
  s1=$(sync_clock)
  adb shell "su 0 sh -c 'nohup sh $D/fg_log.sh $D/s44_$arm.csv $D/s44_$arm.stop > /dev/null 2>&1 &'" < /dev/null
  sleep 1; i0=$(lt); sleep 30; c0=$(lt)
  say "arm $arm: calls"
  bld=99b95488c; [[ $k == W ]] && bld=f7a381369
  "${PY[@]}" -m bench.nd_probs run reports/data/nd_m9_first20.json --url http://localhost:8080 --lane npu \
     --model $MODEL --build $bld --session $arm --reps 3 --out $OUT/$arm.jsonl > $OUT/$arm.client.txt 2>&1 < /dev/null; rc=$?
  c1=$(lt); sleep 30; i1=$(lt)
  adb shell "su 0 sh -c 'touch $D/s44_$arm.stop'" < /dev/null; sleep 1
  s2=$(sync_clock)
  adb pull $D/s44_$arm.csv $OUT/$arm.csv < /dev/null | tail -1
  "${PY[@]}" -m bench.board temp > $OUT/$arm.after.json
  "${PY[@]}" -m bench.board stop > /dev/null; last=$(date +%s)
  print "{\"arm\":\"$arm\",\"lane\":\"npu\",\"env\":\"${ENV[$k]}\",\"args\":\"${ARGS[$k]}\",\"pkg\":\"${PKG[$k]:-pinned}\",\"client_rc\":$rc,\"idle0\":[$i0,$c0],\"calls\":[$c0,$c1],\"idle1\":[$c1,$i1],\"sync_start\":\"$s1\",\"sync_end\":\"$s2\"}" > $OUT/$arm.json
  s=$("${PY[@]}" -c "
import json,sys; sys.path.insert(0,'.')
from bench.nd_probs import analyse
from bench.nd_tune import record_hash
rows=[json.loads(l) for l in open('$OUT/$arm.jsonl')]
by={}
for r in rows[2:]:
    if r.get('tokens'): by.setdefault(r['id'],set()).add(record_hash(r['tokens']))
import statistics
print(list(analyse(rows[2:]).values())[0]['jitter']['share_bit_identical'], 'varying', sum(len(v)>1 for v in by.values()), 'failed', sum(r['status']!='ok' for r in rows), 'median_s', round(statistics.median(r.get('latency_ms',0) for r in rows)/1000,2))" 2>&1 | tail -1)
  say "arm $arm done rc=$rc rows=$(wc -l < $OUT/$arm.jsonl) samples=$(wc -l < $OUT/$arm.csv); share, varying, failed, median: $s"
done
"${PY[@]}" results/nd/energy_fuelgauge_sm8750/analysis.py $OUT --arms D_a,U4_a,T_a,W_a,W_b,T_b,U4_b,D_b \
  --pairs U4_a/T_a,U4_a/W_a,U4_a/D_a,T_a/D_a,W_a/D_a,U4_b/T_b,U4_b/W_b,U4_b/D_b,T_b/D_b,W_b/D_b > $OUT/result.json 2>&1
say "M9-S44 done ($BOARD)"
