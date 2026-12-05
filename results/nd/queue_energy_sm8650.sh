#!/bin/zsh
# M9-S34 then M9-S36 (reports/nd/m9_cause_prereg.md) on the SM8650, after M9-S6c2. Never deletes anything.
#   nohup caffeinate -dimsu zsh results/nd/queue_energy_sm8650.sh > results/nd/queue_energy.out 2>&1 < /dev/null &
set -u
cd "${0:A:h}/../.."
export ANDROID_SERIAL=ab8f6592
LOG=results/nd/queue_energy_sm8650.log
say() { echo "$(date '+%F %T') $*" | tee -a $LOG; }
DEADLINE=$(date -j -f '%Y-%m-%d %H:%M:%S' '2026-11-16 10:00:00' +%s)
say "energy queue start; waiting for M9-S6c2"
grep -q '^## Amendments M9-S34, M9-S36' reports/nd/m9_cause_prereg.md || { say "M9-S34/S36 not in the pre-registration; stop"; exit 1; }
while pgrep -f "run_6c2_sm8650.sh" > /dev/null; do sleep 60; done
W=/data/local/tmp/llm/nd_m3/pin-swait; L=$HOME/nd-m3-build/pin-swait/pkg/llama.cpp
b=$(adb shell sha256sum $W/lib/libggml-htp-v75.so < /dev/null | cut -d' ' -f1); l=$(shasum -a 256 $L/lib/libggml-htp-v75.so | cut -d' ' -f1)
[[ -n $b && $b == $l ]] || { say "wait build on the board differs from the laptop package ($b vs $l); stop"; exit 1; }
say "wait build checked: libggml-htp-v75.so $b"
[ $(date +%s) -lt $DEADLINE ] || { say "deadline passed; stop"; exit 1; }
zsh results/nd/run_energy2_sm8650.sh results/nd/energy_fix_sm8650 M9-S34 \
  "N4_a|npu||" "W4_a|npu||$W" "N1_a|npu|GGML_HEXAGON_NHVX=1|" "N1_b|npu|GGML_HEXAGON_NHVX=1|" "W4_b|npu||$W" "N4_b|npu||"; rc=$?
say "M9-S34 driver rc=$rc"
env -u PYTHONPATH .venv/bin/python results/nd/energy_fuelgauge_sm8750/analysis.py results/nd/energy_fix_sm8650 \
  --arms N4_a,W4_a,N1_a,N1_b,W4_b,N4_b --pairs W4_a/N4_a,N1_a/N4_a,W4_a/N1_a,W4_b/N4_b,N1_b/N4_b,W4_b/N1_b \
  > results/nd/energy_fix_sm8650/result.json 2>&1
[ $(date +%s) -lt $DEADLINE ] || { say "deadline passed before M9-S36; stop"; exit 1; }
zsh results/nd/run_energy2_sm8650.sh results/nd/energy_threads_sm8650 M9-S36 \
  "N3|npu|GGML_HEXAGON_NHVX=3|" "N1|npu|GGML_HEXAGON_NHVX=1|" "N4|npu||" "C|cpu||" "N2|npu|GGML_HEXAGON_NHVX=2|"; rc=$?
say "M9-S36 driver rc=$rc"
env -u PYTHONPATH .venv/bin/python results/nd/energy_fuelgauge_sm8750/analysis.py results/nd/energy_threads_sm8650 \
  --arms N1,N2,N3,N4,C --pairs N1/N4,N2/N4,N3/N4,N1/C,N2/C,N3/C,N4/C \
  > results/nd/energy_threads_sm8650/result.json 2>&1
say "energy queue done"
