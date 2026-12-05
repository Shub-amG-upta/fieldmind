#!/bin/zsh
# Amendment M9-S118 (reports/nd/m9_cause_prereg.md): llama.cpp's Hexagon NPU lane, Gemma 3 1B, on M9-S117's exact prompts,
# answer lengths and tier order, so every M9-S117 (LiteRT) tier has a matched llama.cpp tier on the same chip.
#   LITE       nd_litert_gsm20.json,  60-token answers, 300 calls (x15), cool start
#   MEDIUM     nd_s117_medium.json,  150-token answers, 600 calls (x30), cool start
#   VERY_HARD  nd_s117_hard.json,    300-token answers, 600 calls (x30), straight after MEDIUM with no cooling (hot);
#              ONE process (the lane serves one call at a time); watchdog stops the lane at cpu_max_c >= 95 C
# A new server (default thread count, checked in its log, every layer on HTP0) per tier; note 1: a hung lane is restarted (<= 2 per tier). Raw text to /completion, greedy,
# cache_prompt false (bench.nd_s118). Run from a FULL nd-paper checkout. Deletes nothing except its own tier rows on a rerun.
#   SM8650: nohup caffeinate -dimsu zsh results/nd/run_m9_s118.sh sm8650 > results/nd/m9_s118_sm8650.out 2>&1 < /dev/null &
#   SM8750: ANDROID_SERIAL=<serial> WAIT_FOR="<your drivers>" nohup caffeinate -dimsu zsh results/nd/run_m9_s118.sh sm8750 \
#             > results/nd/m9_s118_sm8750.out 2>&1 < /dev/null &
set -u
WD_C=${WATCHDOG_C:-95.0}   # VERY_HARD watchdog, cpu_max_c; 95.0 as registered; SM8750: 105.0 (M9-S117 note 1)
cd "${0:A:h}/../.."
CHIP=${1:-sm8650}
case $CHIP in
  sm8650) export ANDROID_SERIAL=${ANDROID_SERIAL:-ab8f6592}; SOC=SM8650; THR=4; COOL_C=35.1; WAIT_FOR=${WAIT_FOR:-"run_m9_s117.sh"};;
  sm8750) [[ -n ${ANDROID_SERIAL:-} ]] || { echo "set ANDROID_SERIAL to the SM8750's serial"; exit 1; }
          SOC=SM8750; THR=6; COOL_C=36.0; WAIT_FOR=${WAIT_FOR:-"run_m9_s117.sh"};;
  *) echo "chip must be sm8650 or sm8750"; exit 1;;
esac
OUT=results/nd/m9_s118_$CHIP; mkdir -p $OUT; LOG=$OUT/run.log
PY=(env -u PYTHONPATH .venv/bin/python); MODEL=gemma-3-1b-it-qat-Q4_0-pure-embq8.gguf; URL=http://127.0.0.1:8080
say() { echo "$(date '+%F %T') $*" | tee -a $LOG; }
temp() { "${PY[@]}" -m bench.board temp < /dev/null 2>/dev/null | .venv/bin/python -c 'import json,sys; print(json.load(sys.stdin).get("cpu_max_c"))'; }
cool() { local c; while true; do c=$(temp); [[ $c != None ]] && [ $(( $(date +%s) - $1 )) -ge 600 ] && awk "BEGIN{exit !($c <= $COOL_C)}" && break; sleep 30; done; say "cooled to $c C"; }
templog() {   # every 30 s: laptop time + cpu_max_c; the watchdog stops the lane at >= 95 C (VERY_HARD only)
  while true; do c=$(temp); echo "$(date '+%F %T') $c" >> $OUT/$1.temps.txt
    if [[ $2 == watch && $c != None ]] && awk "BEGIN{exit !($c >= $WD_C)}"; then say "WATCHDOG: cpu_max_c $c >= $WD_C C, stopping the lane"; touch $OUT/$1.watchdog; "${PY[@]}" -m bench.board stop < /dev/null > /dev/null 2>&1; fi
    sleep 30; done; }
