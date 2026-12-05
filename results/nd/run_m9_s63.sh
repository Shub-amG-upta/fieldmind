#!/bin/zsh
# Amendment M9-S63 (#54): does the NPU's variation change the agent's diagnoses? 200 held-out boiler prompts x 3, arms
# D_a S_a S_b D_b (default vs safe thread count), pinned build. Pushes nothing, deletes nothing.
# SM8650: after M9-S58 (order note 17 Nov 18:20); SM8750: after G's drivers listed below.
#   nohup caffeinate -dimsu zsh results/nd/run_m9_s63.sh sm8650 > results/nd/m9_s63.out 2>&1 < /dev/null &
set -u
cd "${0:A:h}/../.."
CHIP=${1:-}
case $CHIP in
  sm8650) export ANDROID_SERIAL=ab8f6592 COOL_C=35.1; DEF=4; SAFE=1
          WAIT_FOR="run_m9_s4[4-9].sh|run_m9_s5[0-5].sh|run_m9_s57.sh|run_m9_s58.sh|run_m9_s61.sh|run_m9_s62.sh|run_probe_m9_s47.sh" ;;
  sm8750) export ANDROID_SERIAL=1d9c8f40 COOL_C=36.0; DEF=6; SAFE=3
          WAIT_FOR="run_m9_49.sh|run_m9_50.sh|run_m9_s59.sh|run_m9_51.sh|run_m9_s61.sh" ;;
  *) echo "usage: run_m9_s63.sh sm8650|sm8750"; exit 2 ;;
esac
export ALLOW_ERRORS=1
OUT=results/nd/m9_diag_$CHIP; mkdir -p $OUT; LOG=$OUT/m9.log
PY=(env -u PYTHONPATH .venv/bin/python)
REQ=reports/data/nd_diag_requests.json; MODEL=Llama-3.2-3B-Instruct-Q4_0-pure-embq8.gguf
DEADLINE=$(date -j -f '%Y-%m-%d %H:%M:%S' '2026-11-20 12:00:00' +%s)
say() { echo "$(date '+%F %T') $*" | tee -a $LOG; }
say "M9-S63 driver start ($CHIP); waiting for: $WAIT_FOR"
grep -q '^## Amendment M9-S63' reports/nd/m9_cause_prereg.md || { say "M9-S63 not in the pre-registration; stop"; exit 1; }
[ -s $REQ ] || { say "not run: $REQ missing"; exit 0; }
while pgrep -f "$WAIT_FOR" > /dev/null; do sleep 60; done
[[ "$(adb get-state 2>/dev/null)" == device ]] || { say "$CHIP not connected; stop"; exit 1; }
soc=$(adb shell getprop ro.soc.model < /dev/null | tr -d '\r'); [[ $soc == ${(U)CHIP}* ]] || { say "board is $soc; stop"; exit 1; }
while [[ -n "$(adb shell pidof llama-server llama-eval-callback test-backend-ops genie-t2t-run < /dev/null 2>/dev/null | tr -d '\r')" ]]; do sleep 30; done
last=$(( $(date +%s) - 600 ))
for spec in "D_a $DEF" "S_a $SAFE" "S_b $SAFE" "D_b $DEF"; do
  arm=${spec%% *}; nt=${spec#* }
  [ -s $OUT/$arm.jsonl ] && [ $(wc -l < $OUT/$arm.jsonl) -ge 600 ] && { say "arm $arm: done before, skipped"; continue; }
  [ $(date +%s) -ge $DEADLINE ] && { say "deadline reached: $arm not run"; break; }
  envs=""; [[ $nt == $DEF ]] || envs="GGML_HEXAGON_NHVX=$nt"
  print "probs $REQ $MODEL npu $arm $OUT/$arm.jsonl 99b95488c" > $OUT/$arm.jobs
  say "arm $arm threads $nt env '$envs'"
  ND_LANE_ENV="$envs" REPS=3 DEADLINE=$DEADLINE LAST_END=$last zsh bench/nd_queue.sh $OUT/$arm.jobs $LOG; rc=$?; last=$(date +%s)
  [ $rc -eq 0 ] || { say "arm $arm: queue rc=$rc; stop"; exit 1; }
  hw=$(grep -o "hwinfo: threads [0-9]*" $OUT/$arm.lane.log | head -1)
  [[ $hw == "hwinfo: threads $nt"* ]] || say "$arm: thread count not $nt ($hw): arm not valid"
  s=$("${PY[@]}" -m bench.nd_diag score $REQ $OUT/$arm.jsonl 2>&1 | .venv/bin/python -c 'import json,sys; a=list(json.load(sys.stdin)["arms"].values())[0]; print(" ".join(f"{k} {v}" for k,v in a.items()))')
  say "$arm done: $hw; $s"
done
"${PY[@]}" -m bench.nd_diag score $REQ $OUT/D_a.jsonl $OUT/S_a.jsonl $OUT/S_b.jsonl $OUT/D_b.jsonl --reading > $OUT/result.json 2>&1
say "M9-S63 done: $(.venv/bin/python -c "import json; print(json.load(open('$OUT/result.json'))['reading'])" 2>/dev/null)"
