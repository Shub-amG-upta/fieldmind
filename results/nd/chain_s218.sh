#!/bin/zsh
# Start M9-S218 on the vivo once M9-S217's driver (pid given; chain_s217 execs into it) has exited.
cd "${0:A:h}/../.."
while kill -0 ${1:?pid of the M9-S217 chain / driver} 2> /dev/null; do sleep 60; done
echo "$(date '+%F %T') M9-S217 ended; starting M9-S218"
exec zsh results/nd/run_m9_s218.sh 10BG2A1J1E004FY
