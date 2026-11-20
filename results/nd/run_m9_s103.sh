#!/bin/zsh
# Amendment M9-S103: M9-S86's heat-vs-session-age design at the plain default: pinned stock build (99b95488c), 6 threads, 3B,
# 300 calls per arm (15 passes x 20 prompts); B back to back, P cooling pause to <= COOL_C before every pass, R restart every 3 passes.
# Order B_a P_a R_a R_b P_b B_b. Date pinned (as M9-S99). Starts after M9-S101g (run_m9_s101.sh). Nothing pushed or deleted.
#   nohup caffeinate -dimsu zsh results/nd/run_m9_s103.sh > results/nd/m9_s103.out 2>&1 < /dev/null &
set -u
cd "${0:A:h}/../.."
export ANDROID_SERIAL=1d9c8f40 COOL_C=36.0 ALLOW_ERRORS=1 ND_DATE_STRING="26 Jul 2024"
OUT=results/nd/m9_heatdef_sm8750; mkdir -p $OUT; LOG=$OUT/m9.log
PY=(env -u PYTHONPATH .venv/bin/python)
REQ=reports/data/nd_m9_first20.json; MODEL=Llama-3.2-3B-Instruct-Q4_0-pure-embq8.gguf
P=/data/local/tmp/llm/llama.cpp; LC=99b95488c
WAIT_FOR="run_m9_s101.sh"
DEADLINE=$(date -j -f '%Y-%m-%d %H:%M:%S' '2026-11-21 12:00:00' +%s)
say() { echo "$(date '+%F %T') $*" | tee -a $LOG; }
say "M9-S103 driver start; waiting for: $WAIT_FOR"
grep -q '^## Amendment M9-S103' reports/nd/m9_cause_prereg.md || { say "M9-S103 not in the pre-registration; stop"; exit 1; }
while pgrep -f "$WAIT_FOR" > /dev/null; do sleep 60; done
[[ "$(adb get-state 2>/dev/null)" == device ]] || { say "SM8750 not connected; stop"; exit 1; }
soc=$(adb shell getprop ro.soc.model < /dev/null | tr -d '\r'); [[ $soc == SM8750* ]] || { say "board is $soc; stop"; exit 1; }
while [[ -n "$(adb shell pidof llama-server test-backend-ops genie-t2t-run < /dev/null 2>/dev/null | tr -d '\r')" ]]; do sleep 30; done
[[ "$(adb shell sha256sum /data/local/tmp/llm/$MODEL < /dev/null | cut -c1-16)" == 5aa3ece50ab33d09 ]] || { say "model sha differs; stop"; exit 1; }
ver=$(adb shell "LD_LIBRARY_PATH=$P/lib ADSP_LIBRARY_PATH=$P/lib $P/bin/llama-server --version 2>&1" < /dev/null | grep -o "commit [0-9a-f]*" | head -1)
[[ $ver == "commit $LC"* ]] || { say "version check failed ($ver); stop"; exit 1; }
say "stock build on the board: $ver; date pinned '$ND_DATE_STRING'"

start() { "${PY[@]}" -m bench.board start npu $MODEL $P > $1 2>&1 && ! grep -q '"ready_after_s": null' $1 || { say "start failed or never healthy ($1); stop"; "${PY[@]}" -m bench.board stop > /dev/null 2>&1; exit 1; }; }
stop_() { "${PY[@]}" -m bench.board stop > /dev/null 2>&1; }
temp() { "${PY[@]}" -m bench.board temp 2>/dev/null | "${PY[@]}" -c 'import json,sys; d=json.load(sys.stdin); print(d.get("cpu_max_c"), d.get("npu_max_c"))'; }
cpuinfo() {   # the server main thread's last CPU and every CPU's current clock (2.8)
  adb shell 'p=$(pidof llama-server); c=$(cut -d" " -f39 /proc/$p/stat 2>/dev/null); f=""; for x in /sys/devices/system/cpu/cpu[0-9]*/cpufreq/scaling_cur_freq; do f="$f $(cat $x)"; done; echo "core=$c freq=$f"' < /dev/null | tr -d '\r'
}
cool_between_arms() {   # the usual rule: >= 10 min since the last arm and cpu_max_c <= COOL_C
  local t0=$1
  while true; do
    local c=$(temp | cut -d' ' -f1)
    say "cool cpu_max_c=$c waited=$(( $(date +%s) - t0 ))s"
    [[ $c != None ]] && [ $(( $(date +%s) - t0 )) -ge 600 ] && awk "BEGIN{exit !($c <= $COOL_C)}" && return
    sleep 30
  done
}

