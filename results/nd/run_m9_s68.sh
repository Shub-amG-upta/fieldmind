#!/bin/zsh
# Amendment M9-53 (#57; S's order note calls it M9-S68, driver name run_m9_s68.sh): the combined safeguard on the agent's held-out boiler diagnoses. Physical arms, 200 prompts x 3
# each, palindromic: O_a K_a L_a S1_a | S1_b L_b K_b O_b. O original (default threads), K safe threads, L the per-layer-
# sync build (pin-layersync, d0fc478e0, default threads), S1 one HVX thread. X / CF / A are replayed by bench.nd_safeguard.
#   nohup caffeinate -dimsu zsh results/nd/run_m9_s68.sh sm8650|sm8750 > results/nd/m9_s68_<chip>.out 2>&1 < /dev/null &
# On the SM8650 K is the 100 us wait build (pin-swait, f7a381369), since its safe thread count (1) equals S1.
# Waits by exact driver names. Pushes pin-layersync if absent (sha256 + --version); deletes nothing.
set -u
cd "${0:A:h}/../.."
CHIP=${1:?usage: run_m9_53.sh sm8650|sm8750}
case $CHIP in
  sm8650) export ANDROID_SERIAL=ab8f6592 COOL_C=35.1; SAFE=W   # K = the 100 us wait build on v75 (amendment, 18 Nov 02:02)
          WAIT_FOR="run_probe_m9_s47.sh|run_m9_s61.sh|run_m9_s58.sh|run_m9_s63.sh|run_m9_s67.sh|run_m9_s64.sh|run_m9_s65.sh|run_m9_s66.sh|run_m9_s69.sh" ;;   # not s56: #34 waits for this one
  sm8750) export ANDROID_SERIAL=1d9c8f40 COOL_C=36.0; SAFE=3
          WAIT_FOR="run_m9_s61.sh|run_m9_s63.sh|run_m9_s67.sh|run_m9_s64.sh|run_m9_s65.sh|run_m9_s66.sh|run_m9_s69.sh" ;;
  *) echo "usage: run_m9_53.sh sm8650|sm8750"; exit 2 ;;
esac
export ALLOW_ERRORS=1
OUT=results/nd/m9_safeguard_$CHIP; mkdir -p $OUT; LOG=$OUT/m9.log
REQ=reports/data/nd_diag_requests.json; MODEL=Llama-3.2-3B-Instruct-Q4_0-pure-embq8.gguf
PY=(env -u PYTHONPATH .venv/bin/python); B=/data/local/tmp/llm/nd_m3; LS=d0fc478e0
DEADLINE=$(date -j -f '%Y-%m-%d %H:%M:%S' '2026-11-21 12:00:00' +%s)
say() { echo "$(date '+%F %T') $*" | tee -a $LOG; }
say "M9-53 driver start ($CHIP); waiting for: $WAIT_FOR"
grep -q '^## Amendment M9-53' reports/nd/m9_cause_prereg.md || { say "M9-53 not in the pre-registration; stop"; exit 1; }
while pgrep -f "$WAIT_FOR" > /dev/null; do sleep 60; done
[[ "$(adb get-state 2>/dev/null)" == device ]] || { say "$CHIP not connected; stop"; exit 1; }
soc=$(adb shell getprop ro.soc.model < /dev/null | tr -d '\r'); [[ $soc == ${(U)CHIP}* ]] || { say "board is $soc; stop"; exit 1; }
while [[ -n "$(adb shell pidof llama-server llama-eval-callback test-backend-ops genie-t2t-run < /dev/null 2>/dev/null | tr -d '\r')" ]]; do sleep 60; done
P=$B/pin-layersync
v=$(adb shell "LD_LIBRARY_PATH=$P/lib ADSP_LIBRARY_PATH=$P/lib $P/bin/llama-server --version 2>&1" < /dev/null | grep -o "commit [0-9a-f]*" | head -1)
if [[ $v != "commit $LS" ]]; then
  L=~/nd-m3-build/pin-layersync/pkg/llama.cpp
  [ -e $L/bin/llama-server ] || { say "pin-layersync not on the board and not on this laptop (S: unpack the zip to ~/nd-m3-build/pin-layersync); stop"; exit 1; }
  free=$(adb shell df -k /data < /dev/null | tail -1 | awk '{print int($4/1024)}'); [ "$free" -gt 500 ] || { say "board free ${free} MB; stop (no deletions)"; exit 1; }
  adb shell mkdir -p $P/bin < /dev/null; adb push $L/lib $P/ < /dev/null | tail -1 >> $LOG; adb push $L/bin/llama-server $P/bin/ < /dev/null | tail -1 >> $LOG
  bs=$(adb shell "cd $P && find . -type f | sort | xargs sha256sum" < /dev/null | tr -d '\r' | tr -s ' ')
  ls_=$(cd $L && { find ./lib -type f; echo ./bin/llama-server; } | sort | xargs shasum -a 256 | tr -s ' ')
  [[ "$bs" == "$ls_" ]] || { say "pin-layersync push: sha256 mismatch; stop"; exit 1; }
  v=$(adb shell "LD_LIBRARY_PATH=$P/lib ADSP_LIBRARY_PATH=$P/lib $P/bin/llama-server --version 2>&1" < /dev/null | grep -o "commit [0-9a-f]*" | head -1)
  [[ $v == "commit $LS" ]] || { say "pin-layersync version check failed ($v); stop"; exit 1; }
  say "pin-layersync pushed: $(echo "$ls_" | wc -l | tr -d ' ') files equal by sha256; $v"
