#!/bin/zsh
# Amendment M9-S198 (S2, reports/nd/m9_cause_prereg.md): M9-G5b's hot back-to-back test with Llama 3.1 8B, on either chip.
# Arms D_a C_a C_b D_b, 300 calls of ST-1's 12 prompts each, one start per arm, no cooling; D = pinned package (default threads),
# C = pin-hmxcap with ND_HMX_NHVX=1. Only safety pause: no arm starts above 90 C. Map check first (one start, not counted): 33/33 layers
# and a nonzero HTP0 buffer, else "not run: 8B does not map". The model is pushed only if missing and only if /data has room
# (EIGHTB_SRC = laptop path); nothing is deleted here (deletions follow Shubham's standing rule and are made by hand, in a run note).
# Read: python -m bench.nd_g5 read <out> 33 <threads>
#   [EIGHTB_SRC=<path>] [WAIT_FOR=<pattern>] nohup caffeinate -dimsu zsh results/nd/run_m9_s198.sh sm8650|sm8750 > results/nd/m9_s198_<chip>.out 2>&1 < /dev/null &
set -u
cd "${0:A:h}/../.."
CHIP=${1:-}
case $CHIP in
  sm8650) export ANDROID_SERIAL=ab8f6592; SOC=SM8650; DEF=4; V=v75; RID=M9-S198a ;;
  sm8750) export ANDROID_SERIAL=1d9c8f40; SOC=SM8750; DEF=6; V=v79; RID=M9-S198b ;;
  *) echo "usage: run_m9_s198.sh sm8650|sm8750"; exit 2 ;;
esac
SAFE_C=90; WAIT_FOR=${WAIT_FOR:-"none-xyz-s198"}; EIGHTB_SRC=${EIGHTB_SRC:-}
OUT=${S198_OUT:-results/nd/m9_s198_$CHIP}; RID=${S198_RID:-$RID}; mkdir -p $OUT; LOG=$OUT/run.log   # S198_OUT / S198_RID: M9-S198c replication (G, 2026-11-29), default unchanged
PY=(env -u PYTHONPATH .venv/bin/python)
IDS=reports/data/nd_stress_ids.json; MODEL=Meta-Llama-3.1-8B-Instruct-Q4_0-pure-embq8.gguf; P=/data/local/tmp/llm/nd_m3/pin-hmxcap; G=/data/local/tmp/llm
say() { echo "$(date '+%F %T') $*" | tee -a $LOG; }
temp() { "${PY[@]}" -m bench.board temp < /dev/null 2>/dev/null | .venv/bin/python -c 'import json,sys; d=json.load(sys.stdin); print(d.get("cpu_max_c"), d.get("npu_max_c"))'; }
say "$RID driver start ($CHIP); waiting for: $WAIT_FOR"
grep -q '^### M9-S198 (S2)' reports/nd/m9_cause_prereg.md || { say "M9-S198 not in the pre-registration; stop"; exit 1; }
while pgrep -f "$WAIT_FOR" > /dev/null; do sleep 60; done
[ "$(shasum -a 256 $IDS | cut -c1-16)" = a3fc2c5309dcc5a5 ] || { say "prompt file differs from the registered sha256; stop"; exit 1; }
[[ "$(adb get-state 2>/dev/null)" == device ]] || { say "board not connected; stop"; exit 1; }
soc=$(adb shell getprop ro.soc.model < /dev/null | tr -d '\r'); [[ $soc == $SOC* ]] || { say "board is $soc; stop"; exit 1; }
while [[ -n "$(adb shell pidof llama-server genie-t2t-run < /dev/null 2>/dev/null | tr -d '\r')" ]]; do say "a model process is running; waiting"; sleep 30; done
WANT=$("${PY[@]}" -c "from bench.board import CANDIDATES as C; print(C['$MODEL'])")
if [[ "$(adb shell "sha256sum $G/$MODEL 2>/dev/null" < /dev/null | tr -d '\r' | cut -d' ' -f1)" != $WANT ]]; then
  [[ -n $EIGHTB_SRC && -s $EIGHTB_SRC && "$(shasum -a 256 $EIGHTB_SRC | cut -d' ' -f1)" == $WANT ]] || { say "not run yet: 8B not on the board and no laptop copy with sha $WANT (EIGHTB_SRC)"; exit 1; }
  need=$(( $(stat -f %z $EIGHTB_SRC) / 1048576 + 600 )); fr=$(adb shell df -k /data < /dev/null | tail -1 | awk '{print int($4/1024)}')
  [ "$fr" -gt "$need" ] || { say "board free ${fr} MB < ${need} MB for the 8B; stop (nothing deleted; free space by hand per the standing rule, with a run note)"; exit 1; }
  adb push $EIGHTB_SRC $G/ < /dev/null | tail -1 >> $LOG
  [[ "$(adb shell sha256sum $G/$MODEL < /dev/null | tr -d '\r' | cut -d' ' -f1)" == $WANT ]] || { say "8B: board sha256 mismatch after push; stop"; exit 1; }
  say "8B pushed and checked on the board"
