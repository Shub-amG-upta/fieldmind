#!/bin/zsh
# SM8750 chain for G (proposed by S, 22 Nov; Shubham: "queue them wisely by importance and take energy readings also"), in importance
# order: M9-S145 (E1: the HMX-cap fix's energy, very high) -> M9-S149 (energy and time per correct GSM8K answer, high) -> M9-S147
# (E2: energy under stress, high) -> M9-S151 (pairs of stages inline, with energy, high). Every energy figure is a fuel-gauge reading
# used as read (energy_fuelgauge_prereg.md method, unchanged). A step that fails is logged and the chain moves on. Deletes nothing.
#   ANDROID_SERIAL=1d9c8f40 WAIT_FOR=<your chain> nohup caffeinate -dimsu zsh results/nd/chain_g_energy_sm8750.sh > results/nd/chain_g_energy_sm8750.out 2>&1 < /dev/null &
set -u
cd "${0:A:h}/../.."
export ANDROID_SERIAL=${ANDROID_SERIAL:-1d9c8f40} ND_DATE_STRING="26 Jul 2024"
WAIT_FOR=${WAIT_FOR:-"none-xyz"}
LOG=results/nd/chain_g_energy_sm8750.log; PY=(env -u PYTHONPATH .venv/bin/python)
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
while pgrep -f "$WAIT_FOR" > /dev/null; do sleep 60; done
[[ "$(adb get-state 2>/dev/null)" == device ]] || { say "SM8750 not connected; stop"; exit 1; }
pkg_ok pin-hmxsel && say "pin-hmxsel on the board equals the laptop's" || { say "pin-hmxsel differs on the board: M9-S144 / S146 cannot run"; }
pkg_ok pin-hmxinl && say "pin-hmxinl on the board equals the laptop's" || { say "pin-hmxinl differs on the board: M9-S148 cannot run"; }
# 1. M9-S145 (E1, very high)
if pkg_ok pin-hmxsel; then
  O=results/nd/m9_s145_sm8750; say "M9-S145 start"
  zsh results/nd/run_energy2_sm8750.sh $O M9-S145 "D_a|npu||$PSEL" "C_a|npu|ND_HMX_NHVX=1|$PSEL" "C_b|npu|ND_HMX_NHVX=1|$PSEL" "D_b|npu||$PSEL"
  "${PY[@]}" $AN $O --arms D_a,C_a,C_b,D_b > $O/result.json 2>&1
  "${PY[@]}" -m bench.nd_clean check $O/C_a.jsonl,$O/C_b.jsonl $O/D_a.jsonl,$O/D_b.jsonl > $O/clean.json 2>&1
  say "M9-S145 done: $(tr -d '\n ' < $O/result.json | grep -o '"gross_J_per_call":[-0-9.]*' | tr '\n' ' ')"
fi
# 2. M9-S149 (energy and time per correct GSM8K answer, high): 100 questions x 1 pass per arm, D default vs F = the HMX cap
if pkg_ok pin-hmxsel; then
  O=results/nd/m9_s149_sm8750; R=reports/data/nd_gsm8k100_requests.json; say "M9-S149 start"
  ENERGY_REQ=$R ENERGY_REPS=1 zsh results/nd/run_energy2_sm8750.sh $O M9-S149 "D_a|npu||$PSEL" "F_a|npu|ND_HMX_NHVX=1|$PSEL" "F_b|npu|ND_HMX_NHVX=1|$PSEL" "D_b|npu||$PSEL"
  "${PY[@]}" $AN $O --arms D_a,F_a,F_b,D_b > $O/result.json 2>&1
  "${PY[@]}" -m bench.nd_energy_correct $R $O/result.json $O D_a,D_b F_a,F_b > $O/per_correct.json 2>&1
  say "M9-S149 done: $(.venv/bin/python -c "import json; r=json.load(open('$O/per_correct.json')); print(r['D']['accuracy'], r['F']['accuracy'], r['J_per_correct_D_over_F'], r['reading'])" 2>&1)"
fi
# 3. M9-S147 (E2, high): ST-1's long prompts (saved token ids), 12 x 5 = 60 calls per arm
if pkg_ok pin-hmxsel; then
  O=results/nd/m9_s147_sm8750; say "M9-S147 start"
  ENERGY_CLIENT=stress ENERGY_REQ=reports/data/nd_stress_ids.json ENERGY_REPS=5 zsh results/nd/run_energy2_sm8750.sh $O M9-S147 \
    "D_a|npu||$PSEL" "C_a|npu|ND_HMX_NHVX=1|$PSEL" "C_b|npu|ND_HMX_NHVX=1|$PSEL" "D_b|npu||$PSEL"
  "${PY[@]}" $AN $O --arms D_a,C_a,C_b,D_b > $O/result.json 2>&1
  "${PY[@]}" -m bench.nd_clean check $O/C_a.jsonl,$O/C_b.jsonl $O/D_a.jsonl,$O/D_b.jsonl > $O/clean.json 2>&1
  say "M9-S147 done: $(tr -d '\n ' < $O/result.json | grep -o '"gross_J_per_call":[-0-9.]*' | tr '\n' ' ')"
fi
# 4. M9-S151 (pairs of stages inline, high), with energy
if pkg_ok pin-hmxinl; then
  O=results/nd/m9_s151_sm8750; say "M9-S151 start"
  zsh results/nd/run_energy2_sm8750.sh $O M9-S151 "D_a|npu||$PINL" "Pad_a|npu|ND_HMX_INLINE=act+deq|$PINL" "Pdo_a|npu|ND_HMX_INLINE=deq+out|$PINL" \
    "Pao_a|npu|ND_HMX_INLINE=act+out|$PINL" "C_a|npu|ND_HMX_NHVX=1|$PINL" "C_b|npu|ND_HMX_NHVX=1|$PINL" "Pao_b|npu|ND_HMX_INLINE=act+out|$PINL" \
    "Pdo_b|npu|ND_HMX_INLINE=deq+out|$PINL" "Pad_b|npu|ND_HMX_INLINE=act+deq|$PINL" "D_b|npu||$PINL"
  "${PY[@]}" $AN $O --arms D_a,Pad_a,Pdo_a,Pao_a,C_a,C_b,Pao_b,Pdo_b,Pad_b,D_b > $O/result.json 2>&1
  "${PY[@]}" -m bench.nd_s148 read $O 6 > $O/reading.json 2>&1
  say "M9-S151 done: $(.venv/bin/python -c "import json; r=json.load(open('$O/reading.json')); print(r.get('validity'), r.get('reading'))" 2>&1)"
fi
say "chain done"
