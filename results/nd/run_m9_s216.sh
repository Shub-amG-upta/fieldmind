#!/bin/zsh
# Amendment M9-S216 (reports/nd/m9_cause_prereg.md), SM8650: two llama.cpp NPU servers at once, heat held down, on the pinned
# build (P2, same-day control) and on the newest master 9a278b02b (M2). Llama 3.2 3B, ST-1's prompts (nd_stress_ids.json, token
# ids; 7 distinct of 12), two clients at once (second list rotated by 6), each 25 blocks of 12 calls = 300 calls; every block of
# each client starts only at cpu_max_c <= 50 C (as M9-S211c); servers stay up for the whole arm (one session each).
# Cool start (>= 10 min, <= 35.1 C) before each arm; watchdog stops both servers at >= 95 C. Deletes nothing.
#   nohup caffeinate -dimsu zsh results/nd/run_m9_s216.sh > results/nd/m9_s216_sm8650.out 2>&1 < /dev/null &
set -u
cd "${0:A:h}/../.."
export ANDROID_SERIAL=ab8f6592; SOC=SM8650; COOL_C=35.1; HOLD_C=50.0; WD_C=95.0
OUT=results/nd/m9_s216_sm8650; mkdir -p $OUT; LOG=$OUT/run.log
PY=(env -u PYTHONPATH .venv/bin/python)
MODEL=Llama-3.2-3B-Instruct-Q4_0-pure-embq8.gguf; IDS=reports/data/nd_stress_ids.json
PIN=/data/local/tmp/llm/llama.cpp; MAS=/data/local/tmp/llm/nd_m3/master-9a278b02b
say() { echo "$(date '+%F %T') $*" | tee -a $LOG; }
temp() { "${PY[@]}" -m bench.board temp < /dev/null 2>/dev/null | .venv/bin/python -c 'import json,sys; print(json.load(sys.stdin).get("cpu_max_c"))'; }
cool() { local c; while true; do c=$(temp); [[ $c != None ]] && [ $(( $(date +%s) - $1 )) -ge 600 ] && awk "BEGIN{exit !($c <= $COOL_C)}" && break; sleep 30; done; say "cooled to $c C"; }
say "M9-S216 driver start"
grep -q '^## Amendment M9-S216 ' reports/nd/m9_cause_prereg.md || { say "M9-S216 not in the pre-registration; stop"; exit 1; }
[ "$(shasum -a 256 $IDS | cut -c1-16)" = a3fc2c5309dcc5a5 ] || { say "$IDS differs; stop"; exit 1; }
[[ "$(adb get-state 2>/dev/null)" == device ]] || { say "board not connected; stop"; exit 1; }
soc=$(adb shell getprop ro.soc.model < /dev/null | tr -d '\r'); [[ $soc == $SOC* ]] || { say "board is $soc; stop"; exit 1; }
[[ "$(adb shell sha256sum /data/local/tmp/llm/$MODEL < /dev/null | cut -c1-16)" == 5aa3ece50ab33d09 ]] || { say "model sha differs; stop"; exit 1; }
for pair in "$PIN results/nd/packages/pin-99b95488c.board-sha256.txt 99b95488c" "$MAS results/nd/packages/master-9a278b02b.MANIFEST.sha256 9a278b02b"; do
  read -r P M C <<< "$pair"
  for f in ./bin/llama-server ./lib/libggml-hexagon.so ./lib/libggml-htp-v75.so ./lib/libllama-server-impl.so ./lib/libllama.so ./lib/libggml-base.so; do
    want=$(grep "  $f\$" $M | cut -d' ' -f1)
    [[ "$(adb shell sha256sum $P/${f#./} < /dev/null | tr -d '\r' | cut -d' ' -f1)" == $want ]] || { say "$P/${f#./}: sha256 differs; stop"; exit 1; }
  done
  adb shell "LD_LIBRARY_PATH=$P/lib ADSP_LIBRARY_PATH=$P/lib $P/bin/llama-server --version 2>&1" < /dev/null | grep -q "commit $C" || { say "$P: not commit $C; stop"; exit 1; }
