#!/bin/zsh
# SM8650 queue v9 (S, 2026-11-29 14:0x laptop clock; replaces v8, which was only waiting for the 8B file): wait for the 8B laptop copy (from G),
# then v7's S198a step unchanged, then M9-S203v2g (8B agent) and M9-S203v2i (8B agent, balanced games; runs only if g's dev check accepted).
#   nohup caffeinate -dimsu zsh results/nd/queue_s_sm8650_v9.sh > results/nd/queue_s_sm8650_v9.out 2>&1 < /dev/null &
set -u
cd "${0:A:h}/../.."
LOG=results/nd/queue_s_sm8650_v9.log; say() { echo "$(date '+%F %T') q9: $*" | tee -a $LOG; }
EIGHTB_SRC=$HOME/fieldmind-build/gguf/Meta-Llama-3.1-8B-Instruct-Q4_0-pure-embq8.gguf
say "queue v9 start; waiting for $EIGHTB_SRC"
s0=-1; while true; do   # wait until the file exists and its size is stable for 2 min (copy finished)
  if [ -f $EIGHTB_SRC ]; then s=$(stat -f %z $EIGHTB_SRC); [ $s = $s0 ] && break; s0=$s; fi; sleep 120; done
say "8B file present ($s0 B); running v7's S198a step"
evict() {   # name laptop_copy -> delete on the board only if board sha = laptop sha = CANDIDATES
  local n=$1 lap=$2 want bs ls_
  want=$("${PY[@]}" -c "import sys;from bench.board import CANDIDATES as C;print(C.get(sys.argv[1],''))" $n)
  bs=$(adb shell "sha256sum $G/$n 2>/dev/null" < /dev/null | tr -d '\r' | cut -d' ' -f1); ls_=$(shasum -a 256 $lap 2>/dev/null | cut -d' ' -f1)
  [[ -z $bs ]] && { say "$n not on the board; nothing to evict"; return 0; }
  if [[ -n $want && $bs == $want && $ls_ == $want ]]; then adb shell rm $G/$n < /dev/null; say "evicted $n (board = laptop = CANDIDATES ${want:0:16}; laptop copy $lap)"
  else say "not evicted $n (board ${bs:0:16} laptop ${ls_:0:16} cand ${want:0:16})"; fi; }
export ANDROID_SERIAL=ab8f6592; PY=(env -u PYTHONPATH .venv/bin/python); G=/data/local/tmp/llm
idle() { while [[ -n "$(adb shell pidof llama-server genie-t2t-run < /dev/null 2>/dev/null | tr -d '\r')" ]]; do sleep 60; done; }
idle
evict Llama-3.2-3B-Instruct-Q8_0-pure.gguf $HOME/Downloads/Llama-3.2-3B-Instruct-Q8_0-pure.gguf
evict gemma-3-1b-it-qat-F16.gguf $HOME/fieldmind-build/gguf/gemma-3-1b-it-qat-F16.gguf
say "M9-S198a"; WAIT_FOR=none-xyz-s198 EIGHTB_SRC=$EIGHTB_SRC zsh results/nd/run_m9_s198.sh sm8650 > results/nd/m9_s198_sm8650.out 2>&1 < /dev/null; say "M9-S198a rc=$?: $(tail -1 results/nd/m9_s198_sm8650.out)"
idle; say "M9-S203v2g (8B agent)"; S203V2_8B=1 EIGHTB_SRC=$EIGHTB_SRC WAIT_FOR=none-xyz-s203v2 zsh results/nd/run_m9_s203v2.sh sm8650 > results/nd/m9_s203v2_8b_sm8650.out 2>&1 < /dev/null; say "M9-S203v2g rc=$?: $(tail -1 results/nd/m9_s203v2_8b_sm8650/run.log)"
idle; say "M9-S203v2i (8B agent, balanced)"; S203V2_8B=1 S203V2_SET=balanced EIGHTB_SRC=$EIGHTB_SRC WAIT_FOR=none-xyz-s203v2 zsh results/nd/run_m9_s203v2.sh sm8650 > results/nd/m9_s203v2_8b_bal_sm8650.out 2>&1 < /dev/null; say "M9-S203v2i rc=$?: $(tail -1 results/nd/m9_s203v2_8b_bal_sm8650/run.log)"
say "queue v9 done"
