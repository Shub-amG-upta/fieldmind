#!/bin/zsh
# Amendment M9-S230 (reports/nd/m9_cause_prereg.md), SM8650, S: run-to-run change of the default under sustained (hot) use, next to
# M9-S226's quantization share. Pinned 99b95488c, temperature 0, default 4 HVX threads. Per model (Q4_0, the five S226 models): one
# fresh server, nd_s226_requests.json (80 prompts) x 4 reps back to back (320 calls; cool start <= 35.1 C before each model, no cooling
# inside). Files must already be on the board (bench.board start checks sha256 against bench.board.CANDIDATES). Pushes and deletes
# nothing. Waits for M9-S229, M9-S227r and the M9-S228 chain. Part B: S226's Llama Q4_0-vs-reference share with the date pinned.
#   nohup caffeinate -dimsu zsh results/nd/run_m9_s230.sh > results/nd/m9_s230_sm8650.out 2>&1 < /dev/null &
set -u
cd "${0:A:h}/../.."
export ANDROID_SERIAL=ab8f6592 COOL_C=35.1 ALLOW_ERRORS=1; SOC=SM8650
unset ND_SAMPLING; export ND_DATE_STRING="26 Jul 2024"   # date pinned in both parts (M9-S226 did not pin it)
OUT=results/nd/m9_s230_sm8650; mkdir -p $OUT; LOG=$OUT/m9.log
PY=(env -u PYTHONPATH .venv/bin/python)
REQ=reports/data/nd_s226_requests.json; REQSHA=2fd3e514642b1f22
SHORT=99b95488c; PKG=/data/local/tmp/llm/llama.cpp
typeset -A FILES=(llama3b Llama-3.2-3B-Instruct-Q4_0-pure-embq8.gguf qwen3 Qwen3-1.7B-Q4_0-pure-embq8.gguf
  llama1b Llama-3.2-1B-Instruct-Q4_0-pure-embq8.gguf gemma1b gemma-3-1b-it-qat-Q4_0-pure-embq8.gguf qwen05 Qwen2.5-0.5B-Instruct-Q4_0-pure-embq8.gguf)
typeset -A FILESB=(llama1b__Q4_0 Llama-3.2-1B-Instruct-Q4_0-pure-embq8.gguf llama1b__F16 Llama-3.2-1B-Instruct-F16.gguf
  llama3b__Q4_0 Llama-3.2-3B-Instruct-Q4_0-pure-embq8.gguf llama3b__Q8_0 Llama-3.2-3B-Instruct-Q8_0-pure.gguf)
typeset -A LAYERS=(llama3b 29 llama1b 17 qwen3 29 gemma1b 27 qwen05 25)
say() { echo "$(date '+%F %T') $*" | tee -a $LOG; }
say "M9-S230 driver start ($SOC)"
grep -q '^## Amendment M9-S230 ' reports/nd/m9_cause_prereg.md || { say "M9-S230 not in the pre-registration; stop"; exit 1; }
[[ "$(shasum -a 256 $REQ | cut -c1-16)" == $REQSHA ]] || { say "request file differs; stop"; exit 1; }
[[ -z "$(git status --porcelain bench/nd_s230.py bench/nd_s226.py bench/nd_probs.py bench/nd_queue.sh results/nd/run_m9_s230.sh)" ]] || { say "S230 code has uncommitted changes; stop"; exit 1; }
say "code commit $(git log -1 --format=%H -- bench/nd_s230.py results/nd/run_m9_s230.sh)"
say "waiting for M9-S229, M9-S227r and the M9-S228 chain"
while pgrep -f "run_m9_s229.sh|run_m9_s227r.sh|chain_s228.sh|run_m9_s228.sh" > /dev/null; do sleep 120; done
[[ "$(adb get-state 2>/dev/null)" == device ]] || { say "board not connected; stop"; exit 1; }
soc=$(adb shell getprop ro.soc.model < /dev/null | tr -d '\r'); [[ $soc == $SOC* ]] || { say "board is $soc; stop"; exit 1; }
adb shell "LD_LIBRARY_PATH=$PKG/lib ADSP_LIBRARY_PATH=$PKG/lib $PKG/bin/llama-server --version 2>&1" < /dev/null | grep -q "commit $SHORT" || { say "$PKG: not commit $SHORT; stop"; exit 1; }
temp() { "${PY[@]}" -m bench.board temp 2>/dev/null | "${PY[@]}" -c 'import json,sys; d=json.load(sys.stdin); print(d.get("cpu_max_c"), d.get("npu_max_c"))'; }
for m in llama3b qwen3 llama1b gemma1b qwen05; do
  D=$OUT/${m}__Q4_0; mkdir -p $D
  [ -s $D/H.jsonl ] && [ $(wc -l < $D/H.jsonl) -ge 320 ] && { say "$m: done before, skipped"; continue; }
  print "probs $REQ ${FILES[$m]} npu ${m}_H $D/H.jsonl $SHORT $PKG" > $D/H.jobs
  say "$m H (default threads, 4 reps back to back)"
  ND_LANE_ENV="" REPS=4 LAST_END=$(( $(date +%s) - 600 )) zsh bench/nd_queue.sh $D/H.jobs $LOG; rc=$?
  [ $rc -eq 0 ] || { say "$m: queue rc=$rc; stop"; exit 1; }
  say "$m done: rows $(wc -l < $D/H.jsonl | tr -d ' '); lane $("${PY[@]}" -m bench.nd_s209 lane $D/H.lane.log ${LAYERS[$m]}); chip before $(cat $D/H.before.json | tr -d '\n' | cut -c1-80); after $(temp)"
done
# Part B: M9-S226's Llama quantization share re-measured with the date pinned (N1 = one HVX thread, 80 prompts x 2 reps, cool start).
for c in llama1b__Q4_0 llama1b__F16 llama3b__Q4_0 llama3b__Q8_0; do
  D=$OUT/B_$c; mkdir -p $D
  [ -s $D/N1.jsonl ] && [ $(wc -l < $D/N1.jsonl) -ge 160 ] && { say "B $c: done before, skipped"; continue; }
  print "probs $REQ ${FILESB[$c]} npu B_${c}_N1 $D/N1.jsonl $SHORT $PKG" > $D/N1.jobs
  say "B $c N1 (GGML_HEXAGON_NHVX=1)"
  ND_LANE_ENV="GGML_HEXAGON_NHVX=1" REPS=2 LAST_END=$(( $(date +%s) - 600 )) zsh bench/nd_queue.sh $D/N1.jobs $LOG; rc=$?
  [ $rc -eq 0 ] || { say "B $c: queue rc=$rc; stop"; exit 1; }
  say "B $c done: rows $(wc -l < $D/N1.jsonl | tr -d ' '); lane $("${PY[@]}" -m bench.nd_s209 lane $D/N1.lane.log ${LAYERS[${c%%__*}]})"
done
"${PY[@]}" -m bench.nd_s230 read $OUT results/nd/m9_s226_sm8650/reading.json > $OUT/reading.out 2>&1
say "M9-S230 done: $(cat $OUT/reading.out | tr -d '\n' | cut -c1-600)"
