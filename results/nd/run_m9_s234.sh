#!/bin/zsh
# M9-S234 driver: M9-S231's driver (itself M9-S226's) with a fresh output folder; date pinned for Llama combos only (as their old sessions).
# Amendment M9-S226 (reports/nd/m9_cause_prereg.md): weight format vs the NPU race, pinned build 99b95488c, temperature 0.
#   zsh results/nd/run_m9_s226.sh <board: sm8650|sm8750> <model>__<format> [...]
# Each <model>__<format> names a file in FILES below; the file must already be on the board (bench.board start refuses a file
# whose board sha256 differs from bench.board.CANDIDATES). Per combo, two arms on nd_s226_requests.json (80 prompts) x 2 reps:
# N1 (GGML_HEXAGON_NHVX=1) then D (default). Cooling: chip <= COOL_C before every arm (bench/nd_queue.sh), WITHOUT its
# 10-min minimum gap (registered). Resumable: an arm with >= 160 rows is skipped. Deletes and pushes nothing.
set -u
cd "${0:A:h}/../.."
BOARD=$1; shift
case $BOARD in
  sm8650) export ANDROID_SERIAL=ab8f6592 COOL_C=35.1; SOC=SM8650;;
  sm8750) export ANDROID_SERIAL=1d9c8f40 COOL_C=42.0; SOC=SM8750;;
  *) echo "board?"; exit 1;;
esac
export ALLOW_ERRORS=1
DATE_PIN="26 Jul 2024"   # M9-S234: set per combo below (Llama only), as in the old sessions
OLD=(results/nd/m9_s226_$BOARD/qwen05__Q8_0 results/nd/m9_s226_$BOARD/qwen05__Q4_0 results/nd/m9_s231_$BOARD/llama1b__Q4_0 results/nd/m9_s226_$BOARD/qwen05__F16 results/nd/m9_s231_$BOARD/llama1b__F16)   # old sessions compared
unset ND_SAMPLING
OUT=results/nd/m9_s234_$BOARD; mkdir -p $OUT; LOG=$OUT/m9.log
PY=(env -u PYTHONPATH .venv/bin/python)
REQ=reports/data/nd_s226_requests.json; REQSHA=2fd3e514642b1f22
FULL=99b95488c; SHORT=$FULL; PKG=/data/local/tmp/llm/llama.cpp
typeset -A FILES=(
  llama3b__Q4_0 Llama-3.2-3B-Instruct-Q4_0-pure-embq8.gguf  llama3b__Q8_0 Llama-3.2-3B-Instruct-Q8_0-pure.gguf
  llama3b__F16 Llama-3.2-3B-Instruct-F16.gguf
  llama1b__Q4_0 Llama-3.2-1B-Instruct-Q4_0-pure-embq8.gguf  llama1b__Q8_0 Llama-3.2-1B-Instruct-Q8_0-pure.gguf
  llama1b__F16 Llama-3.2-1B-Instruct-F16.gguf
  qwen3__Q4_0 Qwen3-1.7B-Q4_0-pure-embq8.gguf  qwen3__Q8_0 Qwen3-1.7B-Q8_0-pure.gguf  qwen3__F16 Qwen3-1.7B-F16.gguf
  gemma1b__Q4_0 gemma-3-1b-it-qat-Q4_0-pure-embq8.gguf  gemma1b__Q8_0 gemma-3-1b-it-qat-Q8_0-pure.gguf  gemma1b__F16 gemma-3-1b-it-qat-F16.gguf
  qwen05__Q4_0 Qwen2.5-0.5B-Instruct-Q4_0-pure-embq8.gguf  qwen05__Q8_0 Qwen2.5-0.5B-Instruct-Q8_0-pure.gguf
  qwen05__F16 Qwen2.5-0.5B-Instruct-F16.gguf )
typeset -A LAYERS=(llama3b 29 llama1b 17 qwen3 29 gemma1b 27 qwen05 25)
say() { echo "$(date '+%F %T') $*" | tee -a $LOG; }
say "M9-S234 driver start ($BOARD): $*"
grep -q '^## Amendment M9-S234 ' reports/nd/m9_cause_prereg.md || { say "M9-S234 not in the pre-registration; stop"; exit 1; }
[[ "$(shasum -a 256 $REQ | cut -c1-16)" == $REQSHA ]] || { say "request file differs; stop"; exit 1; }
[[ "$(adb get-state 2>/dev/null)" == device ]] || { say "$BOARD not connected; stop"; exit 1; }
soc=$(adb shell getprop ro.soc.model < /dev/null | tr -d '\r'); [[ $soc == $SOC* ]] || { say "board is $soc; stop"; exit 1; }
adb shell "LD_LIBRARY_PATH=$PKG/lib ADSP_LIBRARY_PATH=$PKG/lib $PKG/bin/llama-server --version 2>&1" < /dev/null | grep -q "commit $SHORT" || { say "$PKG: not commit $SHORT; stop"; exit 1; }
temp() { "${PY[@]}" -m bench.board temp 2>/dev/null | "${PY[@]}" -c 'import json,sys; d=json.load(sys.stdin); print(d.get("cpu_max_c"), d.get("npu_max_c"))'; }
for c in "$@"; do
  if [[ $c == llama* ]]; then export ND_DATE_STRING="$DATE_PIN"; else unset ND_DATE_STRING; fi
  m=${c%%__*}; MODEL=${FILES[$c]:-}; L=${LAYERS[$m]:-}
  [[ -n $MODEL && -n $L ]] || { say "$c: unknown combo; stop"; exit 1; }
  D=$OUT/$c; mkdir -p $D
  for spec in "N1 1" "D -"; do
    arm=${spec%% *}; nt=${spec#* }
    [ -s $D/$arm.jsonl ] && [ $(wc -l < $D/$arm.jsonl) -ge 160 ] && { say "$c $arm: done before, skipped"; continue; }
    envs=""; [[ $nt == - ]] || envs="GGML_HEXAGON_NHVX=$nt"
    print "probs $REQ $MODEL npu ${c}_$arm $D/$arm.jsonl $SHORT $PKG" > $D/$arm.jobs
    say "$c $arm env '$envs'"
    ND_LANE_ENV="$envs" REPS=2 LAST_END=$(( $(date +%s) - 600 )) zsh bench/nd_queue.sh $D/$arm.jobs $LOG; rc=$?
    [ $rc -eq 0 ] || { say "$c $arm: queue rc=$rc; stop"; exit 1; }
    t=$(temp); say "$c $arm done: rows $(wc -l < $D/$arm.jsonl | tr -d ' '); lane $("${PY[@]}" -m bench.nd_s209 lane $D/$arm.lane.log $L); chip after $t"
  done
done
"${PY[@]}" -m bench.nd_s234 read $OUT $OLD >> $LOG 2>&1
say "M9-S234 ($BOARD) done"