start_lane() {   # $1 = tag; new server, default threads; checks thread count and full offload in the lane log
  "${PY[@]}" -m bench.board start npu $MODEL < /dev/null > $OUT/$1.start.txt 2>&1 || { say "$1: start failed; stop"; exit 1; }
  local ok=0; for i in {1..150}; do curl -s -m 2 $URL/health | grep -q ok && { ok=1; break; }; sleep 2; done
  [ $ok = 1 ] || { say "$1: lane not healthy; stop"; exit 1; }
  "${PY[@]}" -m bench.board log npu < /dev/null > $OUT/$1.lane.log 2>&1
  local hw=$(grep -o "hwinfo: threads [0-9]*" $OUT/$1.lane.log | head -1) off=$(grep -o 'offloaded [0-9]*/[0-9]* layers' $OUT/$1.lane.log | head -1)
  local a=${${off#offloaded }%%/*} b=${${off#*/}%% *}
  say "$1 lane: $hw; $off"
  [[ $hw == "hwinfo: threads $THR" && -n $a && $a == $b ]] || { say "$1: not the default $THR threads with every layer on HTP0; stop"; "${PY[@]}" -m bench.board stop < /dev/null > /dev/null; exit 1; }; }
say "M9-S118 driver start ($CHIP, $SOC); watchdog $WD_C C; waiting for: $WAIT_FOR"
grep -q '^## Amendment M9-S118' reports/nd/m9_cause_prereg.md || { say "M9-S118 not in the pre-registration; stop"; exit 1; }
[[ $WD_C == 95.0 ]] || grep -q "^\*\*M9-S117 note 1" reports/nd/m9_cause_prereg.md || { say "watchdog $WD_C C needs M9-S117 note 1; stop"; exit 1; }
typeset -A PSHA; PSHA=(reports/data/nd_litert_gsm20.json 12144d6b554a715308e392c2496eb85ea778b9a66ce17eec67f6dcbe37863f8d
  reports/data/nd_s117_medium.json 38e3bd691d1d4bf206797e8c0e39d323277233196125360c8d487d967fd19815
  reports/data/nd_s117_hard.json a543fed8a0476587828312ece272db4caf519a3ca80fa1188680129dd3ee4c8c)
for f in ${(k)PSHA}; do [[ $(shasum -a 256 $f | cut -c1-64) == $PSHA[$f] ]] || { say "$f differs from the registered one; stop"; exit 1; }; done
while pgrep -f "$WAIT_FOR" > /dev/null; do sleep 60; done
[[ "$(adb get-state 2>/dev/null)" == device ]] || { say "board not connected; stop"; exit 1; }
soc=$(adb shell getprop ro.soc.model < /dev/null | tr -d '\r'); [[ $soc == $SOC* ]] || { say "board is $soc, not $SOC; stop"; exit 1; }
while [[ -n "$(adb shell pidof llama-server llama-perplexity genie-t2t-run app_process < /dev/null 2>/dev/null | tr -d '\r')" ]]; do say "a model process is running; waiting"; sleep 60; done
# smoke (not counted): the longest VERY_HARD prompt with a 300-token answer, on the NPU lane
last=$(( $(date +%s) - 600 ))
if [ ! -s $OUT/smoke.jsonl ] || ! grep -q '"status": "ok"' $OUT/smoke.jsonl; then
  start_lane smoke
  .venv/bin/python -c "import json,sys; d=json.load(open(sys.argv[1])); r=max(d['requests'], key=lambda q: len(q['prompt'])); json.dump({'requests':[r]}, open(sys.argv[2],'w'))" reports/data/nd_s117_hard.json $OUT/smoke_req.json
  rm -f $OUT/smoke.jsonl; "${PY[@]}" -m bench.nd_s118 run $OUT/smoke_req.json --url $URL --session smoke --reps 1 --n-predict 300 --out $OUT/smoke.jsonl --no-temps < /dev/null >> $LOG 2>&1
  "${PY[@]}" -m bench.board stop < /dev/null > /dev/null; last=$(date +%s)
  grep -q '"status": "ok"' $OUT/smoke.jsonl || { say "smoke (longest prompt, 300 tokens) failed: stop before any counted call"; exit 1; }
fi
say "smoke ok: $(.venv/bin/python -c 'import json,sys; r=json.loads(open(sys.argv[1]).readline()); print("prefill", r["prefill"], "decode", r["decode"], "latency_ms", r["latency_ms"])' $OUT/smoke.jsonl)"
for spec in "LITE nd_litert_gsm20.json 60 15 cool" "MEDIUM nd_s117_medium.json 150 30 cool" "VERY_HARD nd_s117_hard.json 300 30 hot"; do
  read -r T REQ NP REPS MODE <<< "$spec"
  [ -s $OUT/$T.done ] && { say "$T done before, skipped"; continue; }
  [[ $MODE == cool ]] && cool $last
  start_lane $T
  "${PY[@]}" -m bench.board temp > $OUT/$T.before.json 2>/dev/null
  say "$T start (llama.cpp NPU, $NP-token answers, $MODE, $REPS reps) cpu_max_c=$(temp)"
  templog $T $([[ $T == VERY_HARD ]] && echo watch || echo log) & tl=$!
  rm -f $OUT/${T}_1.jsonl $OUT/$T.watchdog
  done_n=0; restarts=0   # M9-S118 note 1: 3 failed calls in a row = a hung lane -> restart it, resume at the next planned call (<= 2 restarts)
  while true; do
    "${PY[@]}" -m bench.nd_s118 run reports/data/$REQ --url $URL --session ${CHIP}_$T --reps $REPS --n-predict $NP --out $OUT/${T}_1.jsonl \
      --skip $done_n --stop-after-fails 3 < /dev/null >> $LOG 2>&1; rc=$?
    [ $rc -eq 3 ] || break
    [ -e $OUT/$T.watchdog ] && { say "$T: calls failing after the watchdog stop; no restart"; break; }
    done_n=$(wc -l < $OUT/${T}_1.jsonl | tr -d ' '); restarts=$((restarts + 1))
    say "$T: lane hung (3 failed calls in a row) after $done_n planned calls; cpu_max_c=$(temp); restart $restarts"
    "${PY[@]}" -m bench.board log npu < /dev/null > $OUT/${T}.lane_at_hang$restarts.log 2>&1
    [ $restarts -le 2 ] || { say "$T: hung a third time; tier stopped (scored on what ran)"; break; }
    "${PY[@]}" -m bench.board stop < /dev/null > /dev/null; start_lane ${T}_r$restarts
  done
  kill $tl 2>/dev/null; wait $tl 2>/dev/null
  "${PY[@]}" -m bench.board stop < /dev/null > /dev/null; last=$(date +%s)
  "${PY[@]}" -m bench.board temp > $OUT/$T.after.json 2>/dev/null
  echo done > $OUT/$T.done
  say "$T end: rows $(wc -l < $OUT/${T}_1.jsonl | tr -d ' '); cpu_max_c=$(temp); hottest logged $(sort -k3 -n $OUT/$T.temps.txt 2>/dev/null | tail -1 | awk '{print $3}') C"
done
"${PY[@]}" -m bench.nd_litert_s117 read LITE=$OUT/LITE_1.jsonl MEDIUM=$OUT/MEDIUM_1.jsonl VERY_HARD=$OUT/VERY_HARD_1.jsonl \
  --calls LITE=300,MEDIUM=600,VERY_HARD=600 > $OUT/result.json 2>&1
"${PY[@]}" -m bench.nd_s118 probs $OUT/LITE_1.jsonl $OUT/MEDIUM_1.jsonl $OUT/VERY_HARD_1.jsonl > $OUT/probs.json 2>&1
S117=results/nd/m9_s117_$CHIP/result.json
if [ -s $S117 ]; then "${PY[@]}" -m bench.nd_s118 contrast $OUT/result.json $S117 > $OUT/contrast.json 2>&1; else echo '"M9-S117 result not in this checkout"' > $OUT/contrast.json; fi
say "M9-S118 done ($CHIP): $(.venv/bin/python -c "import json; d=json.load(open('$OUT/result.json')); print(d['study'].replace('LiteRT NPU','llama.cpp NPU'), {t: v['reading'] for t, v in d['tiers'].items()})") | contrast $(tr -d '\n' < $OUT/contrast.json)"
