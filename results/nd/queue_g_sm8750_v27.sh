#!/bin/zsh
# SM8750 queue v27 (G, 2026-11-26 12:4x laptop clock). S's 12:45 TASKS row: S186 valid -> S187 now; S189 amendment A -> rerun in a new
# directory. Order (handoff priority 2 before 3): M9-S187 -> 600 s -> M9-S189 (amendment A). Runners unchanged. Deletes nothing.
#   nohup caffeinate -dimsu zsh results/nd/queue_g_sm8750_v27.sh > results/nd/queue_g_sm8750_v27.out 2>&1 < /dev/null &
cd "${0:A:h}/../.."
say() { echo "$(date '+%F %T') queue v27: $*"; }
PY=(env -u PYTHONPATH .venv/bin/python -B)
[[ -z "$(adb -s 1d9c8f40 shell pidof llama-server genie-t2t-run < /dev/null 2>/dev/null | tr -d '\r')" ]] || { say "a model process is running on the board; stop"; exit 1; }
say "M9-S187"
$PY -m bench.nd_queue_followups matched-context --run-id M9-S187 --serial 1d9c8f40 --gen3-result results/nd/m9s186_sm8650/summary.json \
  --out results/nd/m9_s187_sm8750 --execute >> results/nd/m9_s187_sm8750.out 2>&1 < /dev/null
say "M9-S187 rc=$?: $(tail -1 results/nd/m9_s187_sm8750.out | cut -c1-300)"
sleep 600; say "M9-S189 (amendment A)"
$PY -m bench.nd_rewrite_screen --rewrite-sha 1f17b366a517663e89552b92fc48cb97699cc0ac --out results/nd/m9_s189_sm8750_a --execute \
  >> results/nd/m9_s189_sm8750_a.out 2>&1 < /dev/null
say "M9-S189 (amendment A) rc=$?: $(tail -1 results/nd/m9_s189_sm8750_a.out | cut -c1-300)"
say "done"
