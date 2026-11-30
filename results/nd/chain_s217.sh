#!/bin/zsh
# Start M9-S217 on the vivo once M9-S215's driver (pid given) has exited.
cd "${0:A:h}/../.."
while kill -0 ${1:?pid of the M9-S215 driver} 2> /dev/null; do sleep 60; done
echo "$(date '+%F %T') M9-S215 ended; starting M9-S217"
exec zsh results/nd/run_m9_s217.sh 10BG2A1J1E004FY
