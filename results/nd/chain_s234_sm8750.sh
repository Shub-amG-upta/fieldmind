#!/bin/zsh
# M9-S234 on the SM8750, after the S231b resume chain. Same on/off functions as chain_s226b_sm8750.sh; removes only files it pushed.
while pgrep -f chain_s231b_resume_sm8750.sh > /dev/null; do sleep 60; done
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
run234() { zsh results/nd/run_m9_s234.sh sm8750 "$@" >> results/nd/m9_s234_sm8750.out 2>&1 || { say "S234 driver stopped (rc $?) on $*"; return 1; }; }
say "S234 chain start"
Q8=Qwen2.5-0.5B-Instruct-Q8_0-pure.gguf; QF=Qwen2.5-0.5B-Instruct-F16.gguf; LF=Llama-3.2-1B-Instruct-F16.gguf
on $Q8 "$PM/$Q8" && on $QF "$PB/$QF" && on $LF "$S/$LF" && run234 qwen05__Q8_0 qwen05__Q4_0 llama1b__Q4_0 qwen05__F16 llama1b__F16
off $Q8 "$PM/$Q8"; off $QF "$PB/$QF"; off $LF "$S/$LF"
say "S234 chain done"