fi
adb shell ls $P/bin/llama-server $P/lib/libggml-htp-$V.so < /dev/null > /dev/null 2>&1 || { say "pin-hmxcap (with $V) not on the board; stop"; exit 1; }
if [ ! -s $OUT/mapcheck.lane.log ]; then
  "${PY[@]}" -m bench.board start npu $MODEL > $OUT/mapcheck.start.txt 2>&1 < /dev/null; mrc=$?
  "${PY[@]}" -m bench.board log npu > $OUT/mapcheck.lane.log 2>&1 < /dev/null; "${PY[@]}" -m bench.board stop > /dev/null 2>&1
  [ $mrc -eq 0 ] || { say "map check: start failed (rc $mrc); stop"; mv $OUT/mapcheck.lane.log $OUT/mapcheck.failed.log; exit 1; }
fi
off=$(grep -o 'offloaded [0-9]*/[0-9]* layers' $OUT/mapcheck.lane.log | head -1); htp=$(grep -o 'HTP0 model buffer size *= *[0-9.]*' $OUT/mapcheck.lane.log | head -1)
say "map check: $off; $htp"
[[ $off == "offloaded 33/33 layers" ]] && awk "BEGIN{exit !(${htp##*= } > 0)}" || { say "not run: 8B does not map on $V ($off; $htp)"; exit 0; }
fw=$(adb shell getprop ro.build.display.id < /dev/null | tr -d '\r'); say "device $(adb shell getprop ro.product.model < /dev/null | tr -d '\r'), $soc, firmware $fw"
while [[ -n "$(adb shell pidof llama-server genie-t2t-run < /dev/null 2>/dev/null | tr -d '\r')" ]]; do say "a model process is running on the phone; waiting"; sleep 30; done

for spec in "D_a pin" "C_a cap" "C_b cap" "D_b pin"; do
  arm=${spec%% *}; v=${spec#* }
  [ -s $OUT/$arm.analysis.json ] && { say "arm $arm: done before, skipped"; continue; }
  while true; do c=$(temp | cut -d' ' -f1); [[ $c != None ]] && awk "BEGIN{exit !($c <= $SAFE_C)}" && break; say "safety pause: cpu_max_c $c > $SAFE_C"; sleep 30; done
  "${PY[@]}" -m bench.board temp > $OUT/$arm.before.json 2>&1
  envs=""; pkg=""; [[ $v == cap ]] && { envs="ND_HMX_NHVX=1"; pkg=$P; }
  ND_LANE_ENV="$envs" "${PY[@]}" -m bench.board start npu $MODEL ${=pkg} > $OUT/$arm.start.txt 2>&1 < /dev/null || { say "arm $arm: start failed; stop"; exit 1; }
  url=http://127.0.0.1:8080
  ok=0; for i in {1..150}; do curl -s -m 2 $url/health | grep -q ok && { ok=1; break; }; sleep 2; done
  [ $ok = 1 ] || { say "arm $arm: lane not healthy; stop"; "${PY[@]}" -m bench.board stop > /dev/null; exit 1; }
  say "arm $arm start (env '$envs') temps $(temp)"
  "${PY[@]}" -m bench.nd_stress run $IDS --url $url --session $arm --reps 25 --out $OUT/$arm.jsonl --lane npu > $OUT/$arm.client.txt 2>&1 < /dev/null; rc=$?
  "${PY[@]}" -m bench.board log npu > $OUT/$arm.lane.log 2>&1 < /dev/null
  "${PY[@]}" -m bench.board stop > /dev/null 2>&1
  "${PY[@]}" -m bench.board temp > $OUT/$arm.after.json 2>&1
  "${PY[@]}" -m bench.nd_stress analyse $OUT/$arm.jsonl > $OUT/$arm.analysis.json 2>&1
  say "arm $arm end rc=$rc: $(.venv/bin/python -c "import json; d=list(json.load(open('$OUT/$arm.analysis.json')).values())[0]; d.pop('varying_ids',None); print(d)") temps $(temp)"
done
"${PY[@]}" -m bench.nd_g5 read $OUT 33 $DEF > $OUT/reading.json 2>&1
say "$RID done: $(.venv/bin/python -c "import json; r=json.load(open('$OUT/reading.json')); print(r.get('validity'), r.get('default'), r.get('cap'), r.get('reading'))" 2>&1)"