fi
last=$(( $(date +%s) - 600 ))
for spec in "O_a -" "K_a $SAFE" "L_a L" "S1_a 1" "S1_b 1" "L_b L" "K_b $SAFE" "O_b -"; do
  arm=${spec%% *}; set_=${spec#* }
  [ -s $OUT/$arm.jsonl ] && [ $(wc -l < $OUT/$arm.jsonl) -ge 600 ] && { say "arm $arm: done before, skipped"; continue; }
  [ $(date +%s) -ge $DEADLINE ] && { say "deadline reached: $arm not run"; break; }
  envs=""; build=99b95488c; pkg=""
  if [[ $set_ == L ]]; then build=$LS; pkg=$P; elif [[ $set_ == W ]]; then build=f7a381369; pkg=$B/pin-swait; elif [[ $set_ != - ]]; then envs="GGML_HEXAGON_NHVX=$set_"; fi
  print "probs $REQ $MODEL npu $arm $OUT/$arm.jsonl $build $pkg" > $OUT/$arm.jobs
  say "arm $arm set '$set_' env '$envs' build $build"
  ND_LANE_ENV="$envs" REPS=3 DEADLINE=$DEADLINE LAST_END=$last zsh bench/nd_queue.sh $OUT/$arm.jobs $LOG; rc=$?; last=$(date +%s)
  [ $rc -eq 0 ] || { say "arm $arm: queue rc=$rc; stop"; exit 1; }
  hw=$(grep -o "hwinfo: threads [0-9]*, hvx [0-9]*" $OUT/$arm.lane.log | head -1); ls_on=$(grep -c "nd layersync" $OUT/$arm.lane.log)
  [[ $set_ == L && $ls_on -eq 0 ]] && say "$arm: no 'nd layersync' line in the lane log: arm not valid"
  s=$("${PY[@]}" -m bench.nd_diag score $REQ $OUT/$arm.jsonl 2>&1 | .venv/bin/python -c 'import json,sys; a=list(json.load(sys.stdin)["arms"].values())[0]; print(" ".join(f"{k} {v}" for k,v in a.items()))')
  say "$arm done: $hw; layersync lines $ls_on; $s"
done
"${PY[@]}" -m bench.nd_safeguard score $REQ $OUT > $OUT/result.json 2>&1
say "M9-53 done ($CHIP): $(.venv/bin/python -c "import json; d=json.load(open('$OUT/result.json')); print({k: v['reading'] for k, v in d.items()})" 2>/dev/null)"
