#!/bin/zsh
# Amendment M9-S200 (reports/nd/m9_cause_prereg.md): what users download, and a K-quant, on the SM8650 (v75, 4 threads).
# File a: the community Llama-3.2-3B-Instruct-Q4_0.gguf (bartowski, 1,921,909,280 B) already on the board in /data/local/tmp/geniex/models;
#   reached through a symlink /data/local/tmp/llm/Llama-3.2-3B-Instruct-Q4_0-bartowski.gguf (nothing copied, nothing deleted).
# File b: Llama-3.2-3B-Instruct-Q4_K_M-from-q4.gguf (results/nd/build_q4km_s200.sh), pushed only if /data has room.
# Both must be in bench.board.CANDIDATES with the sha256 the board reports, else the driver stops before any call.
# Per file: M9-G5b's arms D_a C_a C_b D_b (300 ST-1 calls each, one start per arm, no cooling, 90 C pause); D = pinned package,
# C = pin-hmxcap with ND_HMX_NHVX=1. Offload and tensor types recorded; not all layers on the NPU is reported, not a stop.
# Read: python -m bench.nd_g5 read results/nd/m9_s200_sm8650/<a|b> 29
#   nohup caffeinate -dimsu zsh results/nd/run_m9_s200_sm8650.sh > results/nd/m9_s200_sm8650.out 2>&1 < /dev/null &
set -u
cd "${0:A:h}/../.."
export ANDROID_SERIAL=ab8f6592; SAFE_C=90; WAIT_FOR=${WAIT_FOR:-"zsh results/nd/run_m9_s19[7]"}
ROOT=results/nd/m9_s200_sm8650; mkdir -p $ROOT; LOG=$ROOT/run.log
PY=(env -u PYTHONPATH .venv/bin/python); IDS=reports/data/nd_stress_ids.json; P=/data/local/tmp/llm/nd_m3/pin-hmxcap; G=/data/local/tmp/llm
FA=Llama-3.2-3B-Instruct-Q4_0-bartowski.gguf; FA_REAL=/data/local/tmp/geniex/models/Llama-3.2-3B-Instruct-Q4_0.gguf
FB=Llama-3.2-3B-Instruct-Q4_K_M-from-q4.gguf; FB_SRC=$HOME/fieldmind-build/gguf/s200/$FB
say() { echo "$(date '+%F %T') $*" | tee -a $LOG; }
temp() { "${PY[@]}" -m bench.board temp < /dev/null 2>/dev/null | .venv/bin/python -c 'import json,sys; d=json.load(sys.stdin); print(d.get("cpu_max_c"), d.get("npu_max_c"))'; }
want_sha() { "${PY[@]}" -c "import sys; from bench.board import CANDIDATES as C; print(C.get(sys.argv[1], ''))" $1; }
board_sha() { adb shell "sha256sum $G/$1 2>/dev/null" < /dev/null | tr -d '\r' | cut -d' ' -f1; }
say "M9-S200 driver start; waiting for: $WAIT_FOR"
grep -q '^### M9-S200 (S3 + K-quant)' reports/nd/m9_cause_prereg.md || { say "M9-S200 not in the pre-registration; stop"; exit 1; }
[ "$(shasum -a 256 $IDS | cut -c1-16)" = a3fc2c5309dcc5a5 ] || { say "prompt file differs; stop"; exit 1; }
while pgrep -f "$WAIT_FOR" > /dev/null; do sleep 60; done
[[ "$(adb get-state 2>/dev/null)" == device ]] || { say "board not connected; stop"; exit 1; }
soc=$(adb shell getprop ro.soc.model < /dev/null | tr -d '\r'); [[ $soc == SM8650* ]] || { say "board is $soc; stop"; exit 1; }
while [[ -n "$(adb shell pidof llama-server genie-t2t-run < /dev/null 2>/dev/null | tr -d '\r')" ]]; do say "a model process is running; waiting"; sleep 30; done
# file a: symlink, then sha must equal the CANDIDATES entry
adb shell "[ -e $G/$FA ] || ln -s $FA_REAL $G/$FA" < /dev/null
sa=$(board_sha $FA); wa=$(want_sha $FA); say "file a: board sha256 $sa; CANDIDATES ${wa:-(none)}"
[[ -n $wa && $sa == $wa ]] || { say "file a not in CANDIDATES with this sha; stop before any call (S adds it with a run note)"; exit 1; }
# file b: push if missing and there is room
wb=$(want_sha $FB); [[ -n $wb ]] || { say "file b not in CANDIDATES; stop before any call"; exit 1; }
if [[ "$(board_sha $FB)" != $wb ]]; then
  [[ -s $FB_SRC && "$(shasum -a 256 $FB_SRC | cut -d' ' -f1)" == $wb ]] || { say "file b: no laptop copy with sha $wb; stop"; exit 1; }
  need=$(( $(stat -f %z $FB_SRC) / 1048576 + 600 )); fr=$(adb shell df -k /data < /dev/null | tail -1 | awk '{print int($4/1024)}')
  [ "$fr" -gt "$need" ] || { say "board free ${fr} MB < ${need} MB for file b; stop (nothing deleted; free space by hand per the standing rule, with a run note)"; exit 1; }
  adb push $FB_SRC $G/ < /dev/null | tail -1 >> $LOG
  [[ "$(board_sha $FB)" == $wb ]] || { say "file b: board sha256 mismatch after push; stop"; exit 1; }
