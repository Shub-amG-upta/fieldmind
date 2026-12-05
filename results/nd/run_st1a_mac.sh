#!/bin/zsh
# ST-1a (Amendment ST-1a + runner notes): ANEMLL Llama 3.2 1B (0.3.4) on the Apple Neural Engine, G's 24 GB Mac. No board.
# Arms in the registered order, >= 10 min idle between arms: A_a (20 x 15, cap 60), L (20 x 45, cap 60, no cooling),
# A2 (20 x 15, cap 200), B (20 x 15, cap 60, every core loaded with `yes`), A_b (20 x 15, cap 60). Resumes: an arm whose
# file already has its full row count is skipped.
#   nohup caffeinate -dimsu zsh results/nd/run_st1a_mac.sh > results/nd/st1a_mac.out 2>&1 < /dev/null &
set -u
cd "${0:A:h}/../.."
V=~/fieldmind-build/venv-coreml313/bin/python
M=~/fieldmind-build/anemll_models/llama32_1b_ctx1024_0.3.4
O=results/nd/st1a_mac; P=$O/prompt_ids.json; LOG=$O/run.log
say() { echo "$(date '+%F %T') $*" | tee -a $LOG; }
grep -q "ST-1a runner notes" reports/nd/m9_cause_prereg.md || { say "ST-1a runner notes not in the pre-registration; stop"; exit 1; }
[ "$(shasum -a 256 $P | cut -d' ' -f1)" = ed19944413419acbc5c1f59f814187cde534a0b15c346e16964d9796d4cdbce1 ] || { say "prompt_ids.json sha256 changed; stop"; exit 1; }
[ "$(shasum -a 256 $M/llama_lm_head_lut6.mlmodelc/weights/weight.bin | cut -d' ' -f1 | cut -c1-16)" = 443f1da2f6ac784d ] || { say "model files changed; stop"; exit 1; }
say "ST-1a driver start"
idle() { say "idle 10 min"; sleep 600; }
first=1
#    arm  reps cap load
for spec in "A_a 15 60 0" "L 45 60 0" "A2 15 200 0" "B 15 60 1" "A_b 15 60 0"; do
  set -- ${=spec}; arm=$1; reps=$2; cap=$3; load=$4; want=$((reps * 20))
  if [ -s $O/$arm.jsonl ] && [ $(wc -l < $O/$arm.jsonl) -ge $want ]; then say "arm $arm done before, skipped"; continue; fi
  [ -s $O/$arm.jsonl ] && { say "arm $arm has a partial file ($(wc -l < $O/$arm.jsonl) rows); stop (no silent rerun)"; exit 1; }
  [ $first -eq 0 ] && idle                       # >= 10 min idle between arms (L itself runs its 900 calls without a break)
  first=0
  pids=()
  if [ $load -eq 1 ]; then for i in $(seq 1 $(sysctl -n hw.ncpu)); do yes > /dev/null & pids+=($!); done; say "arm $arm: CPU load on (${#pids} x yes)"; fi
  say "arm $arm start: reps $reps cap $cap ($want calls)"
  PYTHONPATH=. $V bench/nd_ane_llm.py run $M $P --session $arm --reps $reps --cap $cap --out $O/$arm.jsonl >> $LOG 2>&1; rc=$?
  [ ${#pids} -gt 0 ] && { kill $pids 2>/dev/null; wait $pids 2>/dev/null; say "arm $arm: CPU load off"; }
  say "arm $arm end rc=$rc rows=$(wc -l < $O/$arm.jsonl)"
  [ $rc -eq 0 ] || { say "arm $arm failed; stop"; exit 1; }
done
say "ST-1a done"
