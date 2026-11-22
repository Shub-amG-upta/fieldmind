#!/bin/zsh
# SM8750 queue in S's order of importance (TASKS 2026-11-22 17:36 and 20:38), after the M9-S132 -> S133 -> S134 chain (pid $1) exits:
#   push the 8B (sha256 checked) -> M9-S141 -> M9-S138 (pushes pin-hmxinl) -> M9-S136 (pushes pin-hmxsel)
#   -> S's energy chain (M9-S145, S149, S147, S151; needs both packages on the board, so it goes after S136, not before)
#   -> M9-S140 -> M9-S133 rerun in full.
# The void M9-S133 partial (USB drop 16:19:35) was moved aside to *.void_usbdrop_1619 by G before this chain started (S: "keep as void").
cd "${0:A:h}/../.."
P=${1:?chain pid}; E=(env ANDROID_SERIAL=1d9c8f40 WAIT_FOR=none-xyz)
while kill -0 $P 2>/dev/null; do sleep 60; done
G8=Meta-Llama-3.1-8B-Instruct-Q4_0-pure-embq8.gguf; W=cc8f3ba748a7722fb10bf7ef952c61c031a284d9317cec215ed1a6ba595ee4a6; L=results/nd/m9_s141_sm8750.out
echo "$(date '+%F %T') G: pushing the 8B to /data/local/tmp/llm/ (board free $(adb -s 1d9c8f40 shell df -k /data < /dev/null | tail -1 | awk '{print int($4/1024)}') MB)" >> $L
adb -s 1d9c8f40 push ~/fieldmind-build/gguf/$G8 /data/local/tmp/llm/$G8 < /dev/null | tail -1 >> $L
got=$(adb -s 1d9c8f40 shell sha256sum /data/local/tmp/llm/$G8 < /dev/null | cut -d' ' -f1)
if [[ $got == $W ]]; then echo "$(date '+%F %T') G: 8B on the board, sha256 equal" >> $L; $E zsh results/nd/run_m9_s141.sh >> $L 2>&1 < /dev/null
else echo "$(date '+%F %T') G: 8B sha256 differs on the board ($got); M9-S141 not run" >> $L; fi
$E zsh results/nd/run_m9_s137.sh sm8750 >> results/nd/m9_s138_sm8750.out 2>&1 < /dev/null
$E zsh results/nd/run_m9_s135.sh sm8750 >> results/nd/m9_s136_sm8750.out 2>&1 < /dev/null
$E zsh results/nd/chain_g_energy_sm8750.sh >> results/nd/chain_g_energy_sm8750.out 2>&1 < /dev/null
$E zsh results/nd/run_m9_s139.sh sm8750 >> results/nd/m9_s140_sm8750.out 2>&1 < /dev/null
$E zsh results/nd/run_m9_s133.sh >> results/nd/m9_s133_sm8750.out 2>&1 < /dev/null
