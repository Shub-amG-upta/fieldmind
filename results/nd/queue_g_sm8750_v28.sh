#!/bin/zsh
# SM8750 queue v28 (G, 2026-11-26 18:5x laptop clock). TASKS row S -> G 18:40 (Shubham: "yes"): M9-S187r, then M9-S185 r3. Deletes nothing.
# This file's name must not contain the supervisor pattern run_m9_s185_r3.sh checks for.
#   nohup caffeinate -dimsu zsh results/nd/queue_g_sm8750_v28.sh > results/nd/queue_g_sm8750_v28.out 2>&1 < /dev/null &
cd "${0:A:h}/../.."
export ANDROID_SERIAL=1d9c8f40
PY=(env -u PYTHONPATH .venv/bin/python -B)
say() { echo "$(date '+%F %T') queue v28: $*"; }
say "M9-S187r"
$PY -m bench.nd_queue_followups matched-context --run-id M9-S187r --serial 1d9c8f40 --out results/nd/m9_s187r_sm8750 --gen3-result results/nd/m9s186_sm8650/summary.json --execute >> results/nd/m9_s187r_sm8750.out 2>&1 < /dev/null
say "M9-S187r rc=$?: $(tail -1 results/nd/m9_s187r_sm8750.out | cut -c1-200)"
sleep 600; say "M9-S185 r3"
zsh results/nd/run_m9_s185_r3.sh --execute >> results/nd/m9_s185_r3_sm8750.out 2>&1 < /dev/null; say "M9-S185 r3 rc=$?"
say "done"
