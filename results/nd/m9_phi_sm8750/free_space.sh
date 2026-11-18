#!/bin/zsh
# Gagan's yes (2026-11-18, recorded in TASKS): after M9-S72 ends, delete Llama-3.2-3B-Instruct-Q8_0-pure.gguf from the
# SM8750 to make room for Phi-3.5-mini (M9-S74). Only that file, only if its sha256 is the CANDIDATES value; the laptop
# copy stays. Nothing else is deleted.
cd "${0:A:h}/../../.."
LOG=results/nd/m9_phi_sm8750/board_space.log; F=/data/local/tmp/llm/Llama-3.2-3B-Instruct-Q8_0-pure.gguf
SHA=d91f61aba2e998c3fbfb46a4cd0710e8ed4c9b9fca2d4290f6dfc80ad0738fc2
say() { echo "$(date '+%F %T') $*" | tee -a $LOG; }
say "waiting for run_m9_s72.sh to end"
while pgrep -f "run_m9_s72.sh" > /dev/null; do sleep 30; done
while [[ -n "$(adb -s 1d9c8f40 shell pidof llama-server < /dev/null 2>/dev/null | tr -d '\r')" ]]; do sleep 30; done
have=$(adb -s 1d9c8f40 shell sha256sum $F < /dev/null 2>/dev/null | awk '{print $1}')
[[ $have == $SHA ]] || { say "sha256 of $F is '$have', not the CANDIDATES value; nothing deleted"; exit 1; }
adb -s 1d9c8f40 shell rm $F < /dev/null && say "deleted $F (sha256 $SHA; laptop copy kept)"
say "board free after: $(adb -s 1d9c8f40 shell df -h /data < /dev/null | tail -1 | awk '{print $4}')"
