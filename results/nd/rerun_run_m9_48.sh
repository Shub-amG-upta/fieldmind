#!/bin/zsh
# G, 2026-11-17 14:05: wait for the first M9-48 driver (pid given) to end, then start the fixed driver, which resumes
# (GN, LA, LB skipped; GA, GB run). This wrapper's own name matches "run_m9_48.sh", so M9-49 keeps waiting meanwhile.
cd "${0:A:h}/../.."
while kill -0 $1 2>/dev/null; do sleep 5; done
zsh results/nd/run_m9_48.sh >> results/nd/m9_48.out 2>&1 < /dev/null