last=$(( $(date +%s) - 600 ))
for arm in B_a P_a R_a R_b P_b B_b; do
  cond=${arm%_*}
  [ -s $OUT/$arm.jsonl ] && [ $(wc -l < $OUT/$arm.jsonl) -ge 300 ] && { say "arm $arm: done before, skipped"; continue; }
  [ -e $OUT/$arm.jsonl ] && mv $OUT/$arm.jsonl $OUT/$arm.partial.$(date +%s).jsonl
  [ $(date +%s) -ge $DEADLINE ] && { say "deadline reached: $arm not run"; break; }
  cool_between_arms $last
  temp > $OUT/$arm.before.txt
  print "pass\ttime\tcpu_c npu_c\tcpu" > $OUT/$arm.passes.tsv
  seg=0; start $OUT/$arm.seg$seg.start.txt
  say "arm $arm start (condition $cond)"
  for k in {0..14}; do
    if [[ $cond == P && $k -gt 0 ]]; then
      while true; do c=$(temp | cut -d' ' -f1); [[ $c != None ]] && awk "BEGIN{exit !($c <= $COOL_C)}" && break; sleep 15; done
    fi
    if [[ $cond == R && $k -gt 0 && $((k % 3)) -eq 0 ]]; then
      "${PY[@]}" -m bench.board log npu > $OUT/$arm.seg$seg.lane.log 2>&1; stop_
      seg=$((seg + 1)); start $OUT/$arm.seg$seg.start.txt
    fi
    print "$k\t$(date '+%T')\t$(temp)\t$(cpuinfo)" >> $OUT/$arm.passes.tsv
    "${PY[@]}" -m bench.nd_probs run $REQ --url http://localhost:8080 --lane npu --model $MODEL --build $LC \
        --session $arm --reps 1 --out $OUT/$arm.pass$k.jsonl > $OUT/$arm.pass$k.client.txt 2>&1 < /dev/null
    "${PY[@]}" -c "
import json, sys
k, seg = int(sys.argv[1]), int(sys.argv[2])
with open('$OUT/$arm.jsonl', 'a') as f:
    for l in open('$OUT/$arm.pass' + str(k) + '.jsonl'):
        if l.strip():
            r = json.loads(l); r['rep'] = k; r['server_start'] = seg
            f.write(json.dumps(r) + '\n')" $k $seg && rm $OUT/$arm.pass$k.jsonl
  done
  print "end\t$(date '+%T')\t$(temp)\t$(cpuinfo)" >> $OUT/$arm.passes.tsv
  "${PY[@]}" -m bench.board log npu > $OUT/$arm.seg$seg.lane.log 2>&1; stop_
  temp > $OUT/$arm.after.txt; last=$(date +%s)
  hw=$(cat $OUT/$arm.seg*.lane.log | grep -o "hwinfo: threads [0-9]*" | sort | uniq -c | tr '\n' ' ')
  bc=$(cat $OUT/$arm.seg*.lane.log | grep -c "$LC")
  s=$("${PY[@]}" -c "
import json, sys; sys.path.insert(0, '.')
from bench.nd_tune import odd_calls
rows = [json.loads(l) for l in open('$OUT/$arm.jsonl')]
seen = {}; keep = []
for r in rows:   # set aside the first 2 calls after every server start
    n = seen.get(r['server_start'], 0); seen[r['server_start']] = n + 1
    if n >= 2: keep.append(r)
o = odd_calls([{}, {}] + keep)   # odd_calls itself sets aside the first 2 rows
e = sum(1 for x in o['odd_calls'] if x['call'] < 100)
nd=sum(r.get('date_string') != '26 Jul 2024' for r in rows)
print('unpinned', nd, 'calls', len(rows), 'scored', o['calls'], 'odd', o['odd'], '(first 100 calls:', e, ', after:', o['odd'] - e, ') failed', sum(r.get('status') != 'ok' for r in rows))")
  say "$arm done: $hw; build $LC in $bc lane-log lines; $s"
done
say "M9-S103 done"
