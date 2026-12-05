#!/bin/zsh
# Amendment M9-S180 (reports/nd/m9_cause_prereg.md): E5, the energy cost of the HMX-cap fix on two more models, SM8650. Method of M9-S144 unchanged
# (run_energy2_sm8650.sh, pin-hmxsel, arms D_a C_a C_b D_b, 20 agent prompts x 3 = 60 calls per arm, date pinned, cooling <= 35.1 C and >= 10 min).
# Models in this order: Llama 3.2 1B, Qwen3-1.7B (Q4_0 recipe files already on the board, sha256 checked by bench.board). Deletes nothing. No trap.
#   nohup caffeinate -dimsu zsh results/nd/run_m9_s180.sh > results/nd/m9_s180.out 2>&1 < /dev/null &
set -u
cd "${0:A:h}/../.."
export ANDROID_SERIAL=ab8f6592 ND_DATE_STRING="26 Jul 2024"
LOG=results/nd/m9_s180.log; PY=(env -u PYTHONPATH .venv/bin/python)
B=/data/local/tmp/llm/nd_m3; PSEL=$B/pin-hmxsel; AN=results/nd/energy_fuelgauge_sm8750/analysis.py
say() { echo "$(date '+%F %T') $*" | tee -a $LOG; }
pkg_ok() { local L=$HOME/nd-m3-build/$1/pkg/llama.cpp P=$B/$1 ls_ bs
  ls_=$(cd $L && { find ./lib -type f; echo ./bin/llama-server; } | sort | xargs shasum -a 256 | tr -s ' ')
  bs=$(adb shell "cd $P 2>/dev/null && find . -type f | sort | xargs sha256sum" < /dev/null 2>/dev/null | tr -d '\r' | tr -s ' ')
  [[ "$bs" == "$ls_" ]]; }
grep -q "^## Amendments M9-S180" reports/nd/m9_cause_prereg.md || { say "M9-S180 not in the pre-registration; stop"; exit 1; }
[[ "$(adb get-state 2>/dev/null)" == device ]] || { say "SM8650 not connected; stop"; exit 1; }
pkg_ok pin-hmxsel && say "pin-hmxsel on the board equals the laptop's" || { say "pin-hmxsel differs on the board; stop"; exit 1; }
typeset -A F; F[l1b]=Llama-3.2-1B-Instruct-Q4_0-pure-embq8.gguf; F[qw3]=Qwen3-1.7B-Q4_0-pure-embq8.gguf
for mk in l1b qw3; do
  O=results/nd/m9_s180_${mk}_sm8650; say "M9-S180 $mk start (${F[$mk]})"
  ENERGY_MODEL=${F[$mk]} zsh results/nd/run_energy2_sm8650.sh $O M9-S180-$mk "D_a|npu||$PSEL" "C_a|npu|ND_HMX_NHVX=1|$PSEL" "C_b|npu|ND_HMX_NHVX=1|$PSEL" "D_b|npu||$PSEL"
  "${PY[@]}" $AN $O --arms D_a,C_a,C_b,D_b > $O/result.json 2>&1
  say "M9-S180 $mk done: $(tr -d '\n ' < $O/result.json | grep -o '"gross_J_per_call":[-0-9.]*' | tr '\n' ' ')"
done
say "M9-S180 done"
