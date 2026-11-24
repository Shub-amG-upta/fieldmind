#!/bin/zsh
# SM8750 queue v9 (G, 2026-11-24 08:45 laptop clock), S's 07:08 / 07:11 rows: M9-S174 next. S asked M9-S170 -> M9-S174 -> M9-S172; M9-S172
# had already started at 07:43 (S's row read at 08:43), so it is not stopped: M9-S172 (running) -> M9-S174 -> M9-S160 -> M9-S161.
# Replaces queue v8 (02:43), whose remaining steps were M9-S160 -> M9-S161. M9-S174 needs G's pin-dmsync build (results/nd/m9_s174_build.txt +
# ~/nd-m3-build/pin-dmsync); if it is not there when its turn comes, it moves to the end and is tried once more. Each driver checks its own
# registration and files. Waits for pid $1 (M9-S172's driver, run_m9_s172.sh sm8750).
#   nohup caffeinate -dimsu zsh results/nd/chain_g_sm8750_queue_v9.sh <pid> > results/nd/chain_g_sm8750_queue_v9.out 2>&1 < /dev/null &
cd "${0:A:h}/../.."
P=${1:?pid}; E=(env ANDROID_SERIAL=1d9c8f40 WAIT_FOR=none-xyz)
say() { echo "$(date '+%F %T') queue v9: $*"; }
dmsync_ready() { [ -s results/nd/m9_s174_build.txt ] && [ -s $HOME/nd-m3-build/pin-dmsync/MANIFEST.sha256 ]; }
say "start; waiting for pid $P"
while kill -0 $P 2>/dev/null; do sleep 60; done
l174=0
if dmsync_ready; then say "M9-S174"; $E zsh results/nd/run_m9_s174.sh sm8750 >> results/nd/m9_s174_sm8750.out 2>&1 < /dev/null
else say "M9-S174: no pin-dmsync build yet; moved to the end"; l174=1; fi
say "M9-S160"; $E zsh results/nd/run_m9_s160.sh >> results/nd/m9_s160.out 2>&1 < /dev/null
say "M9-S161"; $E zsh results/nd/run_m9_s161.sh >> results/nd/m9_s161.out 2>&1 < /dev/null
(( l174 )) && { if dmsync_ready; then say "M9-S174 (late)"; $E zsh results/nd/run_m9_s174.sh sm8750 >> results/nd/m9_s174_sm8750.out 2>&1 < /dev/null; else say "M9-S174: still no build; not run"; fi; }
say "done"
