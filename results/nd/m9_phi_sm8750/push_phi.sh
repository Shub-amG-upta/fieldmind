#!/bin/zsh
# M9-S74 on the SM8750: when Shubham's AirDrop lands, check the Phi GGUF against CANDIDATES, wait for the Q8_0 deletion
# (free_space.sh), push it, check the board copy, set GO (M9-S73 steps aside) and start run_m9_s74.sh sm8750.
cd "${0:A:h}/../../.."
LOG=results/nd/m9_phi_sm8750/board_space.log; N=Phi-3.5-mini-instruct-Q4_0-pure-embq8.gguf
SHA=952d95c215941c5248c4234666961ed7375952df451d166c8e058fa75fd0c081
say() { echo "$(date '+%F %T') $*" | tee -a $LOG; }
say "push_phi: waiting for ~/Downloads/$N"
until [ -s ~/Downloads/$N ] && [ $(stat -f%z ~/Downloads/$N) -eq 2249282784 ]; do sleep 30; done
sleep 20
[[ $(shasum -a 256 ~/Downloads/$N | cut -d' ' -f1) == $SHA ]] || { say "laptop copy sha256 differs; stop"; exit 1; }
say "push_phi: laptop copy sha256 OK; waiting for the Q8_0 deletion"
until grep -q "deleted /data/local/tmp/llm/Llama-3.2-3B-Instruct-Q8_0" $LOG; do sleep 30; done
adb -s 1d9c8f40 push ~/Downloads/$N /data/local/tmp/llm/$N < /dev/null | tail -1 >> $LOG
[[ $(adb -s 1d9c8f40 shell sha256sum /data/local/tmp/llm/$N < /dev/null | awk '{print $1}') == $SHA ]] || { say "board copy sha256 differs; stop"; exit 1; }
say "push_phi: board copy sha256 OK; GO set; starting run_m9_s74.sh sm8750"
touch results/nd/m9_phi_sm8750/GO
nohup caffeinate -dimsu zsh results/nd/run_m9_s74.sh sm8750 > results/nd/m9_s74_sm8750.out 2>&1 < /dev/null &
