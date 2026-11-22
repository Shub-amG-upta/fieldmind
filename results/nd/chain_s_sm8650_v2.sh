#!/bin/zsh
# SM8650 chain v2 (S, 23 Nov; Shubham: "yes" to running 11.41 now): replaces chain_s_energy_sm8650.sh (stopped while it was still
# waiting, before any of its steps). Same energy steps, same order, plus M9-S152 (11.41, the work-queue test): it runs at the first
# step boundary after G's pin-wqonce package and build record are on this laptop; if they arrive after the last step, the chain
# waits for them (checking every 10 min) until 28 Nov 12:00.
# Old header: SM8650 chain (S, 22 Nov; Shubham: "queue them wisely by importance and take energy readings also"): after M9-S135 / S137 / S139 / S143,
# in importance order: M9-S144 (E1: the HMX-cap fix's energy) -> M9-S146 (E2: energy under stress) -> M9-S148 (pairs of stages inline,
# with energy) -> M9-S150 (second randomised heat run, with the fuel gauge logged over the whole session). Every energy figure is a
# fuel-gauge reading used as read (energy_fuelgauge_prereg.md method, unchanged). A step that fails is logged and the chain moves on.
# Deletes nothing (each step writes its own new folder). No trap.
#   nohup caffeinate -dimsu zsh results/nd/chain_s_sm8650_v2.sh > results/nd/chain_s_sm8650_v2.out 2>&1 < /dev/null &
set -u
cd "${0:A:h}/../.."
export ANDROID_SERIAL=ab8f6592 ND_DATE_STRING="26 Jul 2024"
WAIT_FOR=${WAIT_FOR:-"run_m9_s135.sh|run_m9_s137.sh|run_m9_s139.sh|run_m9_s143.sh"}
LOG=results/nd/chain_s_sm8650_v2.log; PY=(env -u PYTHONPATH .venv/bin/python)
B=/data/local/tmp/llm/nd_m3; PSEL=$B/pin-hmxsel; PINL=$B/pin-hmxinl; AN=results/nd/energy_fuelgauge_sm8750/analysis.py
say() { echo "$(date '+%F %T') $*" | tee -a $LOG; }
lt() { python3 -c 'import time; print(f"{time.time():.3f}")'; }
sync_clock() { local a b c; a=$(lt); b=$(adb shell cat /proc/uptime < /dev/null | tr -d '\r' | cut -d' ' -f1); c=$(lt); echo "$a,$b,$c"; }
pkg_ok() {   # $1 label: the board copy equals the laptop package by sha256
  local L=$HOME/nd-m3-build/$1/pkg/llama.cpp P=$B/$1 ls_ bs
  ls_=$(cd $L && { find ./lib -type f; echo ./bin/llama-server; } | sort | xargs shasum -a 256 | tr -s ' ')
  bs=$(adb shell "cd $P 2>/dev/null && find . -type f | sort | xargs sha256sum" < /dev/null 2>/dev/null | tr -d '\r' | tr -s ' ')
  [[ "$bs" == "$ls_" ]]; }
say "chain start; waiting for: $WAIT_FOR"
grep -q "^## Amendments M9-S144 to M9-S151" reports/nd/m9_cause_prereg.md || { say "M9-S144..S151 not in the pre-registration; stop"; exit 1; }
grep -q "^## Amendments M9-S152 and M9-S153" reports/nd/m9_cause_prereg.md || { say "M9-S152 not in the pre-registration; stop"; exit 1; }
WQ=$HOME/nd-m3-build/pin-wqonce
wq_ready() { [ -s results/nd/m9_s152_build.txt ] && [ -s $WQ/MANIFEST.sha256 ] && [ -e $WQ/pkg/llama.cpp/lib/libggml-htp-v75.so ]; }
try_s152() {   # run M9-S152 once, as soon as its package is here
  [ -s results/nd/m9_s152_sm8650/reading.json ] && return 0
  wq_ready || { say "M9-S152: pin-wqonce not here yet; next step"; return 0; }
  say "M9-S152 start"; WAIT_FOR=none-xyz zsh results/nd/run_m9_s152.sh sm8650 >> results/nd/m9_s152_sm8650.out 2>&1 < /dev/null
  say "M9-S152 finished: $(tail -1 results/nd/m9_s152_sm8650/m9.log 2>/dev/null | cut -c1-300)"; }
while pgrep -f "$WAIT_FOR" > /dev/null; do sleep 60; done
[[ "$(adb get-state 2>/dev/null)" == device ]] || { say "SM8650 not connected; stop"; exit 1; }
pkg_ok pin-hmxsel && say "pin-hmxsel on the board equals the laptop's" || { say "pin-hmxsel differs on the board: M9-S144 / S146 cannot run"; }
pkg_ok pin-hmxinl && say "pin-hmxinl on the board equals the laptop's" || { say "pin-hmxinl differs on the board: M9-S148 cannot run"; }
try_s152
# 1. M9-S144 (E1, very high)
if pkg_ok pin-hmxsel; then
  O=results/nd/m9_s144_sm8650; say "M9-S144 start"
  zsh results/nd/run_energy2_sm8650.sh $O M9-S144 "D_a|npu||$PSEL" "C_a|npu|ND_HMX_NHVX=1|$PSEL" "C_b|npu|ND_HMX_NHVX=1|$PSEL" "D_b|npu||$PSEL"
  "${PY[@]}" $AN $O --arms D_a,C_a,C_b,D_b > $O/result.json 2>&1
  "${PY[@]}" -m bench.nd_clean check $O/C_a.jsonl,$O/C_b.jsonl $O/D_a.jsonl,$O/D_b.jsonl > $O/clean.json 2>&1
  say "M9-S144 done: $(tr -d '\n ' < $O/result.json | grep -o '"gross_J_per_call":[-0-9.]*' | tr '\n' ' ')"
