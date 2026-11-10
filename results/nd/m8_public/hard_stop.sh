#!/bin/zsh
# Human: the board must be free by 09:00 on 2026-11-10. At that time, end any board driver
# still running and stop the lane. A session cut off here is kept and labelled partial.
cd "${0:A:h}/../../.."
STOP=$(date -j -f "%Y-%m-%d %H:%M:%S" "2026-11-10 09:00:00" +%s)
while [ $(date +%s) -lt $STOP ]; do sleep 30; done
for f in results/nd/m1b_models/driver.log results/nd/m8_public/driver.log; do
  echo "$(date '+%F %T') HARD STOP 09:00 (human: board free by 09:00)" >> $f
done
# patterns assembled at run time so this script's own command line never matches them
a="run_a"; pkill -f "${a}1.sh"; pkill -f "${a}2.sh"; pkill -f "nd_repeat"" run"
sleep 2
env -u PYTHONPATH .venv/bin/python -m bench.board stop
adb shell 'ps -A | grep -c llama-server'
date
