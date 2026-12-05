#!/bin/zsh
# Amendments M9-S39 (SM8650) and M9-39 (SM8750), reports/nd/m9_cause_prereg.md: the tuner with --need 300.
# M9-35's driver (results/nd/run_m9_35.sh) with the need, the board's settings and the model order of the amendment.
# For Qwen3 1.7B Q4_0, then Llama 3.2 3B Q4_0: tune (300 identical calls to accept), validate at the chosen count
# (20 prompts x 25 = 500 calls), reference at the default (20 prompts x 5 = 100 calls). Cooling before each step.
# Never deletes anything. Run from the nd-paper repo root on the laptop the board is plugged into:
#   nohup caffeinate -dimsu zsh results/nd/run_tune300.sh sm8650 > results/nd/tune300_sm8650.out 2>&1 < /dev/null &
set -u
cd "${0:A:h}/../.."
BOARD=${1:?usage: run_tune300.sh sm8650|sm8750}
case $BOARD in
  sm8650) export ANDROID_SERIAL=ab8f6592; COOL=35.1; CANDS=4,3,2,1; AM=M9-S39; LAST_DAY='2026-11-17 12:00:00'
          WAIT_FOR="run_stage1_sm8650.sh|run_stage1b_sm8650.sh|run_length_sm8650.sh";;
  sm8750) export ANDROID_SERIAL=1d9c8f40; COOL=36.0; CANDS=6,5,4,3,2,1; AM=M9-39; LAST_DAY='2026-11-18 12:00:00'
          WAIT_FOR="run_m9_37.sh|run_chain_1115.sh";;
  *) echo "unknown board $BOARD"; exit 1;;
esac
export COOL_C=$COOL ALLOW_ERRORS=1
OUT=results/nd/tune300_$BOARD; mkdir -p $OUT; LOG=$OUT/run.log
PY=(env -u PYTHONPATH .venv/bin/python)
REQ=reports/data/nd_m9_first20.json
typeset -A MODEL=(llama Llama-3.2-3B-Instruct-Q4_0-pure-embq8.gguf qwen3 Qwen3-1.7B-Q4_0-pure-embq8.gguf)
DEADLINE=$(date -j -f '%Y-%m-%d %H:%M:%S' "$LAST_DAY" +%s)
say() { echo "$(date '+%F %T') $*" | tee -a $LOG; }
temp() { "${PY[@]}" -m bench.board temp < /dev/null 2>/dev/null | .venv/bin/python -c 'import json,sys; print(json.load(sys.stdin)["cpu_max_c"])'; }
cool() { local c; while true; do c=$(temp); now=$(date +%s); [[ -n $c && $c != None ]] && [ $((now-$1)) -ge 600 ] && awk "BEGIN{exit !($c <= $COOL)}" && break; sleep 30; done; say "cooled to $c C"; }
share() { "${PY[@]}" -c "
import json,sys; sys.path.insert(0,'.')
from bench.nd_probs import analyse
rows=[json.loads(l) for l in open('$1')]
a=list(analyse(rows[2:]).values())[0]; print(a['jitter']['share_bit_identical'], a['calls']-a['ok_with_tokens'])"; }
say "$AM driver start ($BOARD, candidates $CANDS, need 300)"
grep -q "^## Amendments M9-S39 and M9-39" reports/nd/m9_cause_prereg.md || { say "$AM not in the pre-registration; stop"; exit 1; }
[[ "$(adb get-state 2>/dev/null)" == device ]] || { say "$BOARD not connected; stop"; exit 1; }
soc=$(adb shell getprop ro.soc.model < /dev/null | tr -d '\r'); [[ $soc == ${(U)BOARD}* ]] || { say "board is $soc, not $BOARD; stop"; exit 1; }
while pgrep -f "$WAIT_FOR" > /dev/null; do sleep 60; done
while [[ -n "$(adb shell pidof llama-server < /dev/null 2>/dev/null | tr -d '\r')" ]]; do say "a llama-server is running; waiting"; sleep 60; done
last=$(( $(date +%s) - 600 ))
for m in qwen3 llama; do
  T=$OUT/tune_$m
  if [ ! -s $T/tune.json ]; then
    cool $last
    [ $(date +%s) -ge $DEADLINE ] && { say "deadline reached: $m not started"; break; }
    say "$m: tune start, temp $(temp)"
    "${PY[@]}" -m bench.nd_tune run --model ${MODEL[$m]} --requests $REQ --candidates $CANDS --need 300 --out $T < /dev/null > $T.out 2>&1
    rc=$?; "${PY[@]}" -m bench.board stop < /dev/null > /dev/null; last=$(date +%s)
    [ $rc -eq 0 ] || { say "$m: tuner rc=$rc; stop"; tail -5 $T.out | tee -a $LOG; exit 1; }
  fi
  n=$("${PY[@]}" -c "import json; print(json.load(open('$T/tune.json'))['chosen'])")
  w=$("${PY[@]}" -c "import json; print(json.load(open('$T/tune.json'))['wall_s'])")
  say "$m: chosen $n, tuning wall time ${w} s"
  [[ $n == None ]] && { say "$m: no count passed; validation not run"; continue; }
  print "probs $REQ ${MODEL[$m]} npu V_$m $OUT/V_$m.jsonl 99b95488c" > $OUT/V_$m.jobs
  ND_LANE_ENV="GGML_HEXAGON_NHVX=$n" REPS=25 DEADLINE=$DEADLINE LAST_END=$last zsh bench/nd_queue.sh $OUT/V_$m.jobs $LOG; last=$(date +%s)
  print "probs $REQ ${MODEL[$m]} npu R_$m $OUT/R_$m.jsonl 99b95488c" > $OUT/R_$m.jobs
  REPS=5 DEADLINE=$DEADLINE LAST_END=$last zsh bench/nd_queue.sh $OUT/R_$m.jobs $LOG; last=$(date +%s)
  hw=$(grep -o "hwinfo: threads [0-9]*, hvx [0-9]*" $OUT/V_$m.lane.log | head -1)
  [[ $hw == "hwinfo: threads $n, hvx $n" ]] || say "$m: WARNING validation lane log reads '$hw', not $n threads"
  say "$m: validation at $n ($hw): share and failed $(share $OUT/V_$m.jsonl); odd $("${PY[@]}" -m bench.nd_tune odd $OUT/V_$m.jsonl | cut -c1-200)"
  say "$m: reference: share and failed $(share $OUT/R_$m.jsonl)"
done
say "$AM done"
