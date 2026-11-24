#!/bin/zsh
# SM8750 queue v11 (G, 2026-11-24 15:4x laptop clock), S's 15:34 row: M9-S172 (running) -> M9-S175 twin -> M9-S160 -> M9-S161.
# Replaces queue v10 (its M9-S174 smoke is done: S_a void; its remaining steps were M9-S172 -> M9-S160 -> M9-S161). Waits for pid $1 (M9-S172's driver).
# M9-S175 on the SM8750 needs law_v79 in reports/nd/m9_s175_frozen.json, which S freezes from G's pushed M9-S172 pass-a rows. G pulls it in by hand.
# The queue waits for it up to 120 min after M9-S172 ends; if it is not there, M9-S160 runs first and M9-S175 is tried after it, then after M9-S161.
#   nohup caffeinate -dimsu zsh results/nd/chain_g_sm8750_queue_v11.sh <pid> > results/nd/chain_g_sm8750_queue_v11.out 2>&1 < /dev/null &
cd "${0:A:h}/../.."
P=${1:?pid}; E=(env ANDROID_SERIAL=1d9c8f40 WAIT_FOR=none-xyz)
say() { echo "$(date '+%F %T') queue v11: $*"; }
frozen() { env -u PYTHONPATH .venv/bin/python -c "import json,sys; sys.exit(0 if 'law_v79' in json.load(open('reports/nd/m9_s175_frozen.json')) else 1)" 2>/dev/null; }
r175() { say "M9-S175 (sm8750)"; $E zsh results/nd/run_m9_s175.sh sm8750 >> results/nd/m9_s175_sm8750.out 2>&1 < /dev/null; d175=1; }
say "start; waiting for pid $P"
while kill -0 $P 2>/dev/null; do sleep 60; done
say "M9-S172 driver ended; waiting up to 120 min for law_v79"
d175=0; t=0; while ! frozen && (( t < 120 )); do sleep 60; (( t++ )); done
frozen && r175 || say "law_v79 not frozen after ${t} min; M9-S160 first"
say "M9-S160"; $E zsh results/nd/run_m9_s160.sh >> results/nd/m9_s160.out 2>&1 < /dev/null
(( d175 )) || { frozen && r175; }
say "M9-S161"; $E zsh results/nd/run_m9_s161.sh >> results/nd/m9_s161.out 2>&1 < /dev/null
(( d175 )) || { frozen && r175 || say "M9-S175: law_v79 still not frozen; not run"; }
say "done"
