#!/bin/zsh
# Amendment M9-S107: Mac Metal, 3B, the boards' prompt sets (agent A, long L, multi-turn M) x 5, two passes (fresh server each). No board.
#   nohup caffeinate -dimsu zsh results/nd/run_m9_s107_mac.sh > results/nd/m9_s107.out 2>&1 < /dev/null &
set -u
cd "${0:A:h}/../.."
export ND_DATE_STRING="26 Jul 2024"
OUT=results/nd/m9_metal_shapes_mac; mkdir -p $OUT; LOG=$OUT/m9.log
PY=(env -u PYTHONPATH .venv/bin/python)
BIN=$HOME/fieldmind-build/llama.cpp/build-host/bin/llama-server
MODEL=$HOME/fieldmind-build/gguf/board/Llama-3.2-3B-Instruct-Q4_0-pure-embq8.gguf; MN=Llama-3.2-3B-Instruct-Q4_0-pure-embq8.gguf
PORT=8095; URL=http://127.0.0.1:$PORT
say() { echo "$(date '+%F %T') $*" | tee -a $LOG; }
say "M9-S107 driver start (Mac)"
grep -q '^## Amendment M9-S107' reports/nd/m9_cause_prereg.md || { say "M9-S107 not registered; stop"; exit 1; }
[ "$(shasum -a 256 $MODEL | cut -c1-16)" = 5aa3ece50ab33d09 ] || { say "model sha differs; stop"; exit 1; }
for x in "nd_m9_first20 872e3f80e811a8c6" "nd_long27 5613cedb345d8b92" "nd_multiturn20 a64a0f08c74c5250"; do
  [ "$(shasum -a 256 reports/data/${x%% *}.json | cut -c1-16)" = ${x#* } ] || { say "${x%% *} sha differs; stop"; exit 1; }; done
$BIN --version 2>&1 | grep -q 'commit 99b95488c\|99b95488c' || say "host build version line: $($BIN --version 2>&1 | head -2 | tr '\n' ' ')"
for pass in a b; do
  [ $pass = b ] && sleep 600
  $BIN -m $MODEL --port $PORT -c 4096 -np 1 -fit off --cache-ram 0 -ngl 99 -lv 4 > $OUT/$pass.lane.log 2>&1 &
  sp=$!
  ok=0; for i in {1..120}; do curl -s -m 2 $URL/health | grep -q ok && { ok=1; break; }; sleep 2; done
  [ $ok = 1 ] || { say "pass $pass: server not healthy; stop"; kill $sp; exit 1; }
  say "pass $pass start"
  for set in A L M; do
    case $set in A) req=reports/data/nd_m9_first20.json;; L) req=reports/data/nd_long27.json;; M) req=reports/data/nd_multiturn20.json;; esac
    f=$OUT/${pass}_$set
    "${PY[@]}" -m bench.nd_probs run $req --url $URL --lane metal --model $MN --build 99b95488c --session ${pass}_$set --reps 5 \
        --out $f.jsonl > $f.client.txt 2>&1 < /dev/null
    s=$("${PY[@]}" -c "
import json,statistics,sys; sys.path.insert(0,'.')
from bench.nd_tune import record_hash
rows=[json.loads(l) for l in open('$f.jsonl')]
by={}
for r in rows[2:]:
    if r.get('tokens'): by.setdefault(r['id'],set()).add(record_hash(r['tokens']))
lat=[r['latency_ms'] for r in rows if r.get('latency_ms')]
print('calls',len(rows),'varying',sum(len(v)>1 for v in by.values()),'of',len(by),'nulls',sum(any(t.get('logprob') is None for t in (r.get('tokens') or [])) for r in rows),
      'failed',sum(r['status']!='ok' for r in rows),'unpinned',sum(r.get('date_string')!='26 Jul 2024' for r in rows),'median_s',round(statistics.median(lat)/1000,3) if lat else None)")
    say "${pass}_$set done: $s"
  done
  kill $sp; wait $sp 2>/dev/null
done
say "M9-S107 done (Mac)"
