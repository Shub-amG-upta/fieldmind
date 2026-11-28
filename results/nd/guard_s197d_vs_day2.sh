#!/bin/zsh
# G, 2026-11-28 14:4x: S197d (rerun) and v39's sleeping S202b day-2 driver must not overlap. Day 2 is ready at ~19:52 and only waits
# for "no llama-server"; if S197d is still running at 19:45, stop v39 and its day-2 driver (no rows, no call) and log it. Deletes nothing.
cd "${0:A:h}/../.."
until [[ "$(date +%H%M)" -ge 1945 ]]; do pgrep -f "run_m9_s197c.sh sm8750" > /dev/null || { echo "$(date '+%F %T') guard: S197d ended before 19:45; nothing to do"; exit 0; }; sleep 60; done
pgrep -f "run_m9_s197c.sh sm8750" > /dev/null || { echo "$(date '+%F %T') guard: S197d ended; nothing to do"; exit 0; }
[ -s results/nd/m9_s202_sm8750/day2/S202.jsonl ] && { echo "$(date '+%F %T') guard: day 2 already has rows; not touching it"; exit 1; }
pkill -f queue_g_sm8750_v39.sh; pkill -f "run_m9_s202.sh sm8750 day2"
echo "$(date '+%F %T') guard: S197d still running at 19:45; stopped v39 and the sleeping day-2 driver (no rows, no call)" | tee -a results/nd/queue_g_sm8750_v39.log
