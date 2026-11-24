#!/bin/zsh
# SM8750 queue v12 (G, 2026-11-24 18:09 laptop clock). HUMAN OVERRIDE (Gagan, between 17:48 and 18:09: "move the threshold to 40"): every SM8750 driver runs with
# COOL_C_SM8750=40.0 (drivers default to the registered 36.0 when it is unset). S had asked (17:35) to keep 36.0 and decide himself at 19:30;
# Gagan overrode that. Replaces queue v11 (stopped while M9-S172 W30_b was cooling, not started). M9-S172 (resume; W30_b W0_b C_b) -> wait up to
# 120 min for law_v79 -> M9-S175 twin -> M9-S160 -> M9-S161 (M9-S175 retried later if not frozen).
#   nohup caffeinate -dimsu zsh results/nd/chain_g_sm8750_queue_v12.sh > results/nd/chain_g_sm8750_queue_v12.out 2>&1 < /dev/null &
cd "${0:A:h}/../.."
E=(env ANDROID_SERIAL=1d9c8f40 WAIT_FOR=none-xyz COOL_C_SM8750=40.0)
say() { echo "$(date '+%F %T') queue v12: $*"; }
frozen() { env -u PYTHONPATH .venv/bin/python -c "import json,sys; sys.exit(0 if 'law_v79' in json.load(open('reports/nd/m9_s175_frozen.json')) else 1)" 2>/dev/null; }
r175() { say "M9-S175 (sm8750)"; $E zsh results/nd/run_m9_s175.sh sm8750 >> results/nd/m9_s175_sm8750.out 2>&1 < /dev/null; d175=1; }
say "start (COOL_C_SM8750=40.0); M9-S172 (resume)"; $E zsh results/nd/run_m9_s172.sh sm8750 >> results/nd/m9_s172_sm8750.out 2>&1 < /dev/null
say "M9-S172 driver ended; waiting up to 120 min for law_v79"
d175=0; t=0; while ! frozen && (( t < 120 )); do sleep 60; (( t++ )); done
frozen && r175 || say "law_v79 not frozen after ${t} min; M9-S160 first"
say "M9-S160"; $E zsh results/nd/run_m9_s160.sh >> results/nd/m9_s160.out 2>&1 < /dev/null
(( d175 )) || { frozen && r175; }
say "M9-S161"; $E zsh results/nd/run_m9_s161.sh >> results/nd/m9_s161.out 2>&1 < /dev/null
(( d175 )) || { frozen && r175 || say "M9-S175: law_v79 still not frozen; not run"; }
say "done"
