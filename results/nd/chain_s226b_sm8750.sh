#!/bin/zsh
# SM8750 after M9-S227b (S226b run note 9, M9-S231b amendment): [M9-S232 if registered] -> S226b batch 2 gemma1b -> M9-S231b (Llama,
# date pinned) -> S226b qwen3 Q8_0. Pushes S's own copies, sha-checked on the board against bench.board.CANDIDATES; removes only files
# this chain pushed (recognised from rotate.log), after their combos finish and the source copy is sha-checked. Never touches other files.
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
say "chain start (after S227b)"
if [[ -f results/nd/run_m9_s232.sh ]] && grep -q '^## Amendment M9-S232 ' reports/nd/m9_cause_prereg.md; then
  say "M9-S232 registered: running it first"; zsh results/nd/run_m9_s232.sh > results/nd/m9_s232_sm8750.out 2>&1 < /dev/null; say "M9-S232 driver exit $?"
fi
g1() {
  on Qwen2.5-0.5B-Instruct-Q8_0-pure.gguf "$PM/Qwen2.5-0.5B-Instruct-Q8_0-pure.gguf" || return 1
  on Qwen2.5-0.5B-Instruct-F16.gguf "$PB/Qwen2.5-0.5B-Instruct-F16.gguf" || return 1
  on gemma-3-1b-it-qat-Q8_0-pure.gguf "$PM/gemma-3-1b-it-qat-Q8_0-pure.gguf" || return 1
  on gemma-3-1b-it-qat-F16.gguf "$PB/gemma-3-1b-it-qat-F16.gguf" || return 1
  run226 qwen05__Q8_0 qwen05__F16 gemma1b__Q8_0 gemma1b__F16 || return 1
}
g1; off Qwen2.5-0.5B-Instruct-Q8_0-pure.gguf "$PM/Qwen2.5-0.5B-Instruct-Q8_0-pure.gguf"
off Qwen2.5-0.5B-Instruct-F16.gguf "$PB/Qwen2.5-0.5B-Instruct-F16.gguf"
off gemma-3-1b-it-qat-Q8_0-pure.gguf "$PM/gemma-3-1b-it-qat-Q8_0-pure.gguf"
off gemma-3-1b-it-qat-F16.gguf "$PB/gemma-3-1b-it-qat-F16.gguf"
s231b() {
  on Llama-3.2-1B-Instruct-Q8_0-pure.gguf "$S/Llama-3.2-1B-Instruct-Q8_0-pure.gguf" || return 1
  on Llama-3.2-1B-Instruct-F16.gguf "$S/Llama-3.2-1B-Instruct-F16.gguf" || return 1
  run231 llama1b__Q4_0 llama1b__F16 llama1b__Q8_0 || return 1
  off Llama-3.2-1B-Instruct-Q8_0-pure.gguf "$S/Llama-3.2-1B-Instruct-Q8_0-pure.gguf"
  off Llama-3.2-1B-Instruct-F16.gguf "$S/Llama-3.2-1B-Instruct-F16.gguf"
  on Llama-3.2-3B-Instruct-Q8_0-pure.gguf "$PM/Llama-3.2-3B-Instruct-Q8_0-pure.gguf" || return 1
  run231 llama3b__Q4_0 llama3b__Q8_0 || return 1
}
s231b && say "M9-S231b done"
off Llama-3.2-1B-Instruct-Q8_0-pure.gguf "$S/Llama-3.2-1B-Instruct-Q8_0-pure.gguf"
off Llama-3.2-1B-Instruct-F16.gguf "$S/Llama-3.2-1B-Instruct-F16.gguf"
off Llama-3.2-3B-Instruct-Q8_0-pure.gguf "$PM/Llama-3.2-3B-Instruct-Q8_0-pure.gguf"
on Qwen3-1.7B-Q8_0-pure.gguf "$PM/Qwen3-1.7B-Q8_0-pure.gguf" && run226 qwen3__Q8_0
off Qwen3-1.7B-Q8_0-pure.gguf "$PM/Qwen3-1.7B-Q8_0-pure.gguf"
say "chain done"
