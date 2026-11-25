#!/bin/zsh
# Mac queue v1 (G, 2026-11-25 21:0x laptop clock): M9-G2 (running) -> 10 min rest -> M9-G4. Waits for pid $1 (M9-G2's driver).
#   nohup caffeinate -dimsu zsh results/nd/chain_g_mac_queue_v1.sh <pid> > results/nd/chain_g_mac_queue_v1.out 2>&1 < /dev/null &
cd "${0:A:h}/../.."
say() { echo "$(date '+%F %T') mac queue v1: $*"; }
P=${1:?pid}; say "waiting for pid $P (M9-G2)"
while kill -0 $P 2>/dev/null; do sleep 60; done
[ -e results/nd/m9_g2_mac/SAFETY_STOP ] && { say "M9-G2 ended with a safety stop; M9-G4 not started (needs G's look)"; exit 0; }
sleep 600; say "M9-G4"; zsh results/nd/run_m9_g4_mac.sh >> results/nd/m9_g4_mac.out 2>&1 < /dev/null; say "M9-G4 rc=$?"
say "done"
