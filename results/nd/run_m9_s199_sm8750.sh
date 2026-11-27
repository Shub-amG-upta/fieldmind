#!/bin/zsh
# Amendment M9-S199 (= M9-S194 on the 8 Elite, reports/nd/m9_cause_prereg.md). SM8750 1d9c8f40, pin-hmxcap v79 29fde96d6
# (fix = ND_HMX_NHVX=1), default 6 threads, hot gate 74.5 C, cool gate 42.0 C, Llama 3.2 1B Q4_0 (e98128a5...) and F16 made from it (17fc197b...), ST-1's 12 prompts x 10 per arm.
# Waits for WAIT_FOR (default: G's queue v33 / M9-S196). F16 file: F16_SRC (G remakes it with the pinned host llama-quantize; sha must equal). Pushes the F16 file only if the board lacks it (free-space check, deletes nothing), sha-checks it,
# runs the map check (one F16 start, not counted), then 12 arms, each after the cool gate (>= 10 min and cpu_max_c <= 42.0 C).
# Runner and scorer: bench/nd_s194.py.
#   F16_SRC=<path> Q4_SRC=<path> nohup caffeinate -dimsu zsh results/nd/run_m9_s199_sm8750.sh > results/nd/m9_s199_sm8750.out 2>&1 < /dev/null &
set -u
cd "${0:A:h}/../.."
export ANDROID_SERIAL=1d9c8f40 COOL_C=42.0; CHIP=sm8750
OUT=results/nd/m9_s199_sm8750; mkdir -p $OUT; LOG=$OUT/m9.log
PY=(env -u PYTHONPATH .venv/bin/python)
CAP=/data/local/tmp/llm/nd_m3/pin-hmxcap; G=/data/local/tmp/llm
F16=Llama-3.2-1B-Instruct-F16-from-q4.gguf; Q4=Llama-3.2-1B-Instruct-Q4_0-pure-embq8.gguf
F16_SRC=${F16_SRC:-}; Q4_SRC=${Q4_SRC:-}
say() { echo "$(date '+%F %T') $*" | tee -a $LOG; }
WAIT_FOR=${WAIT_FOR:-queue_g_sm8750_v33}; say "M9-S199 driver start; waiting for: $WAIT_FOR"
grep -q '^### M9-S199 (S5)' reports/nd/m9_cause_prereg.md || { say "M9-S199 not in the pre-registration; stop"; exit 1; }
while pgrep -f "$WAIT_FOR" > /dev/null; do sleep 60; done
[[ "$(adb get-state 2>/dev/null)" == device ]] || { say "SM8750 not connected; stop"; exit 1; }
soc=$(adb shell getprop ro.soc.model < /dev/null | tr -d '\r'); [[ $soc == SM8750* ]] || { say "board is $soc; stop"; exit 1; }
while [[ -n "$(adb shell pidof llama-server test-backend-ops genie-t2t-run < /dev/null 2>/dev/null | tr -d '\r')" ]]; do say "a board process is running; waiting"; sleep 60; done
[ "$(adb shell sha256sum $CAP/lib/libggml-hexagon.so < /dev/null | cut -c1-16)" = fec6e353f829c62f ] || { say "pin-hmxcap libggml-hexagon differs or missing; stop"; exit 1; }
want_sha() { "${PY[@]}" -c "import sys; from bench.board import CANDIDATES as C; print(C[sys.argv[1]])" $1; }
ensure() {   # $1 file, $2 laptop source (or empty): board copy with the registered sha256; push if missing; never delete
  local n=$1 src=$2 s fr need; s=$(want_sha $n) || { say "$n not in bench.board.CANDIDATES; stop"; return 1; }
  [[ "$(adb shell "sha256sum $G/$n 2>/dev/null" < /dev/null | tr -d '\r' | cut -d' ' -f1)" == $s ]] && { say "$n on the board, sha256 equal"; return 0; }
  [[ -n $src && -s $src && "$(shasum -a 256 $src | cut -d' ' -f1)" == $s ]] || { say "$n: no laptop copy with sha256 $s; stop"; return 1; }
  need=$(( $(stat -f %z $src) / 1048576 + 600 )); fr=$(adb shell df -k /data < /dev/null | tail -1 | awk '{print int($4/1024)}')
  [ "$fr" -gt "$need" ] || { say "board free ${fr} MB < ${need} MB for $n; stop (nothing deleted)"; return 1; }
  adb push $src $G/ < /dev/null | tail -1 >> $LOG
  [[ "$(adb shell sha256sum $G/$n < /dev/null | tr -d '\r' | cut -d' ' -f1)" == $s ]] || { say "$n: board sha256 mismatch after push; stop"; return 1; }
  say "$n pushed and checked on the board (sha256 equal)"
}
ensure $Q4 "$Q4_SRC" || exit 1
ensure $F16 $F16_SRC || exit 1
temp() { "${PY[@]}" -m bench.board temp < /dev/null 2>/dev/null | "${PY[@]}" -c 'import json,sys; print(json.load(sys.stdin).get("cpu_max_c"))'; }

# map check (not counted): one F16 start on pin-hmxcap at the default; all 17 layers offloaded with a nonzero HTP0 buffer
if ! grep -q '"maps": true' $OUT/mapcheck.json 2>/dev/null; then
  "${PY[@]}" - "$CAP" "$F16" > $OUT/mapcheck.json 2>&1 <<'PYEOF'
import json, sys
from bench.nd_s185_run import BoardOps
from bench.nd_s194 import lane_ok
ops = BoardOps(sys.argv[1]); out = {"maps": False}
try:
    ops.start(sys.argv[2], [])
    log = ops.log(); out["maps"] = lane_ok(log, threads=6)
    open("results/nd/m9_s199_sm8750/mapcheck.lane.log", "w").write(log)
except Exception as e:
    out["error"] = f"{type(e).__name__}: {e}"[:300]
finally:
    ops.stop()
print(json.dumps(out))
PYEOF
fi
grep -q '"error"' $OUT/mapcheck.json && { say "map check start failed ($(tail -1 $OUT/mapcheck.json)); stop"; exit 1; }
grep -q '"maps": true' $OUT/mapcheck.json || { say "not run: F16 1B does not map on v79 ($(tail -1 $OUT/mapcheck.json))"; exit 0; }
say "map check: F16 1B maps (17/17 layers, HTP0 buffer nonzero)"

last=$(( $(date +%s) - 600 ))
for arm in C4_a Ch_a D4c_a Dhc_a D4h_a Dhh_a Dhh_b D4h_b Dhc_b D4c_b Ch_b C4_b; do
  [ -e $OUT/$arm.done ] && { say "arm $arm: done before, skipped"; continue; }
  while true; do c=$(temp); [[ -n $c && $c != None ]] && [ $(( $(date +%s) - last )) -ge 600 ] && awk "BEGIN{exit !($c <= $COOL_C)}" && break; sleep 30; done
  say "arm $arm start: gate cpu_max_c=$c"
  "${PY[@]}" -m bench.nd_s194 run $arm $OUT $CAP --gate-c $c --chip $CHIP > $OUT/$arm.client.txt 2>&1 < /dev/null; rc=$?
  last=$(date +%s)
  say "arm $arm end rc=$rc: $(tail -1 $OUT/$arm.client.txt | cut -c1-300); cpu_max_c=$(temp)"
  [ $rc -eq 0 ] || { say "arm $arm failed; stop"; exit 1; }
done
"${PY[@]}" -m bench.nd_s194 read $OUT --chip $CHIP > $OUT/reading.json 2>&1
say "M9-S199 done: $(grep '"reading"' $OUT/reading.json | tail -1)"
