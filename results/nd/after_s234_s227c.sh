#!/bin/zsh
# Waits for the M9-S234 chain to end, then runs M9-S227c's registered driver.
cd /Users/shubhamgupta/Desktop/field-mind/.worktrees/nd-run18
while pgrep -f chain_s234_sm8750.sh > /dev/null; do sleep 60; done
echo "$(date '+%F %T') S234 chain ended; starting M9-S227c"
zsh results/nd/run_m9_s227c.sh
echo "$(date '+%F %T') M9-S227c driver exit $?"
