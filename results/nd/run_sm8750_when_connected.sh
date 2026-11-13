#!/bin/zsh
# Waits for the SM8750 (1d9c8f40), checks it (SoC, pinned build, no lane running), then runs M9-8 pass B and M9-9
# (results/nd/run_m9_8_resume.sh, which skips finished arms and calls run_m9_9.sh at the end).
set -u
cd "${0:A:h}/../.."
LOG=results/nd/m9_threads_sm8750/m9.log; S=1d9c8f40; P=/data/local/tmp/llm/llama.cpp
say() { echo "$(date '+%F %T') $*" | tee -a $LOG; }
say "waiting for the SM8750 ($S) to be connected"
until [[ "$(adb -s $S get-state 2>/dev/null)" == device ]]; do sleep 15; done
sleep 20
soc=$(adb -s $S shell getprop ro.soc.model < /dev/null | tr -d '\r')
ver=$(adb -s $S shell "LD_LIBRARY_PATH=$P/lib ADSP_LIBRARY_PATH=$P/lib $P/bin/llama-server --version 2>&1" < /dev/null | grep -o "commit [0-9a-f]*" | head -1)
lane=$(adb -s $S shell pidof llama-server < /dev/null | tr -d '\r')
up=$(adb -s $S shell cat /proc/uptime < /dev/null | cut -d' ' -f1)
say "SM8750 connected: soc $soc; $ver; llama-server pid '${lane}'; uptime $up s"
[[ $soc == SM8750* && $ver == "commit 99b95488c" ]] || { say "SM8750 check failed; stop"; exit 1; }
[[ -z $lane ]] || { say "a llama-server is running on the SM8750 (Shubham's?); not touching it; stop"; exit 1; }
zsh results/nd/run_m9_8_resume.sh
