#!/bin/zsh
# Amendment M9-6: M9-5 (temperature control), then M9-3's remaining arms, with failed calls recorded (ALLOW_ERRORS=1).
set -u
cd "${0:A:h}/../.."
export ALLOW_ERRORS=1
mv results/nd/m9_temp_sm8750/HC_pass1.jobs results/nd/m9_temp_sm8750/HC_pass1.jobs.stopped 2>/dev/null
zsh results/nd/run_m9_temp.sh
zsh results/nd/run_m9_overnight.sh llama100
