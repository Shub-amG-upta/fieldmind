#!/bin/zsh
# ST-1 note G7: ST-1 note G6 with Llama 3.1 8B Q4_0 (our recipe): Metal (300 calls) then Mac CPU (96 calls). No board.
#   nohup caffeinate -dimsu zsh results/nd/run_st1g7_mac.sh > results/nd/st1g7_mac.out 2>&1 < /dev/null &
set -u
cd "${0:A:h}/../.."
OUT=results/nd/st1g7_mac; mkdir -p $OUT; LOG=$OUT/st1.log
PY=(env -u PYTHONPATH .venv/bin/python)
IDS=reports/data/nd_stress_ids.json
BIN=$HOME/fieldmind-build/llama.cpp/build-host/bin/llama-server
MODEL=$HOME/fieldmind-build/gguf/Meta-Llama-3.1-8B-Instruct-Q4_0-pure-embq8.gguf
PORT=8095; URL=http://127.0.0.1:$PORT
say() { echo "$(date '+%F %T') $*" | tee -a $LOG; }
say "ST-1 G7 driver start (Mac)"
grep -q 'ST-1 note G7' reports/nd/m9_cause_prereg.md || { say "note G7 not registered; stop"; exit 1; }
[ "$(shasum -a 256 $IDS | cut -c1-16)" = a3fc2c5309dcc5a5 ] && [ "$(shasum -a 256 $MODEL | cut -c1-16)" = cc8f3ba748a7722f ] || { say "ids or model sha differs; stop"; exit 1; }
first=1
for spec in "MT8 99 25" "MC8 0 8"; do
  parts=(${=spec}); arm=$parts[1]; ngl=$parts[2]; reps=$parts[3]
  [ -s $OUT/$arm.analysis.json ] && { say "arm $arm: done before, skipped"; continue; }
  [ $first = 0 ] && sleep 600; first=0
  $BIN -m $MODEL --port $PORT -c 4096 -np 1 -fit off --cache-ram 0 -ngl $ngl -lv 4 > $OUT/$arm.lane.log 2>&1 &
  sp=$!
  ok=0; for i in {1..120}; do curl -s -m 2 $URL/health | grep -q ok && { ok=1; break; }; sleep 2; done
  [ $ok = 1 ] || { say "arm $arm: server not healthy; stop"; kill $sp; exit 1; }
  say "arm $arm start (-ngl $ngl, reps $reps)"
  "${PY[@]}" -m bench.nd_stress run $IDS --url $URL --session $arm --reps $reps --out $OUT/$arm.jsonl --lane $arm --temp-every 1000000 > $OUT/$arm.client.txt 2>&1 < /dev/null; rc=$?
  kill $sp; wait $sp 2>/dev/null
  "${PY[@]}" -m bench.nd_stress analyse $OUT/$arm.jsonl > $OUT/$arm.analysis.json 2>&1
  say "arm $arm end rc=$rc: $(.venv/bin/python -c "import json; d=list(json.load(open('$OUT/$arm.analysis.json')).values())[0]; d.pop('varying_ids',None); print(d)" 2>&1 | cut -c1-300)"
done
say "ST-1 G7 done (Mac)"