done
while [[ -n "$(adb shell pidof llama-server genie-t2t-run app_process < /dev/null 2>/dev/null | tr -d '\r')" ]]; do say "a model process is running; waiting"; sleep 30; done
.venv/bin/python -c "import json,sys; d=json.load(open(sys.argv[1])); d['requests']=d['requests'][6:]+d['requests'][:6]; json.dump(d,open(sys.argv[2],'w'))" $IDS $OUT/ids_rot6.json
watch() { while true; do c=$(temp); echo "$(date '+%F %T') $c" >> $OUT/$1.temps.txt
    if [[ $c != None ]] && awk "BEGIN{exit !($c >= $WD_C)}"; then say "WATCHDOG: cpu_max_c $c >= $WD_C C, stopping the servers"; touch $OUT/$1.watchdog; adb shell pkill llama-server < /dev/null; fi
    sleep 30; done; }
client() {   # arm k ids url
  local arm=$1 k=$2 ids=$3 url=$4 b c
  for b in $(seq 1 25); do
    [ -e $OUT/$arm.watchdog ] && { say "$arm client $k: watchdog tripped, stop"; return; }
    while true; do c=$(temp); [[ $c != None ]] && awk "BEGIN{exit !($c <= $HOLD_C)}" && break; sleep 15; done
    "${PY[@]}" -m bench.nd_stress run $ids --url $url --session ${arm}_$k --reps $b --skip $(( (b - 1) * 12 )) --out $OUT/${arm}_$k.jsonl --lane npu < /dev/null >> $OUT/${arm}_$k.client.txt 2>&1
  done; }
last=$(( $(date +%s) - 600 ))
for spec in "P2 $PIN" "M2 $MAS"; do
  read -r ARM PKG <<< "$spec"
  [ -s $OUT/$ARM.done ] && { say "$ARM done before, skipped"; continue; }
  cool $last
  "${PY[@]}" -m bench.board start npu $MODEL $PKG < /dev/null > $OUT/$ARM.start1.txt 2>&1
  "${PY[@]}" -m bench.nd_twoproc start $MODEL $PKG < /dev/null > $OUT/$ARM.start2.txt 2>&1
  ok=0; for i in {1..150}; do curl -s -m 2 http://127.0.0.1:8080/health | grep -q ok && curl -s -m 2 http://127.0.0.1:8084/health | grep -q ok && { ok=1; break; }; sleep 2; done
  "${PY[@]}" -m bench.board log npu < /dev/null > $OUT/$ARM.lane1.log 2>&1; "${PY[@]}" -m bench.nd_twoproc log < /dev/null > $OUT/$ARM.lane2.log 2>&1
  l1=$("${PY[@]}" -m bench.nd_s209 lane $OUT/$ARM.lane1.log 29); r1=$?; l2=$("${PY[@]}" -m bench.nd_s209 lane $OUT/$ARM.lane2.log 29); r2=$?
  say "$ARM servers: health $ok; lane1 $l1; lane2 $l2"
  if [[ $ok != 1 || $r1 != 0 || $r2 != 0 ]]; then say "$ARM: second NPU process refused or a server invalid (no reading for $ARM)"; "${PY[@]}" -m bench.board stop < /dev/null > /dev/null 2>&1; echo refused > $OUT/$ARM.done; last=$(date +%s); continue; fi
  say "$ARM start (two servers, two clients, 25 gated blocks of 12 each) cpu_max_c=$(temp)"
  watch $ARM & wp=$!
  client $ARM 1 $IDS http://127.0.0.1:8080 & c1=$!; sleep 5; client $ARM 2 $OUT/ids_rot6.json http://127.0.0.1:8084 & c2=$!
  wait $c1 $c2; kill $wp 2>/dev/null; wait $wp 2>/dev/null
  "${PY[@]}" -m bench.board stop < /dev/null > /dev/null 2>&1; last=$(date +%s); echo done > $OUT/$ARM.done
  for k in 1 2; do "${PY[@]}" -m bench.nd_stress analyse $OUT/${ARM}_$k.jsonl > $OUT/${ARM}_$k.analysis.json 2>&1; done
  say "$ARM end: $(for k in 1 2; do grep -E '"(calls|varying|odd|failed|reading)"' $OUT/${ARM}_$k.analysis.json | tr -d '\n '; echo -n ' | '; done) hottest $(sort -k3 -n $OUT/$ARM.temps.txt 2>/dev/null | tail -1 | awk '{print $3}') C"
done
say "M9-S216 done"
