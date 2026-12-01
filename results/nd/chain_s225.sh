#!/bin/zsh
# M9-S225 (newest master, Llama 3.2 1B) then M9-S225c (pinned build, same-day control), 10-min gap.
cd /Users/shubhamgupta/Desktop/field-mind/.worktrees/nd-run18
zsh results/nd/run_m9_s225.sh > results/nd/m9_s225.out 2>&1 < /dev/null
sleep 600
zsh results/nd/run_m9_s225c.sh > results/nd/m9_s225c.out 2>&1 < /dev/null
echo "$(date '+%F %T') chain done"
