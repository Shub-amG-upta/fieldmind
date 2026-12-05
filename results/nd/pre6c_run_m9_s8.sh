#!/bin/zsh
# Moves #8 (Genie, M9-S8) ahead of #6c on Shubham's instruction: waits for A9c to finish, then runs the Genie driver.
# While this wrapper is alive, #6c's driver waits (its pgrep pattern "run_m9_s8.sh" matches this file's name too).
# The later call of run_m9_s8.sh in queue_s4 then finds G1/G2 complete and only re-analyses.
set -u
cd "${0:A:h}/../.."
FEB=/private/tmp/claude-501/-Users-shubhamgupta-Desktop-field-mind/97cb8bf9-7f09-49c1-b117-2c36e173b976/scratchpad/feb
say() { echo "$(date '+%F %T') [pre6c] $*" | tee -a results/nd/queue_s.log; }
say "Genie moved ahead of #6c; waiting for A9c"
until grep -q "A9c driver done" $FEB/results/echo/RUNLOG_a9c.txt 2>/dev/null; do sleep 20; done
say "#8 Genie starts"; zsh results/nd/run_m9_s8.sh > results/nd/m9_s8.out 2>&1 < /dev/null; say "#8 exited rc=$?"
