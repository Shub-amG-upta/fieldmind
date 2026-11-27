#!/bin/zsh
# SM8750 queue v32 (G, 2026-11-27 14:5x laptop clock): M9-S196 (S's command unchanged), M9-S196 run note 1.
cd "${0:A:h}/../.."
export ANDROID_SERIAL=1d9c8f40
say() { echo "$(date '+%F %T') queue v32: $*"; }
pids=$(adb shell pidof llama-server genie-t2t-run < /dev/null 2>/dev/null | tr -d '\r'); [[ -z $pids ]] || { say "a model process is running on the board ($pids); stop"; exit 1; }
say "M9-S196"
env -u PYTHONPATH .venv/bin/python -B -m bench.nd_queue_followups matched-context --run-id M9-S196 --serial 1d9c8f40 --out results/nd/m9_s196_sm8750 --execute >> results/nd/m9_s196_sm8750.out 2>&1 < /dev/null
say "M9-S196 rc=$?: $(tail -1 results/nd/m9_s196_sm8750.out | cut -c1-200)"
say "done"
