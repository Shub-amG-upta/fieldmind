#!/bin/zsh
# Start M9-S215 on the vivo once M9-S123's driver has ended.
cd "${0:A:h}/../.."
while pgrep -f "run_m9_s123.sh 10BG2A1J1E004FY" > /dev/null; do sleep 60; done
echo "$(date '+%F %T') S123 ended; starting M9-S215"
exec zsh results/nd/run_m9_s215.sh 10BG2A1J1E004FY
