#!/bin/zsh
# v41r (G, 2026-11-29 16:4x): rerun of v41 per Shubham TASKS 16:1x ("rerun v41 unchanged"); only the log / .out names differ, because v41's are committed (autostash rule). Void DEV moved to dev/DEV.void_1543.jsonl.
# SM8750 queue v41 (S writes, G runs; 2026-11-29 14:0x laptop clock). After M9-S199 (v40, running): evict the F16 1B (board = laptop = CANDIDATES,
# per the standing rule; it needs a laptop copy), then M9-S203v2h (8B agent; the driver pushes the 8B from EIGHTB_SRC, sha-checked) and
# M9-S203v2j (8B agent, balanced games; only if h's dev check accepted). Amendment M9-S203v2g in reports/nd/m9_cause_prereg.md.
#   EIGHTB_SRC=<G's 8B laptop path> F16_SRC=<G's F16 1B laptop path> nohup caffeinate -dimsu zsh results/nd/queue_g_sm8750_v41.sh > results/nd/queue_g_sm8750_v41.out 2>&1 < /dev/null &
set -u
cd "${0:A:h}/../.."
export ANDROID_SERIAL=1d9c8f40
LOG=results/nd/queue_g_sm8750_v41r.log; say() { echo "$(date '+%F %T') g41: $*" | tee -a $LOG; }
PY=(env -u PYTHONPATH .venv/bin/python); G=/data/local/tmp/llm
EIGHTB_SRC=${EIGHTB_SRC:-$HOME/fieldmind-build/gguf/Meta-Llama-3.1-8B-Instruct-Q4_0-pure-embq8.gguf}
F16_SRC=${F16_SRC:-device/models/Llama-3.2-1B-Instruct-F16-from-q4.gguf}
evict() {   # name laptop_copy -> delete on the board only if board sha = laptop sha = CANDIDATES
  local n=$1 lap=$2 want bs ls_
  want=$("${PY[@]}" -c "import sys;from bench.board import CANDIDATES as C;print(C.get(sys.argv[1],''))" $n)
  bs=$(adb shell "sha256sum $G/$n 2>/dev/null" < /dev/null | tr -d '\r' | cut -d' ' -f1); ls_=$(shasum -a 256 $lap 2>/dev/null | cut -d' ' -f1)
  [[ -z $bs ]] && { say "$n not on the board; nothing to evict"; return 0; }
  if [[ -n $want && $bs == $want && $ls_ == $want ]]; then adb shell rm $G/$n < /dev/null; say "evicted $n (board = laptop = CANDIDATES ${want:0:16}; laptop copy $lap)"
  else say "not evicted $n (board ${bs:0:16} laptop ${ls_:0:16} cand ${want:0:16})"; fi; }
idle() { while [[ -n "$(adb shell pidof llama-server genie-t2t-run < /dev/null 2>/dev/null | tr -d '\r')" ]]; do sleep 60; done; }
say "queue v41 start; waiting for M9-S199 (v40)"
sleep 5; while pgrep -f "run_m9_s199_sm8750.sh" > /dev/null || pgrep -f "queue_g_sm8750_v40.sh" > /dev/null; do sleep 60; done
say "M9-S199 ended: $(tail -1 results/nd/m9_s199_sm8750/m9.log 2>/dev/null)"
idle
evict Llama-3.2-1B-Instruct-F16-from-q4.gguf $F16_SRC
idle; say "M9-S203v2h (8B agent)"; S203V2_8B=1 EIGHTB_SRC=$EIGHTB_SRC WAIT_FOR=none-xyz-s203v2 zsh results/nd/run_m9_s203v2.sh sm8750 > results/nd/m9_s203v2_8b_sm8750.r2.out 2>&1 < /dev/null; say "M9-S203v2h rc=$?: $(tail -1 results/nd/m9_s203v2_8b_sm8750/run.log)"
idle; say "M9-S203v2j (8B agent, balanced)"; S203V2_8B=1 S203V2_SET=balanced EIGHTB_SRC=$EIGHTB_SRC WAIT_FOR=none-xyz-s203v2 zsh results/nd/run_m9_s203v2.sh sm8750 > results/nd/m9_s203v2_8b_bal_sm8750.r2.out 2>&1 < /dev/null; say "M9-S203v2j rc=$?: $(tail -1 results/nd/m9_s203v2_8b_bal_sm8750/run.log)"
say "queue v41 done"