fi
say "file b on the board, sha256 equal"
adb shell ls $P/bin/llama-server $P/lib/libggml-htp-v75.so < /dev/null > /dev/null 2>&1 || { say "pin-hmxcap (v75) not on the board; stop"; exit 1; }
for tag in a b; do
  MODEL=$([[ $tag == a ]] && echo $FA || echo $FB); OUT=$ROOT/$tag; mkdir -p $OUT
  say "file $tag: $MODEL"
  for spec in "D_a pin" "C_a cap" "C_b cap" "D_b pin"; do
    arm=${spec%% *}; v=${spec#* }
    [ -s $OUT/$arm.analysis.json ] && { say "$tag/$arm: done before, skipped"; continue; }
    while true; do c=$(temp | cut -d' ' -f1); [[ $c != None ]] && awk "BEGIN{exit !($c <= $SAFE_C)}" && break; say "safety pause: cpu_max_c $c > $SAFE_C"; sleep 30; done
    "${PY[@]}" -m bench.board temp > $OUT/$arm.before.json 2>&1
    envs=""; pkg=""; [[ $v == cap ]] && { envs="ND_HMX_NHVX=1"; pkg=$P; }
    ND_LANE_ENV="$envs" "${PY[@]}" -m bench.board start npu $MODEL ${=pkg} > $OUT/$arm.start.txt 2>&1 < /dev/null || { say "$tag/$arm: start failed; stop"; exit 1; }
    url=http://127.0.0.1:8080; ok=0; for i in {1..150}; do curl -s -m 2 $url/health | grep -q ok && { ok=1; break; }; sleep 2; done
    [ $ok = 1 ] || { say "$tag/$arm: lane not healthy; stop"; "${PY[@]}" -m bench.board stop > /dev/null; exit 1; }
    say "$tag/$arm start (env '$envs') temps $(temp)"
    "${PY[@]}" -m bench.nd_stress run $IDS --url $url --session $arm --reps 25 --out $OUT/$arm.jsonl --lane npu > $OUT/$arm.client.txt 2>&1 < /dev/null; rc=$?
    "${PY[@]}" -m bench.board log npu > $OUT/$arm.lane.log 2>&1 < /dev/null
    "${PY[@]}" -m bench.board stop > /dev/null 2>&1
    "${PY[@]}" -m bench.board temp > $OUT/$arm.after.json 2>&1
    "${PY[@]}" -m bench.nd_stress analyse $OUT/$arm.jsonl > $OUT/$arm.analysis.json 2>&1
    say "$tag/$arm end rc=$rc: $(grep -o 'offloaded [0-9]*/[0-9]* layers' $OUT/$arm.lane.log | head -1); temps $(temp)"
  done
  "${PY[@]}" -m bench.nd_g5 read $OUT 29 > $OUT/reading.json 2>&1
  say "file $tag reading: $(grep '"reading"' $OUT/reading.json | tail -1)"
done
say "M9-S200 done"
