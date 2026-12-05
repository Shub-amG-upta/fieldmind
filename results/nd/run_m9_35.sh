#!/bin/zsh
# Amendment M9-35: the tuner (bench/nd_tune.py) on the SM8750. For Llama 3.2 3B Q4_0, then Qwen3 1.7B Q4_0:
# tune (candidates 6..1, 100 identical calls to accept), validate at the chosen count (20 prompts x 25 = 500 calls),
# reference at the default (20 prompts x 5 = 100 calls). Cooling before each step. Never deletes anything.
set -u
cd "${0:A:h}/../.."
export ANDROID_SERIAL=1d9c8f40 COOL_C=36.0 ALLOW_ERRORS=1
OUT=results/nd/m9_tuner_sm8750; mkdir -p $OUT; LOG=$OUT/m9.log
PY=(env -u PYTHONPATH .venv/bin/python)
REQ=reports/data/nd_m9_first20.json
typeset -A MODEL=(llama Llama-3.2-3B-Instruct-Q4_0-pure-embq8.gguf qwen3 Qwen3-1.7B-Q4_0-pure-embq8.gguf)
DEADLINE=$(date -j -f '%Y-%m-%d %H:%M:%S' '2026-11-16 10:00:00' +%s)
say() { echo "$(date '+%F %T') $*" | tee -a $LOG; }
temp() { "${PY[@]}" -m bench.board temp < /dev/null 2>/dev/null | .venv/bin/python -c 'import json,sys; print(json.load(sys.stdin)["cpu_max_c"])'; }
cool() { local c; while true; do c=$(temp); now=$(date +%s); [[ -n $c && $c != None ]] && [ $((now-$1)) -ge 600 ] && awk "BEGIN{exit !($c <= 36.0)}" && break; sleep 30; done; say "cooled to $c C"; }
share() { "${PY[@]}" -c "
import json,sys; sys.path.insert(0,'.')
from bench.nd_probs import analyse
rows=[json.loads(l) for l in open('$1')]
a=list(analyse(rows[2:]).values())[0]; print(a['jitter']['share_bit_identical'], a['calls']-a['ok_with_tokens'])"; }
say "M9-35 driver start"
grep -q '^### M9-35' reports/nd/m9_cause_prereg.md || { say "M9-35 not in the pre-registration; stop"; exit 1; }
[[ "$(adb get-state 2>/dev/null)" == device ]] || { say "SM8750 not connected; stop"; exit 1; }
while [[ -n "$(adb shell pidof llama-server < /dev/null 2>/dev/null | tr -d '\r')" ]]; do sleep 30; done
last=$(( $(date +%s) - 600 ))
for m in llama qwen3; do
  [ $(date +%s) -ge $DEADLINE ] && { say "deadline reached: $m not started"; break; }
  T=$OUT/tune_$m
  if [ ! -s $T/tune.json ]; then
    cool $last; say "$m: tune start, temp $(temp)"
    "${PY[@]}" -m bench.nd_tune run --model ${MODEL[$m]} --requests $REQ --candidates 6,5,4,3,2,1 --out $T < /dev/null > $T.out 2>&1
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
  say "$m: validation at $n ($hw): share and failed $(share $OUT/V_$m.jsonl); reference: $(share $OUT/R_$m.jsonl)"
done
say "M9-35 done"
