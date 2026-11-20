#!/bin/zsh
# Chip temperature every 60 s for the whole SM8650 queue (Shubham 19 Nov 23:10: "add the chip temperature for every run").
# One row per reading (laptop time; the board clock is wrong) to results/nd/temps_sm8650.jsonl, tagged with whichever
# driver is running. Stops when chain_sm8650_l.sh has ended. Read-only on the board (thermal zones); deletes nothing.
set -u
cd "${0:A:h}/../.."
export ANDROID_SERIAL=ab8f6592
OUT=results/nd/temps_sm8650.jsonl
while pgrep -f chain_sm8650_l.sh > /dev/null; do
  job=$(pgrep -fl "run_st1.sh|run_st2a?.sh|run_m9_s9[0-9][_a-z]*\.sh|run_m9_s8[0-9][_a-z]*\.sh|nd_genie|nd_stress" | grep -o "run_[a-z0-9_]*\.sh\|nd_genie run .*--session [A-Za-z0-9_]*\|nd_stress run .*--session [A-Za-z0-9_]*" | sed 's/ .*--session / /' | sort -u | tr '\n' ';')
  t=$(env -u PYTHONPATH .venv/bin/python -m bench.board temp < /dev/null 2>/dev/null)
  .venv/bin/python -c 'import json,sys,datetime; d=json.loads(sys.argv[1] or "{}"); print(json.dumps({"laptop_time": datetime.datetime.now().isoformat(timespec="seconds"), "job": sys.argv[2], "cpu_max_c": d.get("cpu_max_c"), "npu_max_c": d.get("npu_max_c")}))' "$t" "$job" >> $OUT 2>/dev/null
  sleep 60
done
