#!/bin/zsh
# After M9-S74 (Phi) ends on the SM8750: clear GO and restart M9-S73 (#34 twin), which resumes at W70_a.
cd "${0:A:h}/../../.."
while pgrep -f "run_m9_s74.sh sm8750" > /dev/null; do sleep 30; done
rm -f results/nd/m9_phi_sm8750/GO
echo "$(date '+%F %T') resume_s73: M9-S74 ended; GO cleared; restarting run_m9_s73.sh" >> results/nd/m9_phi_sm8750/board_space.log
nohup caffeinate -dimsu zsh results/nd/run_m9_s73.sh >> results/nd/m9_s73_sm8750.out 2>&1 < /dev/null &
