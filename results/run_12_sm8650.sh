#!/bin/zsh
# Task #12 / Amendment A10 (reports/reading_test_prereg.md): the 4-bit yes/no effect with the NPU race present (pinned
# build 99b95488c) and removed (the 100 us wait build f7a381369, already on the board), at the SM8650's DEFAULT HVX threads.
# Llama 3B, TEP, form per_case_ci (A9's grammar). Arms: B0 q4, W q4, W q8, B0 q8. Lanes are started with nd-paper's
# bench.board (it takes a package path); calls with this worktree's bench/reading_test.py.
#   nohup caffeinate -dimsu zsh results/run_12_sm8650.sh > results/echo/run12.out 2>&1 < /dev/null &
set -u
cd "${0:A:h}/.."
export ANDROID_SERIAL=${BOARD_SERIAL:-ab8f6592}
ND=${ND:-/Users/shubhamgupta/Desktop/field-mind/.worktrees/nd-paper}
VPY=$PWD/.venv/bin/python; PY=(env -u PYTHONPATH $VPY)
LOG=results/echo/RUNLOG_12.txt; E=results/echo; TEP=reports/data/reading_requests_tep.json
Q4=Llama-3.2-3B-Instruct-Q4_0-pure-embq8.gguf; Q8=Llama-3.2-3B-Instruct-Q8_0-pure.gguf
WPKG=/data/local/tmp/llm/nd_m3/pin-swait
say() { echo "$(date '+%F %T') $*" | tee -a $LOG; }
temp() { "${PY[@]}" -m bench.board temp < /dev/null 2>/dev/null | $VPY -c 'import json,sys; print(json.load(sys.stdin)["cpu_max_c"])'; }
cool() { local c; while true; do c=$(temp); now=$(date +%s); [[ -n $c && $c != None ]] && [ $((now-$1)) -ge 600 ] && awk "BEGIN{exit !($c <= 35.1)}" && break; sleep 30; done; say "cooled to $c C"; }
say "#12 driver start"
grep -q '^## Amendment A10' reports/reading_test_prereg.md || { say "A10 not in the pre-registration; stop"; exit 1; }
soc=$(adb shell getprop ro.soc.model < /dev/null | tr -d '\r'); [[ $soc == SM8650* ]] || { say "board is $soc; stop"; exit 1; }
last=$(( $(date +%s) - 600 ))
for spec in "B0|$Q4|npu8650d_b0_q4_0|" "W|$Q4|npu8650d_w_q4_0|$WPKG" "W|$Q8|npu8650d_w_q8_0|$WPKG" "B0|$Q8|npu8650d_b0_q8_0|"; do
  parts=("${(@s:|:)spec}"); build=$parts[1]; model=$parts[2]; label=$parts[3]; pkg=$parts[4]
  out=$E/reading_per_case_ci_${label}_tep.jsonl
  n=$( [ -f $out ] && wc -l < $out || echo 0 ); [ $n -ge 1466 ] && { say "$label done before, skipped"; continue; }
  cool $last
  (cd $ND && env -u PYTHONPATH .venv/bin/python -m bench.board stop < /dev/null > /dev/null)
  (cd $ND && env -u PYTHONPATH .venv/bin/python -m bench.board start npu $model $pkg < /dev/null) > $E/lane_12_$label.txt 2>&1 || { say "$label: lane start failed; stop"; exit 1; }
  (cd $ND && env -u PYTHONPATH .venv/bin/python -m bench.board log npu < /dev/null) | grep -i -E "hwinfo|offloaded|HTP0 model buffer|build" | head -6 >> $E/lane_12_$label.txt
  want=$([ $build = W ] && echo f7a381369 || echo 99b95488c)
  grep -q "$want" $E/lane_12_$label.txt || { say "$label: lane log does not show build $want; stop"; exit 1; }
  say "$label start (build $want, $(grep -o 'hwinfo: threads [0-9]*, hvx [0-9]*' $E/lane_12_$label.txt | head -1)), temp $(temp)"
  "${PY[@]}" bench/reading_test.py run per_case $TEP --form per_case_ci --url http://127.0.0.1:8080 --lane npu \
      --model $model --label $label --out $out < /dev/null >> $LOG 2>&1
  last=$(date +%s); say "$label end rc=$?, temp $(temp), rows $(wc -l < $out), failed $(grep -vc '"status": "ok"' $out)"
done
(cd $ND && env -u PYTHONPATH .venv/bin/python -m bench.board stop < /dev/null > /dev/null)
say "#12 driver done (not scored)"
