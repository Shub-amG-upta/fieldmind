#!/bin/zsh
# #31 (G): every 20 s while an arm runs, log laptop time, the arm's row count (calls done), chip temperatures and both
# CPU policies' min / max / cur clocks. Stops when <stopfile> exists.
# Safety stop (M9-45, S's review 05:16): if cpu_max_c > HEAT_STOP_C (default 98.0), touch <stopfile>.heat and end the
# arm's client (its rows so far are kept).
#   zsh results/nd/clock_temp_sampler.sh <out.tsv> <arm.jsonl> <stopfile>
set -u
cd "${0:A:h}/../.."
export ANDROID_SERIAL=${ANDROID_SERIAL:-1d9c8f40}
OUT=$1; J=$2; STOP=$3; HEAT=${HEAT_STOP_C:-98.0}; C=/sys/devices/system/cpu/cpufreq
PY=(env -u PYTHONPATH .venv/bin/python)
print "t\tcalls\tcpu_max_c\tnpu_max_c\tp0_min\tp0_max\tp0_cur\tp6_min\tp6_max\tp6_cur" > $OUT
while [ ! -e $STOP ]; do
  n=$( [ -s $J ] && wc -l < $J | tr -d ' ' || echo 0)
  tc=$("${PY[@]}" -m bench.board temp 2>/dev/null | "${PY[@]}" -c 'import json,sys; d=json.load(sys.stdin); print(d["cpu_max_c"], d["npu_max_c"], sep="\t")' 2>/dev/null)
  f=$(adb shell "cat $C/policy0/scaling_min_freq $C/policy0/scaling_max_freq $C/policy0/scaling_cur_freq $C/policy6/scaling_min_freq $C/policy6/scaling_max_freq $C/policy6/scaling_cur_freq" < /dev/null 2>/dev/null | tr -d '\r' | tr '\n' '\t')
  print "$(date '+%F %T')\t$n\t${tc:-NA\tNA}\t${f%$'\t'}" >> $OUT
  c=${tc%%$'\t'*}
  if [[ $c != NA && $c != None ]] && awk "BEGIN{exit !($c > $HEAT)}"; then
    touch $STOP.heat; pkill -f "nd_probs run .*${J:t}" ; print "# heat stop: cpu_max_c $c > $HEAT" >> $OUT; break
  fi
  sleep 20
done
