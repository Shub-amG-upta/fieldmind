#!/bin/zsh
# G's SM8750 queue v36 (S, 27 Nov; Shubham: "resume 196"): waits for the board on adb, 600 s, then M9-S196r (resume: C_b, B_b, A_b),
# then queue v34 (S197b, S198b, S199) and queue v35 (S202b day 1, S203b, S202b day 2), unchanged. Replaces starting v34 / v35 by hand.
#   F16_SRC=<path> Q4_SRC=<path> [EIGHTB_SRC=<path>] nohup caffeinate -dimsu zsh results/nd/queue_g_sm8750_v36.sh > results/nd/queue_g_sm8750_v36.out 2>&1 < /dev/null &
set -u
cd "${0:A:h}/../.."
export ANDROID_SERIAL=1d9c8f40
say() { echo "$(date '+%F %T') queue v36: $*"; }
say "waiting for 1d9c8f40 on adb"
until [[ "$(adb -s 1d9c8f40 get-state 2>/dev/null)" == device ]]; do sleep 30; done
say "board on adb"; sleep 600
[[ -z "$(adb shell pidof llama-server genie-t2t-run < /dev/null 2>/dev/null | tr -d '\r')" ]] || { say "a model process is running; stop"; exit 1; }
say "M9-S196r"
env -u PYTHONPATH .venv/bin/python -B -m bench.nd_queue_followups matched-context --run-id M9-S196r --serial 1d9c8f40 --out results/nd/m9_s196r_sm8750 --execute >> results/nd/m9_s196r_sm8750.out 2>&1 < /dev/null
say "M9-S196r rc=$?: $(tail -1 results/nd/m9_s196r_sm8750.out | cut -c1-200)"
sleep 600
say "queue v34"; zsh results/nd/queue_g_sm8750_v34.sh >> results/nd/queue_g_sm8750_v34.out 2>&1 < /dev/null
say "queue v35"; zsh results/nd/queue_g_sm8750_v35.sh >> results/nd/queue_g_sm8750_v35.out 2>&1 < /dev/null
say "done"
