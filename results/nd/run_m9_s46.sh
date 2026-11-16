#!/bin/zsh
# Amendment M9-S46 (#27): the model sweep. Six models built by bench/build_sweep_models.sh, each at the default thread
# count (D) and the tuner's safe count (T), 20 prompts x 5, on one board. One sweep model on the board at a time: push,
# sha256 check against the build's json, two arms, then delete only the model file this driver pushed.
#   nohup caffeinate -dimsu zsh results/nd/run_m9_s46.sh sm8650 > results/nd/m9_s46_sm8650.out 2>&1 < /dev/null &
set -u
cd "${0:A:h}/../.."
BOARD=${1:?usage: run_m9_s46.sh sm8650|sm8750}
case $BOARD in
  sm8650) export ANDROID_SERIAL=ab8f6592 COOL_C=35.1; TSAFE=1; DEF=4; WAIT_FOR="run_m9_s42.sh|run_m9_s44.sh|run_m9_s45.sh";;
  sm8750) export ANDROID_SERIAL=1d9c8f40 COOL_C=36.0; TSAFE=3; DEF=6; WAIT_FOR="run_m9_42.sh|run_m9_43.sh|run_m9_s44.sh|run_m9_s45.sh";;
  *) echo "unknown board $BOARD"; exit 1;;
esac
export ALLOW_ERRORS=1
OUT=results/nd/m9_modelsweep_$BOARD; mkdir -p $OUT; LOG=$OUT/m9.log
MJ=results/nd/m9_sweep_models; GG=${BUILD:-$HOME/fieldmind-build}/gguf; BD=/data/local/tmp/llm
REQ=reports/data/nd_m9_first20.json
PY=(env -u PYTHONPATH .venv/bin/python)
NAMES=(Qwen3-0.6B Llama-3.2-1B-Instruct Qwen2.5-1.5B-Instruct SmolLM2-1.7B-Instruct gemma-2-2b-it Qwen2.5-3B-Instruct)
DEADLINE=$(date -j -f '%Y-%m-%d %H:%M:%S' '2026-11-19 12:00:00' +%s)
say() { echo "$(date '+%F %T') $*" | tee -a $LOG; }
jget() { "${PY[@]}" -c "import json; print(json.load(open('$1'))['$2'])"; }
say "M9-S46 driver start ($BOARD); waiting for: $WAIT_FOR"
grep -q '^## Amendment M9-S46' reports/nd/m9_cause_prereg.md || { say "M9-S46 not in the pre-registration; stop"; exit 1; }
while pgrep -f "$WAIT_FOR" > /dev/null; do sleep 60; done
[[ "$(adb get-state 2>/dev/null)" == device ]] || { say "$BOARD not connected; stop"; exit 1; }
soc=$(adb shell getprop ro.soc.model < /dev/null | tr -d '\r'); [[ $soc == ${(U)BOARD}* ]] || { say "board is $soc, not $BOARD; stop"; exit 1; }
while [[ -n "$(adb shell pidof llama-server < /dev/null 2>/dev/null | tr -d '\r')" ]]; do sleep 30; done
last=$(( $(date +%s) - 600 )); i=0
for name in $NAMES; do
  i=$((i+1))
  [ $(date +%s) -ge $DEADLINE ] && { say "deadline reached: $name not run"; break; }
  [ -s $MJ/$name.json ] || { say "$name: no build record ($MJ/$name.json); not run"; continue; }
  file=$(jget $MJ/$name.json file); want=$(jget $MJ/$name.json sha256); bytes=$(jget $MJ/$name.json bytes)
  [[ "$(shasum -a 256 $GG/$file | cut -d' ' -f1)" == $want ]] || { say "$name: laptop file sha256 differs from the build record; stop"; exit 1; }
  if [ -s $OUT/T_$name.analysis.json ] && [ -s $OUT/D_$name.analysis.json ]; then say "$name: done before, skipped"; continue; fi
  free=$(adb shell df -k $BD < /dev/null | tail -1 | awk '{print int($4/1024)}'); needm=$(( bytes / 1048576 + 300 ))
  [ "$free" -ge $needm ] || { say "$name: board free ${free} MB < ${needm} MB needed; stop (free space first, rule 5)"; exit 1; }
  adb push $GG/$file $BD/ < /dev/null | tail -1 >> $LOG
  [[ "$(adb shell sha256sum $BD/$file < /dev/null | cut -d' ' -f1)" == $want ]] || { say "$name: board sha256 mismatch; stop"; exit 1; }
  say "$name: pushed $file ($bytes B), sha256 equal; board free before push ${free} MB"
  arms=(D T); (( i % 2 == 0 )) && arms=(T D)
  for a in $arms; do
    s=${a}_$name
    [ -s $OUT/$s.analysis.json ] && { say "arm $s: done before, skipped"; continue; }
    envs=""; nt=$DEF; [[ $a == T ]] && { envs="GGML_HEXAGON_NHVX=$TSAFE"; nt=$TSAFE; }
    print "probs $REQ $file npu $s $OUT/$s.jsonl 99b95488c" > $OUT/$s.jobs
    ND_LANE_ENV="$envs" REPS=5 DEADLINE=$DEADLINE LAST_END=$last zsh bench/nd_queue.sh $OUT/$s.jobs $LOG; rc=$?; last=$(date +%s)
    hw=$(grep -o "hwinfo: threads [0-9]*" $OUT/$s.lane.log | head -1); off=$(grep -o 'offloaded [0-9]*/[0-9]* layers' $OUT/$s.lane.log | head -1)
    [[ $hw == "hwinfo: threads $nt" ]] || say "arm $s: WARNING lane log '$hw', expected $nt threads"
    [ $rc -eq 0 ] || say "arm $s: queue rc=$rc (failed calls recorded)"
    "${PY[@]}" -m bench.nd_probs analyse $OUT/$s.jsonl > $OUT/$s.analysis.json 2>&1
    r=$("${PY[@]}" -c "
import json,sys,statistics; sys.path.insert(0,'.')
from bench.nd_probs import analyse
from bench.nd_tune import record_hash
rows=[json.loads(l) for l in open('$OUT/$s.jsonl')]
by={}
for x in rows[2:]:
    if x.get('tokens'): by.setdefault(x['id'],set()).add(record_hash(x['tokens']))
v=sum(len(t)>1 for t in by.values())
cls='repeatable' if v<=1 else 'not repeatable' if v>=10 else 'partial'
print(list(analyse(rows[2:]).values())[0]['jitter']['share_bit_identical'], 'varying', v, cls, 'failed', sum(x['status']!='ok' for x in rows), 'median_s', round(statistics.median(x.get('latency_ms',0) for x in rows)/1000,2))" 2>&1 | tail -1)
    say "arm $s done: $hw; $off; share, varying, class, failed, median: $r"
  done
  adb shell rm $BD/$file < /dev/null; say "$name: deleted $BD/$file (pushed by this driver)"
done
say "M9-S46 done ($BOARD)"
