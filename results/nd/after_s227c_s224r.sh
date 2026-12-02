#!/bin/zsh
# Waits for the M9-S227c driver to exit, then runs M9-S224r's registered driver from zero (S224r run note, 3 Dec).
cd /Users/shubhamgupta/Desktop/field-mind/.worktrees/nd-run18
while pgrep -f "run_m9_s227c.sh" > /dev/null; do sleep 60; done
echo "$(date '+%F %T') S227c driver ended; starting M9-S224r"
zsh results/nd/run_m9_s224r.sh
echo "$(date '+%F %T') M9-S224r driver exit $?"
