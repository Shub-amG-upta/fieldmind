#!/bin/zsh
# After the SM8650 dropped off USB (1 Dec 05:45): wait until it is back and stable for 2 min, then M9-S216 (resumes at M2), then M9-S220 B.
cd "${0:A:h}/../.."
until [[ "$(adb -s ab8f6592 get-state 2>/dev/null)" == device ]]; do sleep 30; done
sleep 300; [[ "$(adb -s ab8f6592 get-state 2>/dev/null)" == device ]] || exec zsh $0
echo "$(date '+%F %T') SM8650 back; M9-S216 M2"
zsh results/nd/run_m9_s216.sh >> results/nd/m9_s216_sm8650.out 2>&1 < /dev/null
echo "$(date '+%F %T') M9-S220 B"
zsh results/nd/run_m9_s220.sh >> results/nd/m9_s220.out 2>&1 < /dev/null
echo "$(date '+%F %T') chain done"
