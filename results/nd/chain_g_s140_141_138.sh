#!/bin/zsh
# SM8750 after M9-S136 (its chain, pid $1): M9-S140 -> push the 8B by hand-equivalent step (sha256 checked; space was freed by G with
# Gagan's OK) -> M9-S141 -> M9-S138 (needs G's pin-hmxinl build; its driver says "not run" and moves on if the build is missing).
cd "${0:A:h}/../.."
P=${1:?chain pid}; E=(env ANDROID_SERIAL=1d9c8f40 WAIT_FOR=none-xyz)
while kill -0 $P 2>/dev/null; do sleep 60; done
$E zsh results/nd/run_m9_s139.sh sm8750 >> results/nd/m9_s140_sm8750.out 2>&1 < /dev/null
G8=Meta-Llama-3.1-8B-Instruct-Q4_0-pure-embq8.gguf; W=cc8f3ba748a7722fb10bf7ef952c61c031a284d9317cec215ed1a6ba595ee4a6; L=results/nd/m9_s141_sm8750.out
echo "$(date '+%F %T') G: pushing the 8B to /data/local/tmp/llm/ (board free $(adb -s 1d9c8f40 shell df -k /data < /dev/null | tail -1 | awk '{print int($4/1024)}') MB)" >> $L
adb -s 1d9c8f40 push ~/fieldmind-build/gguf/$G8 /data/local/tmp/llm/$G8 < /dev/null | tail -1 >> $L
got=$(adb -s 1d9c8f40 shell sha256sum /data/local/tmp/llm/$G8 < /dev/null | cut -d' ' -f1)
if [[ $got == $W ]]; then echo "$(date '+%F %T') G: 8B on the board, sha256 equal" >> $L; $E zsh results/nd/run_m9_s141.sh >> $L 2>&1 < /dev/null
else echo "$(date '+%F %T') G: 8B sha256 differs on the board ($got); M9-S141 not run" >> $L; fi
$E zsh results/nd/run_m9_s137.sh sm8750 >> results/nd/m9_s138_sm8750.out 2>&1 < /dev/null
