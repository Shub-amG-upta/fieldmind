#!/bin/zsh
# M9-S226b batch 2 on the SM8750 (run note 8), then M9-S227b. Pushes S's own copies in three groups that fit the board's free
# space; each push is sha-checked on the board against bench.board.CANDIDATES; after a group's combos are done, removes only
# the files this script pushed (source sha-checked first). Never touches other files.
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
off() {  # off <file> <source path>: only files this script pushed
  local f=$1 p=$2 w=$(want $1)
  (( ${PUSHED[(Ie)$f]} )) || { say "$f not pushed by this script; kept"; return; }
  [[ "$(shasum -a 256 "$p" | cut -d' ' -f1)" == $w ]] || { say "source of $f differs; keep it on the board, stop"; return 1; }
  adb shell rm /data/local/tmp/llm/$f < /dev/null && say "removed $f from the board (source $p, sha ok)"
}
run() { zsh results/nd/run_m9_s226.sh sm8750 "$@" >> results/nd/m9_s226_sm8750.batch2.out 2>&1 || { say "driver stopped (rc $?) on $*; batch 2 ends here, S227b next"; return 1; }; }
say "chain start: S226b batch 2, then S227b"
batch2() {
on Qwen2.5-0.5B-Instruct-Q8_0-pure.gguf "$PM/Qwen2.5-0.5B-Instruct-Q8_0-pure.gguf" || return 1
on Qwen2.5-0.5B-Instruct-F16.gguf "$PB/Qwen2.5-0.5B-Instruct-F16.gguf" || return 1
on gemma-3-1b-it-qat-Q8_0-pure.gguf "$PM/gemma-3-1b-it-qat-Q8_0-pure.gguf" || return 1
on gemma-3-1b-it-qat-F16.gguf "$PB/gemma-3-1b-it-qat-F16.gguf" || return 1
run qwen05__Q8_0 qwen05__F16 gemma1b__Q8_0 gemma1b__F16 || return 1
off Qwen2.5-0.5B-Instruct-Q8_0-pure.gguf "$PM/Qwen2.5-0.5B-Instruct-Q8_0-pure.gguf" || return 1
off Qwen2.5-0.5B-Instruct-F16.gguf "$PB/Qwen2.5-0.5B-Instruct-F16.gguf" || return 1
off gemma-3-1b-it-qat-Q8_0-pure.gguf "$PM/gemma-3-1b-it-qat-Q8_0-pure.gguf" || return 1
off gemma-3-1b-it-qat-F16.gguf "$PB/gemma-3-1b-it-qat-F16.gguf" || return 1
on Qwen3-1.7B-Q8_0-pure.gguf "$PM/Qwen3-1.7B-Q8_0-pure.gguf" || return 1
on Llama-3.2-1B-Instruct-Q8_0-pure.gguf "$S/Llama-3.2-1B-Instruct-Q8_0-pure.gguf" || return 1
on Llama-3.2-1B-Instruct-F16.gguf "$S/Llama-3.2-1B-Instruct-F16.gguf" || return 1
run qwen3__Q8_0 llama1b__Q8_0 llama1b__F16 || return 1
off Qwen3-1.7B-Q8_0-pure.gguf "$PM/Qwen3-1.7B-Q8_0-pure.gguf" || return 1
off Llama-3.2-1B-Instruct-Q8_0-pure.gguf "$S/Llama-3.2-1B-Instruct-Q8_0-pure.gguf" || return 1
off Llama-3.2-1B-Instruct-F16.gguf "$S/Llama-3.2-1B-Instruct-F16.gguf" || return 1
on Llama-3.2-3B-Instruct-Q8_0-pure.gguf "$PM/Llama-3.2-3B-Instruct-Q8_0-pure.gguf" || return 1
run llama3b__Q8_0 || return 1
off Llama-3.2-3B-Instruct-Q8_0-pure.gguf "$PM/Llama-3.2-3B-Instruct-Q8_0-pure.gguf" || return 1
}
batch2 && say "S226b batch 2 done"
[[ -s results/nd/m9_s227b_sm8750/R_b.summary.json ]] && { say "S227b already done"; exit 0; }
say "starting S227b"
zsh results/nd/run_m9_s227b.sh > results/nd/m9_s227b_sm8750.out 2>&1 < /dev/null
say "S227b driver exit $?"
