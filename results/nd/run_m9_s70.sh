#!/bin/zsh
# Amendment M9-S70 (#61): llama.cpp 99b95488c on the Apple M5 GPU (Metal), the board's Llama 3.2 3B Q4_0, 20 agent
# prompts x 5 per arm: M_a, M_b. Runs on G's Mac:
#   nohup caffeinate -dimsu zsh results/nd/run_m9_s70.sh > results/nd/m9_s70_mac.out 2>&1 < /dev/null &
# Each arm starts only at the start of an SM8750 cooling gap (Shubham: board runs always win), or when no SM8750 driver
# is running. Pushes nothing, deletes nothing.
set -u
cd "${0:A:h}/../.."
OUT=results/nd/m9_metal_mac; mkdir -p $OUT; LOG=$OUT/m9.log
REQ=reports/data/nd_m9_first20.json
BIN=$HOME/fieldmind-build/llama.cpp/build-host/bin/llama-server
MODEL=$HOME/fieldmind-build/gguf/board/Llama-3.2-3B-Instruct-Q4_0-pure-embq8.gguf
SHA=5aa3ece50ab33d09a7181888a75f8755f924c662dc99626e7f45440adfeadcdb
PORT=8090; URL=http://127.0.0.1:$PORT
PY=(env -u PYTHONPATH .venv/bin/python)
say() { echo "$(date '+%F %T') $*" | tee -a $LOG; }
say "M9-S70 driver start"
grep -q '^## Amendment M9-S70' reports/nd/m9_cause_prereg.md || { say "M9-S70 not in the pre-registration; stop"; exit 1; }
[[ "$($BIN --version 2>&1 | grep -o 'commit [0-9a-f]*')" == "commit 99b95488c" ]] || { say "build is not 99b95488c; stop"; exit 1; }
[[ $(shasum -a 256 $MODEL | cut -d' ' -f1) == $SHA ]] || { say "model sha256 differs; stop"; exit 1; }
gap_open() {   # true when no SM8750 driver runs, or the board is in the first 90 s of a cooling gap
  pgrep -f "run_m9_s[0-9]*\.sh sm8750" > /dev/null || return 0
  [[ -n "$(adb -s 1d9c8f40 shell pidof llama-server nd_litert_runner genie-t2t-run < /dev/null 2>/dev/null | tr -d '\r')" ]] && return 1
  local f=$(ls -t results/nd/*_sm8750/m9.log 2>/dev/null | head -1)
  local w=$(tail -1 $f | sed -nE 's/.* cool cpu_max_c=[0-9.]+ waited=([0-9]+)s$/\1/p')
  [[ -n $w && $w -lt 90 ]]
}
for arm in M_a M_b; do
  [ -s $OUT/$arm.analysis.json ] && { say "arm $arm: already done, skipped (resume)"; continue; }
  until gap_open; do sleep 15; done
  say "arm $arm: gap open; start server"
  $BIN -m $MODEL --port $PORT -c 4096 -np 1 -fit off --cache-ram 0 -ngl 99 -lv 4 > $OUT/$arm.lane.log 2>&1 &
  srv=$!
  for i in {1..120}; do curl -sf $URL/health > /dev/null && break; sleep 1; done
  off=$(grep -o 'offloaded [0-9]*/[0-9]* layers' $OUT/$arm.lane.log | head -1); n=${${off#offloaded }%%/*}; tot=${${off#*/}%% *}
  if [[ -z $off || $n != $tot ]] || ! grep -q MTL0 $OUT/$arm.lane.log; then
    kill $srv; say "arm $arm: not every layer on MTL0 ($off); stop before any counted call"; exit 1
  fi
  "${PY[@]}" -m bench.nd_probs run $REQ --url $URL --lane metal --model ${MODEL:t} --build 99b95488c --session $arm \
      --reps 5 --out $OUT/$arm.jsonl > $OUT/$arm.client.txt 2>&1; rc=$?
  kill $srv; wait $srv 2>/dev/null
  [ $rc -eq 0 ] || { say "arm $arm: client rc=$rc; stop"; exit 1; }
  "${PY[@]}" -m bench.nd_probs analyse $OUT/$arm.jsonl > $OUT/$arm.analysis.json 2>&1
  s=$("${PY[@]}" -m bench.nd_stats one $OUT/$arm.jsonl | .venv/bin/python -c "import json,sys; d=json.load(sys.stdin); print('calls',d['calls'],'odd',d['odd'],'prompts varying',d['prompts_varying'],'failed',d['failed'])")
  sh=$("${PY[@]}" -c "import json; d=json.load(open('$OUT/$arm.analysis.json')); print(list(d.values())[0]['jitter']['share_bit_identical'])" 2>/dev/null)
  say "$arm done: $off; share $sh; $s"
done
say "M9-S70 done"
