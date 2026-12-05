#!/bin/zsh
# RESUME after the SM8750 USB loss of 2 Dec 23:15 (S231b incident note). Same on/off/run functions as chain_s226b_sm8750.sh.
# Order: 1B Q8_0, 3B Q4_0 + Q8_0, then the set-aside 1B F16 D arm (the one that lost the board) last, then S226b qwen3 Q8_0.
# Removes only files this chain pushed (rotate.log), after the source sha check. Never touches other files.
set -u
cd /Users/shubhamgupta/Desktop/field-mind/.worktrees/nd-run18
export ANDROID_SERIAL=1d9c8f40
OUT=results/nd/m9_s226_sm8750; LOG=$OUT/rotate.log; say() { echo "$(date '+%F %T') $*" | tee -a $LOG; }
PY=(env -u PYTHONPATH .venv/bin/python)
want() { "${PY[@]}" -c "from bench import board; print(board.CANDIDATES['$1'])"; }
S=$HOME/fieldmind-build/gguf/s226; PM="/Volumes/NO NAME/fieldmind_models"; PB="/Volumes/NO NAME/s226_backup"
typeset -a PUSHED
on() {   # on <file> <source path>
  local f=$1 p=$2 w=$(want $1)
  if adb shell ls /data/local/tmp/llm/$f < /dev/null > /dev/null 2>&1; then
    grep -q "pushed $f (board sha ok)" $LOG && { PUSHED+=($f); say "$f already on the board, pushed earlier by this chain (rotate.log); removed later"; return; }
    say "$f already on the board; not pushed by this script, not removed later"; return
  fi
  adb push "$p" /data/local/tmp/llm/ < /dev/null > /dev/null || { say "$f: push failed; stop"; return 1; }
  [[ "$(adb shell sha256sum /data/local/tmp/llm/$f < /dev/null | cut -d' ' -f1)" == $w ]] || { say "$f: board sha differs after push; stop"; return 1; }
  PUSHED+=($f); say "pushed $f (board sha ok)"
}
off() {  # off <file> <source path>: only files this chain pushed
  local f=$1 p=$2 w=$(want $1)
  (( ${PUSHED[(Ie)$f]} )) || { say "$f not pushed by this chain; kept"; return; }
  [[ "$(shasum -a 256 "$p" | cut -d' ' -f1)" == $w ]] || { say "source of $f differs; keep it on the board, stop"; return 1; }
  adb shell rm /data/local/tmp/llm/$f < /dev/null && say "removed $f from the board (source $p, sha ok)"
}
run226() { zsh results/nd/run_m9_s226.sh sm8750 "$@" >> results/nd/m9_s226_sm8750.batch2.out 2>&1 || { say "S226 driver stopped (rc $?) on $*"; return 1; }; }
run231() { zsh results/nd/run_m9_s231.sh sm8750 "$@" >> results/nd/m9_s231_sm8750.out 2>&1 || { say "S231 driver stopped (rc $?) on $*"; return 1; }; }
say "resume chain start"
if [[ -f results/nd/run_m9_s232.sh ]] && grep -q '^## Amendment M9-S232 ' reports/nd/m9_cause_prereg.md; then
  say "M9-S232 registered: running it first"; zsh results/nd/run_m9_s232.sh > results/nd/m9_s232_sm8750.out 2>&1 < /dev/null; say "M9-S232 driver exit $?"
fi
L1Q8=Llama-3.2-1B-Instruct-Q8_0-pure.gguf; L1F=Llama-3.2-1B-Instruct-F16.gguf; L3Q8=Llama-3.2-3B-Instruct-Q8_0-pure.gguf
on $L1Q8 "$S/$L1Q8" && run231 llama1b__Q8_0; off $L1Q8 "$S/$L1Q8"
on $L3Q8 "$PM/$L3Q8" && run231 llama3b__Q4_0 llama3b__Q8_0; off $L3Q8 "$PM/$L3Q8"
on $L1F "$S/$L1F" && run231 llama1b__F16; off $L1F "$S/$L1F"
on Qwen3-1.7B-Q8_0-pure.gguf "$PM/Qwen3-1.7B-Q8_0-pure.gguf" && run226 qwen3__Q8_0
off Qwen3-1.7B-Q8_0-pure.gguf "$PM/Qwen3-1.7B-Q8_0-pure.gguf"
say "resume chain done"
