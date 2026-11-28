#!/bin/zsh
# SM8650 queue v7 (S, 2026-11-28; replaces v6, which only waited; Shubham: "the short tasks which take 1-2 hours do them first").
# Order by length, short first: wait for M9-S203 (running) -> M9-S200 (~2.5 h) -> M9-S197c (~2.5 h) -> M9-S194r (~3.5 h; evicts the S200
#        Q4_K_M file first) -> M9-S207 (~3.5 h) -> M9-S202a day 2 (~1.5 h; may start only >= 12 h after day 1, i.e. after ~21:02)
#        -> M9-S203v2 (~7 h) -> M9-S203v2e (~8 h) -> M9-S203v2c (~5 h) -> M9-S198a (only with an 8B laptop copy).
#   nohup caffeinate -dimsu zsh results/nd/queue_s_sm8650_v7.sh > results/nd/queue_s_sm8650_v7.out 2>&1 < /dev/null &
set -u
cd "${0:A:h}/../.."
export ANDROID_SERIAL=ab8f6592
LOG=results/nd/queue_s_sm8650_v7.log; say() { echo "$(date '+%F %T') q7: $*" | tee -a $LOG; }
PY=(env -u PYTHONPATH .venv/bin/python); G=/data/local/tmp/llm; P=results/nd/packages; ROOT=~/nd-m3-build
evict() {   # name laptop_copy -> delete on the board only if board sha = laptop sha = CANDIDATES
  local n=$1 lap=$2 want bs ls_
  want=$("${PY[@]}" -c "import sys;from bench.board import CANDIDATES as C;print(C.get(sys.argv[1],''))" $n)
  bs=$(adb shell "sha256sum $G/$n 2>/dev/null" < /dev/null | tr -d '\r' | cut -d' ' -f1); ls_=$(shasum -a 256 $lap 2>/dev/null | cut -d' ' -f1)
  [[ -z $bs ]] && { say "$n not on the board; nothing to evict"; return 0; }
  if [[ -n $want && $bs == $want && $ls_ == $want ]]; then adb shell rm $G/$n < /dev/null; say "evicted $n (board = laptop = CANDIDATES ${want:0:16}; laptop copy $lap)"
  else say "not evicted $n (board ${bs:0:16} laptop ${ls_:0:16} cand ${want:0:16})"; fi; }
idle() { while [[ -n "$(adb shell pidof llama-server genie-t2t-run < /dev/null 2>/dev/null | tr -d '\r')" ]]; do sleep 60; done; }
say "queue v7 start; waiting for M9-S203 (started by v3)"
sleep 5; while pgrep -f "zsh results/nd/run_m9_s20[3] " > /dev/null || pgrep -f "zsh results/nd/run_m9_s203.sh" > /dev/null; do sleep 60; done
say "M9-S203 driver ended: $(tail -1 results/nd/m9_s203_sm8650/run.log)"
idle
say "M9-S200"; WAIT_FOR=none-xyz-s200 zsh results/nd/run_m9_s200_sm8650.sh > results/nd/m9_s200_sm8650.out 2>&1 < /dev/null; say "M9-S200 rc=$?: $(tail -1 results/nd/m9_s200_sm8650/run.log)"

idle; say "M9-S197c"; WAIT_FOR=none-xyz-s197c zsh results/nd/run_m9_s197c.sh sm8650 > results/nd/m9_s197c_sm8650.out 2>&1 < /dev/null; say "M9-S197c rc=$?: $(tail -1 results/nd/m9_s197c_sm8650/run.log)"
idle; evict Llama-3.2-3B-Instruct-Q4_K_M-from-q4.gguf $HOME/fieldmind-build/gguf/s200/Llama-3.2-3B-Instruct-Q4_K_M-from-q4.gguf
say "M9-S194r"; zsh results/nd/run_m9_s194r_sm8650.sh > results/nd/m9_s194r_sm8650.out 2>&1 < /dev/null; say "M9-S194r rc=$?: $(tail -1 results/nd/m9_s194r_sm8650/m9.log)"

idle; say "M9-S207"; WAIT_FOR=none-xyz-s207 zsh results/nd/run_m9_s207.sh sm8650 > results/nd/m9_s207_sm8650.out 2>&1 < /dev/null; say "M9-S207 rc=$?: $(tail -1 results/nd/m9_s207_sm8650/run.log)"

idle; say "M9-S202a day 2 (driver waits >= 12 h after day 1)"; WAIT_FOR=none-xyz-s202 zsh results/nd/run_m9_s202.sh sm8650 day2 > results/nd/m9_s202_sm8650_day2.out 2>&1 < /dev/null; say "M9-S202a day2 rc=$?: $(tail -1 results/nd/m9_s202_sm8650_day2.out)"

idle; say "M9-S203v2"; WAIT_FOR=none-xyz-s203v2 zsh results/nd/run_m9_s203v2.sh sm8650 > results/nd/m9_s203v2_sm8650.out 2>&1 < /dev/null; say "M9-S203v2 rc=$?: $(tail -1 results/nd/m9_s203v2_sm8650/run.log)"
idle; say "M9-S203v2e (balanced games)"; S203V2_SET=balanced WAIT_FOR=none-xyz-s203v2 zsh results/nd/run_m9_s203v2.sh sm8650 > results/nd/m9_s203v2_bal_sm8650.out 2>&1 < /dev/null; say "M9-S203v2e rc=$?: $(tail -1 results/nd/m9_s203v2_bal_sm8650/run.log)"

idle; say "M9-S203v2c (1B)"; S203V2_1B=1 WAIT_FOR=none-xyz-s203v2 zsh results/nd/run_m9_s203v2.sh sm8650 > results/nd/m9_s203v2_1b_sm8650.out 2>&1 < /dev/null; say "M9-S203v2c rc=$?: $(tail -1 results/nd/m9_s203v2_1b_sm8650/run.log)"

EIGHTB_SRC=${EIGHTB_SRC:-$HOME/fieldmind-build/gguf/Meta-Llama-3.1-8B-Instruct-Q4_0-pure-embq8.gguf}
if [[ -s $EIGHTB_SRC ]]; then
  idle
  evict Llama-3.2-3B-Instruct-Q8_0-pure.gguf $HOME/Downloads/Llama-3.2-3B-Instruct-Q8_0-pure.gguf
  evict gemma-3-1b-it-qat-F16.gguf $HOME/fieldmind-build/gguf/gemma-3-1b-it-qat-F16.gguf
  say "M9-S198a"; WAIT_FOR=none-xyz-s198 EIGHTB_SRC=$EIGHTB_SRC zsh results/nd/run_m9_s198.sh sm8650 > results/nd/m9_s198_sm8650.out 2>&1 < /dev/null; say "M9-S198a rc=$?: $(tail -1 results/nd/m9_s198_sm8650.out)"
else say "M9-S198a skipped: no 8B laptop copy at $EIGHTB_SRC (it runs after this queue once the file is here)"; fi

say "queue v7 done"
