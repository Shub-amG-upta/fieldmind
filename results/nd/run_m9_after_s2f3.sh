#!/bin/zsh
# Amendment M9-4: wait for Shubham's S2+F3 driver to exit, then the board to be idle for 5 min, then M9-2 (qwen3), then M9-3 (llama100)
set -u
cd "${0:A:h}/../.."
export ANDROID_SERIAL=1d9c8f40
LOG=results/nd/m9_qwen3_sm8750/m9.log
while pgrep -f "run_s2_f3_sm8750.sh" >/dev/null; do sleep 60; done
sleep 120   # let the F3 retry script start its lanes
while pgrep -f "run_f3_retry_sm8750.sh" >/dev/null; do sleep 60; done
free=0; while [ $free -lt 5 ]; do [[ -z "$(adb shell pidof llama-server < /dev/null | tr -d '\r')" ]] && free=$((free+1)) || free=0; sleep 60; done
echo "$(date '+%F %T') RESUMED (amendment M9-4) after Shubham's S2+F3; board idle 5 min" >> $LOG
zsh results/nd/run_m9_overnight.sh qwen3 && zsh results/nd/run_m9_overnight.sh llama100