fi
try_s152
# 2. M9-S146 (E2, high): ST-1's long prompts (saved token ids), 12 x 5 = 60 calls per arm
if pkg_ok pin-hmxsel; then
  O=results/nd/m9_s146_sm8650; say "M9-S146 start"
  ENERGY_CLIENT=stress ENERGY_REQ=reports/data/nd_stress_ids.json ENERGY_REPS=5 zsh results/nd/run_energy2_sm8650.sh $O M9-S146 \
    "D_a|npu||$PSEL" "C_a|npu|ND_HMX_NHVX=1|$PSEL" "C_b|npu|ND_HMX_NHVX=1|$PSEL" "D_b|npu||$PSEL"
  "${PY[@]}" $AN $O --arms D_a,C_a,C_b,D_b > $O/result.json 2>&1
  "${PY[@]}" -m bench.nd_clean check $O/C_a.jsonl,$O/C_b.jsonl $O/D_a.jsonl,$O/D_b.jsonl > $O/clean.json 2>&1
  say "M9-S146 done: $(tr -d '\n ' < $O/result.json | grep -o '"gross_J_per_call":[-0-9.]*' | tr '\n' ' ')"
fi
try_s152
# 3. M9-S148 (pairs of stages inline, high), with energy
if pkg_ok pin-hmxinl; then
  O=results/nd/m9_s148_sm8650; say "M9-S148 start"
  zsh results/nd/run_energy2_sm8650.sh $O M9-S148 "D_a|npu||$PINL" "Pad_a|npu|ND_HMX_INLINE=act+deq|$PINL" "Pdo_a|npu|ND_HMX_INLINE=deq+out|$PINL" \
    "Pao_a|npu|ND_HMX_INLINE=act+out|$PINL" "C_a|npu|ND_HMX_NHVX=1|$PINL" "C_b|npu|ND_HMX_NHVX=1|$PINL" "Pao_b|npu|ND_HMX_INLINE=act+out|$PINL" \
    "Pdo_b|npu|ND_HMX_INLINE=deq+out|$PINL" "Pad_b|npu|ND_HMX_INLINE=act+deq|$PINL" "D_b|npu||$PINL"
  "${PY[@]}" $AN $O --arms D_a,Pad_a,Pdo_a,Pao_a,C_a,C_b,Pao_b,Pdo_b,Pad_b,D_b > $O/result.json 2>&1
  "${PY[@]}" -m bench.nd_s148 read $O 4 > $O/reading.json 2>&1
  say "M9-S148 done: $(.venv/bin/python -c "import json; r=json.load(open('$O/reading.json')); print(r.get('validity'), r.get('reading'))" 2>&1)"
fi
try_s152
# 4. M9-S150 (second randomised heat run, medium), the fuel gauge logged over the whole session
O=results/nd/m9_s150_sm8650; mkdir -p $O; D=/data/local/tmp/llm/energy
cp results/nd/energy_fuelgauge_sm8750/fg_log.sh $O/fg_log.sh; adb shell mkdir -p $D < /dev/null; adb push $O/fg_log.sh $D/ < /dev/null > /dev/null
if [[ "$(adb shell sha256sum $D/fg_log.sh < /dev/null | cut -d' ' -f1)" == "$(shasum -a 256 $O/fg_log.sh | cut -d' ' -f1)" ]]; then
  s1=$(sync_clock); adb shell "su 0 sh -c 'nohup sh $D/fg_log.sh $D/S150_fg.csv $D/S150_fg.stop > /dev/null 2>&1 &'" < /dev/null
  say "M9-S150 start (fuel-gauge logger on)"
  WAIT_FOR=none-xyz zsh results/nd/run_m9_s150.sh sm8650 >> results/nd/m9_s150_sm8650.out 2>&1 < /dev/null
  adb shell "su 0 sh -c 'touch $D/S150_fg.stop'" < /dev/null; sleep 1; s2=$(sync_clock)
  adb pull $D/S150_fg.csv $O/S150_fg.csv < /dev/null > /dev/null
  print "{\"sync_start\":\"$s1\",\"sync_end\":\"$s2\",\"label\":\"fuel-gauge reading (failed validity probe)\"}" > $O/fg_sync.json
  say "M9-S150 done: $(tail -1 $O/run.log 2>/dev/null | cut -c1-200); fuel-gauge samples $(wc -l < $O/S150_fg.csv 2>/dev/null | tr -d ' ')"
else say "M9-S150: logger push failed, run without it"; WAIT_FOR=none-xyz zsh results/nd/run_m9_s150.sh sm8650 >> results/nd/m9_s150_sm8650.out 2>&1 < /dev/null; fi
while [ ! -s results/nd/m9_s152_sm8650/reading.json ] && [ $(date +%Y%m%d%H%M) -lt 202611281200 ]; do
  wq_ready && { try_s152; break; }; sleep 600; done
say "chain done"
