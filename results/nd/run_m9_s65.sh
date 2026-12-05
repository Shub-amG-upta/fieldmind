#!/bin/zsh
# Amendment M9-S65 (#62): MMLU, 300 questions (letter answers, one-letter grammar), default vs the safe HVX thread count,
# sessions D_s1 T_s1 T_s2 D_s2, 300 questions x 3 per session, bench.nd_repeat, pinned build. One board per call:
#   nohup caffeinate -dimsu zsh results/nd/run_m9_s65.sh sm8650|sm8750 > results/nd/m9_s65_<chip>.out 2>&1 < /dev/null &
# Waits by exact driver names. Pushes nothing, deletes nothing.
set -u
cd "${0:A:h}/../.."
CHIP=${1:?usage: run_m9_s65.sh sm8650|sm8750}
case $CHIP in
  sm8650) export ANDROID_SERIAL=ab8f6592 COOL_C=35.1; SAFE=1
          WAIT_FOR="run_probe_m9_s47.sh|run_m9_s61.sh|run_m9_s58.sh|run_m9_s63.sh|run_m9_s64.sh|run_m9_s69.sh" ;;
  sm8750) export ANDROID_SERIAL=1d9c8f40 COOL_C=36.0; SAFE=3
          WAIT_FOR="run_m9_s61.sh|run_m9_s63.sh|run_m9_s64.sh|run_m9_s69.sh" ;;
  *) echo "usage: run_m9_s65.sh sm8650|sm8750"; exit 2 ;;
esac
export ALLOW_ERRORS=1
OUT=results/nd/m9_mmlu_$CHIP; mkdir -p $OUT; LOG=$OUT/m9.log
REQ=reports/data/nd_mmlu300_requests.json; REQ_SHA=ffddacad38feddfe40b0d0f139881eec2425103ca22bf6145e70aa4dc245243d
MODEL=Llama-3.2-3B-Instruct-Q4_0-pure-embq8.gguf; PY=(env -u PYTHONPATH .venv/bin/python)
DEADLINE=$(date -j -f '%Y-%m-%d %H:%M:%S' '2026-11-20 12:00:00' +%s)
say() { echo "$(date '+%F %T') $*" | tee -a $LOG; }
say "M9-S65 driver start ($CHIP); waiting for: $WAIT_FOR"
grep -q '^## Amendment M9-S65' reports/nd/m9_cause_prereg.md || { say "M9-S65 not in the pre-registration; stop"; exit 1; }
[[ $(shasum -a 256 $REQ | cut -d' ' -f1) == $REQ_SHA ]] || { say "request file sha256 differs; stop"; exit 1; }
while pgrep -f "$WAIT_FOR" > /dev/null; do sleep 60; done
[[ "$(adb get-state 2>/dev/null)" == device ]] || { say "$CHIP not connected; stop"; exit 1; }
soc=$(adb shell getprop ro.soc.model < /dev/null | tr -d '\r'); [[ $soc == ${(U)CHIP}* ]] || { say "board is $soc; stop"; exit 1; }
while [[ -n "$(adb shell pidof llama-server test-backend-ops genie-t2t-run < /dev/null 2>/dev/null | tr -d '\r')" ]]; do sleep 60; done
last=$(( $(date +%s) - 600 ))
for spec in "D_s1 -" "T_s1 $SAFE" "T_s2 $SAFE" "D_s2 -"; do
  sess=${spec%% *}; nt=${spec#* }
  [ -s $OUT/$sess.jsonl ] && [ $(wc -l < $OUT/$sess.jsonl) -ge 900 ] && { say "$sess done before, skipped"; continue; }
  [ $(date +%s) -ge $DEADLINE ] && { say "deadline reached: $sess not run"; break; }
  envs=""; [[ $nt == - ]] || envs="GGML_HEXAGON_NHVX=$nt"
  print "repeat $REQ $MODEL npu $sess $OUT/$sess.jsonl 99b95488c" > $OUT/$sess.jobs
  say "session $sess env '$envs'"
  ND_LANE_ENV="$envs" REPS=3 DEADLINE=$DEADLINE LAST_END=$last zsh bench/nd_queue.sh $OUT/$sess.jobs $LOG; rc=$?; last=$(date +%s)
  [ $rc -eq 0 ] || { say "session $sess: queue rc=$rc; stop"; exit 1; }
  hw=$(grep -o "hwinfo: threads [0-9]*, hvx [0-9]*" $OUT/$sess.lane.log | head -1)
  s=$("${PY[@]}" -m bench.nd_mmlu score $OUT/$sess.jsonl --default $sess --safe $sess | .venv/bin/python -c "import json,sys; d=json.load(sys.stdin)['sessions']; v=list(d.values())[0]; print('differing questions', v['questions_with_differing_answers'], 'accuracy', v['accuracy_per_pass'], 'failed', v['calls_failed'], 'non-letter', v['non_letter_replies'])")
  say "$sess done: $hw; $s"
done
"${PY[@]}" -m bench.nd_mmlu score $OUT/D_s1.jsonl $OUT/T_s1.jsonl $OUT/T_s2.jsonl $OUT/D_s2.jsonl > $OUT/score.json 2>&1
say "M9-S65 done ($CHIP): $(.venv/bin/python -c 'import json; print(json.load(open("'$OUT'/score.json"))["reading"])' 2>/dev/null)"
