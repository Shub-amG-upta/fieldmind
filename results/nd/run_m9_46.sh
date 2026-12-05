#!/bin/zsh
# Amendment M9-46 (S's spec 2026-11-17 04:14): the length sweep with sources that differ from their first user-content
# tokens, on the SM8750 at the default 6 threads, with the old shared-prefix sources as a twin and a 3-thread control.
# Passes, each on a fresh server: LA (distinct, order A, 6 thr), SA (shared, A, 6), LC (distinct, A, 3 thr: control),
# SB (shared, B, 6), LB (distinct, B, 6). bench.nd_length_sweep as M9-S38 (5 reps, 12 lengths, 6 sources). Pushes
# nothing, deletes nothing. Waits for M9-45 (and the drivers before it).
#   nohup caffeinate -dimsu zsh results/nd/run_m9_46.sh > results/nd/m9_46.out 2>&1 < /dev/null &
set -u
cd "${0:A:h}/../.."
export ANDROID_SERIAL=1d9c8f40; COOL=36.0
OUT=results/nd/m9_lengthdistinct_sm8750; mkdir -p $OUT; LOG=$OUT/run.log
PY=(env -u PYTHONPATH .venv/bin/python); MODEL=Llama-3.2-3B-Instruct-Q4_0-pure-embq8.gguf; URL=http://127.0.0.1:8080
typeset -A SRC=(L reports/data/nd_length_sources_distinct.json S reports/data/nd_length_sources.json)
say() { echo "$(date '+%F %T') $*" | tee -a $LOG; }
temp() { "${PY[@]}" -m bench.board temp < /dev/null 2>/dev/null | .venv/bin/python -c 'import json,sys; print(json.load(sys.stdin)["cpu_max_c"])'; }
cool() { local c; while true; do c=$(temp); now=$(date +%s); [[ -n $c && $c != None ]] && [ $((now-$1)) -ge 600 ] && awk "BEGIN{exit !($c <= $COOL)}" && break; sleep 30; done; say "cooled to $c C"; }
DEADLINE=$(date -j -f '%Y-%m-%d %H:%M:%S' '2026-11-19 18:00:00' +%s)
say "M9-46 driver start; waiting for M9-45 and the drivers before it"
grep -q '^## Amendment M9-46' reports/nd/m9_cause_prereg.md || { say "M9-46 not in the pre-registration; stop"; exit 1; }
while pgrep -f "run_m9_45.sh|run_m9_s53.sh|run_m9_s54.sh" > /dev/null; do sleep 60; done
[[ "$(adb get-state 2>/dev/null)" == device ]] || { say "SM8750 not connected; stop"; exit 1; }
soc=$(adb shell getprop ro.soc.model < /dev/null | tr -d '\r'); [[ $soc == SM8750* ]] || { say "board is $soc; stop"; exit 1; }
while [[ -n "$(adb shell pidof llama-server test-backend-ops < /dev/null 2>/dev/null | tr -d '\r')" ]]; do say "a board process is running; waiting"; sleep 60; done
last=$(( $(date +%s) - 600 ))
for spec in "LA L A 6" "SA S A 6" "LC L A 3" "SB S B 6" "LB L B 6"; do
  pass=${spec%% *}; rest=${spec#* }; set=${rest%% *}; rest=${rest#* }; ord=${rest%% *}; nt=${rest#* }
  out=$OUT/$pass.jsonl; [ -s $out ] && { say "$pass done before, skipped"; continue; }
  [ $(date +%s) -ge $DEADLINE ] && { say "deadline reached: $pass not run"; break; }
  cool $last
  envs=""; [[ $nt == 6 ]] || envs="GGML_HEXAGON_NHVX=$nt"
  ND_LANE_ENV="$envs" "${PY[@]}" -m bench.board start npu $MODEL < /dev/null > $OUT/$pass.start.txt 2>&1 || { say "$pass: start failed; stop"; exit 1; }
  ok=0; for i in {1..150}; do curl -s -m 2 $URL/health | grep -q ok && { ok=1; break; }; sleep 2; done
  [ $ok = 1 ] || { say "$pass: lane not healthy; stop"; "${PY[@]}" -m bench.board stop < /dev/null > /dev/null; exit 1; }
  "${PY[@]}" -m bench.board log npu < /dev/null > $OUT/$pass.lane.log 2>&1
  hw=$(grep -o "hwinfo: threads [0-9]*" $OUT/$pass.lane.log | head -1); off=$(grep -o 'offloaded [0-9/]* layers' $OUT/$pass.lane.log | head -1)
  say "$pass start ($set, order $ord): $hw; $off; temp $(temp)"
  [[ $hw == "hwinfo: threads $nt" ]] || { say "$pass: thread count not $nt; stop"; "${PY[@]}" -m bench.board stop < /dev/null > /dev/null; exit 1; }
  ids=$OUT/ids_$set.json
  if [ ! -s $ids ]; then
    dw=(); [[ $set == L ]] && dw=(--distinct-within 60)
    "${PY[@]}" -m bench.nd_length_sweep prepare ${SRC[$set]} --url $URL --out $ids $dw < /dev/null >> $LOG 2>&1 \
      || { say "$pass: prepare failed (see $LOG); stop"; "${PY[@]}" -m bench.board stop < /dev/null > /dev/null; rm -f $ids; exit 1; }
  fi
  "${PY[@]}" -m bench.nd_length_sweep run $ids --url $URL --session $pass --order $ord --reps 5 --out $out < /dev/null >> $LOG 2>&1
  "${PY[@]}" -m bench.board log npu < /dev/null > $OUT/$pass.lane.log 2>&1
  "${PY[@]}" -m bench.board stop < /dev/null > /dev/null
  last=$(date +%s); say "$pass end: rows $(wc -l < $out), temp $(temp)"
done
"${PY[@]}" -m bench.nd_length_sweep analyse $OUT/LA.jsonl $OUT/LB.jsonl > $OUT/summary_distinct.json 2>&1
"${PY[@]}" -m bench.nd_length_sweep analyse $OUT/SA.jsonl $OUT/SB.jsonl > $OUT/summary_shared.json 2>&1
"${PY[@]}" -m bench.nd_length_sweep analyse $OUT/LC.jsonl > $OUT/summary_control.json 2>&1
"${PY[@]}" -c "
import json, sys; sys.path.insert(0, '.')
from bench.nd_length_sweep import varying_cells
for p in ['LA','LB','SA','SB','LC']:
    try: rows=[json.loads(l) | {'_order': i} for i, l in enumerate(open('$OUT/'+p+'.jsonl')) if l.strip()]
    except FileNotFoundError: continue
    print(p, 'long cells', varying_cells(rows)[p])
" >> $LOG 2>&1
say "M9-46 done: distinct $(.venv/bin/python -c 'import json; print(json.load(open("'$OUT'/summary_distinct.json"))["reading"])' 2>/dev/null); shared $(.venv/bin/python -c 'import json; print(json.load(open("'$OUT'/summary_shared.json"))["reading"])' 2>/dev/null)"
