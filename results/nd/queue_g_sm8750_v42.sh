#!/bin/zsh
# SM8750 queue v42 (G, 2026-11-30 00:3x laptop clock). Shubham TASKS 2026-11-29 21:32: after S198d (valid), M9-S208b then M9-S204b,
# both commands unchanged from that row. 600 s cooling gap between them. Pushes and deletes nothing.
#   nohup caffeinate -dimsu zsh results/nd/queue_g_sm8750_v42.sh > results/nd/queue_g_sm8750_v42.out 2>&1 < /dev/null &
cd "${0:A:h}/../.."
say() { echo "$(date '+%F %T') queue v42: $*"; }
say "M9-S208b"; zsh results/nd/run_m9_s208b.sh > results/nd/m9_s208b.out 2>&1 < /dev/null; say "M9-S208b rc=$?: $(tail -1 results/nd/m9_s208b.out)"
sleep 600; say "M9-S204b"
env -u PYTHONPATH .venv/bin/python -B -m bench.nd_queue_followups admission --run-id M9-S204b --serial 1d9c8f40 --out results/nd/m9_s204b_sm8750 --execute > results/nd/m9_s204b_sm8750.out 2>&1 < /dev/null
say "M9-S204b rc=$?: $(tail -1 results/nd/m9_s204b_sm8750.out)"
say "done"
