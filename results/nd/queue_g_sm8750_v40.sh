#!/bin/zsh
# SM8750 queue v40 (G, 2026-11-29 01:5x laptop clock). Gagan: "continue running please". The 4 files in m9_board_evict_2026-11-27_sm8750.txt
# were removed (board free 5.8G), so v39's last two steps, unchanged commands: M9-S198b -> M9-S199. After the 8B push S199's F16 file
# will likely not fit; S199's own free-space check then stops it (deletes nothing).
#   F16_SRC=<path> Q4_SRC=<path> EIGHTB_SRC=<path> nohup caffeinate -dimsu zsh results/nd/queue_g_sm8750_v40.sh > results/nd/queue_g_sm8750_v40.out 2>&1 < /dev/null &
set -u
cd "${0:A:h}/../.."
export ANDROID_SERIAL=1d9c8f40
LOG=results/nd/queue_g_sm8750_v40.log; say() { echo "$(date '+%F %T') v40: $*" | tee -a $LOG; }
step() { local name=$1 out=$2; shift 2; say "$name"; "$@" > $out 2>&1 < /dev/null; say "$name rc=$?: $(tail -1 $out | cut -c1-200)"; }
say "start"
step M9-S198b results/nd/m9_s198_sm8750.r3.out env WAIT_FOR=none-xyz-s198 zsh results/nd/run_m9_s198.sh sm8750
step M9-S199 results/nd/m9_s199_sm8750.r3.out env WAIT_FOR=none-xyz-s199 zsh results/nd/run_m9_s199_sm8750.sh
say "done"
