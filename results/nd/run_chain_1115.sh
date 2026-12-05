#!/bin/zsh
# SM8750 queue for the night of 15-16 Nov (human, about 17:45: "resume running stuff"; 18:00: "plan the queue and continue").
# Runs, one after another: M9-33 (already running) -> Shubham's shape test #3 part 2 -> M9-34 (energy of the fix)
# -> M9-35 (tuner) -> M9-36 (energy along the thread curve). Each step's own driver checks its pre-registration.
set -u
cd "${0:A:h}/../.."
LOG=results/nd/chain_1115.log
say() { echo "$(date '+%F %T') $*" | tee -a $LOG; }
say "chain start; waiting for M9-33"
while pgrep -f "results/nd/run_m9_33.sh" > /dev/null; do sleep 60; done
say "shape test (#3 part 2, S's driver)"
zsh results/nd/run_shape3_sm8750.sh > results/nd/shape3.out 2>&1 < /dev/null; say "shape test rc=$?"
say "M9-34 (E1)"
zsh results/nd/run_energy2_sm8750.sh results/nd/m9_energy_fix_sm8750 M9-34 \
  "N6_a|npu||" "W6_a|npu||/data/local/tmp/llm/nd_m3/pin-swait" "N3_a|npu|GGML_HEXAGON_NHVX=3|" \
  "N3_b|npu|GGML_HEXAGON_NHVX=3|" "W6_b|npu||/data/local/tmp/llm/nd_m3/pin-swait" "N6_b|npu||" \
  > results/nd/m9_34.out 2>&1 < /dev/null; say "M9-34 rc=$?"
say "M9-35 (tuner)"
zsh results/nd/run_m9_35.sh > results/nd/m9_35.out 2>&1 < /dev/null; say "M9-35 rc=$?"
say "M9-36 (E2)"
zsh results/nd/run_energy2_sm8750.sh results/nd/m9_energy_threads_sm8750 M9-36 \
  "N4|npu|GGML_HEXAGON_NHVX=4|" "N1|npu|GGML_HEXAGON_NHVX=1|" "N6|npu||" "C|cpu||" \
  "N3|npu|GGML_HEXAGON_NHVX=3|" "N5|npu|GGML_HEXAGON_NHVX=5|" "N2|npu|GGML_HEXAGON_NHVX=2|" \
  > results/nd/m9_36.out 2>&1 < /dev/null; say "M9-36 rc=$?"
say "chain done"
