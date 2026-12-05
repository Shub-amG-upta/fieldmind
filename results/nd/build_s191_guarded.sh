#!/bin/zsh
# M9-S191 build (G, 2026-11-26 laptop clock) on the Mac while M9-G4 runs: bench/nd_build_m3.sh for commit aa9d4b46d5b4 (pin 99b95488c + the
# S191 patch), label pin-qorder, 4 jobs, container memory 4g. Swap guard: G4 stops at swap growth > 8192 MB over its start (7049 MB), so this
# script stops Docker at swap > 13049 MB (2 GB margin), logs it to G4's run.log as a NOTE, and exits 1. Quits Docker after the build.
cd "${0:A:h}/../.."
SHA=aa9d4b46d5b4d68d1788417850f56937ed556000; LIM=${S191_SWAP_LIM:-13049}; J=${S191_JOBS:-4}; MEMC=${S191_MEM:-4g}; G4LOG=results/nd/m9_g4_mac/run.log
swap_mb() { sysctl -n vm.swapusage | awk '{for(i=1;i<=NF;i++) if($i=="used") {v=$(i+2); sub("M","",v); print int(v)}}'; }
say() { echo "$(date '+%F %T') s191 build: $*"; }
echo "$(date '+%F %T') NOTE (G, not the driver): M9-S191 Docker build (pin-qorder, $J jobs, $MEMC container cap, swap guard at ${LIM} MB) starts now during M9-G4; end time logged here." >> $G4LOG
say "start; swap $(swap_mb) MB, guard ${LIM} MB"
ND_JOBS=$J ND_DOCKER_MEM=$MEMC zsh bench/nd_build_m3.sh $SHA pin-qorder & B=$!
tripped=0
while kill -0 $B 2>/dev/null; do
  s=$(swap_mb); if (( s > LIM )); then tripped=1; say "swap $s MB > $LIM: stopping Docker"; docker ps -q | xargs -r docker kill; kill $B 2>/dev/null; break; fi
  sleep 10
done
wait $B; rc=$?
osascript -e 'quit app "Docker"' 2>/dev/null; sleep 20; pkill -f 'Docker.app/Contents/MacOS/com.docker.backend' 2>/dev/null
echo "$(date '+%F %T') NOTE (G): the M9-S191 Docker build ended (rc=$rc, guard tripped=$tripped); Docker quit." >> $G4LOG
say "done rc=$rc tripped=$tripped swap $(swap_mb) MB"
(( tripped )) && exit 1; exit $rc
