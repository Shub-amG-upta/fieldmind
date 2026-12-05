#!/bin/zsh
# Amendment M9-G5d, the SM8750 (8 Elite) twin of M9-G5b (reports/nd/m9_cause_prereg.md; TASKS 11.16): ST-1 on the SM8750 board (v79), Llama 3.2 3B hot, arms back to back with
# NO cooling between them. Llama 3.2 3B (5aa3ece5...), ST-1's 12 long prompts (nd_stress_ids.json, a3fc2c53...). Arms D_a C_a C_b D_b,
# 300 calls each, one server start per arm: D = pinned package (/data/local/tmp/llm/llama.cpp, default 6 HVX threads), C = pin-hmxcap
# with ND_HMX_NHVX=1. Only safety pause: an arm does not start above SAFE_C (90 C, cpu_max_c); any pause is logged. Deletes nothing.
# Resumable (an arm with an analysis file is skipped). Read: python -m bench.nd_g5 read results/nd/m9_g5d_sm8750 29 6
#   nohup caffeinate -dimsu zsh results/nd/run_m9_g5d_sm8750.sh > results/nd/m9_g5d_sm8750.out 2>&1 < /dev/null &
set -u
cd "${0:A:h}/../.."
export ANDROID_SERIAL=1d9c8f40; SAFE_C=90
OUT=results/nd/m9_g5d_sm8750; mkdir -p $OUT; LOG=$OUT/run.log
PY=(env -u PYTHONPATH .venv/bin/python)
IDS=reports/data/nd_stress_ids.json; MODEL=Llama-3.2-3B-Instruct-Q4_0-pure-embq8.gguf; P=/data/local/tmp/llm/nd_m3/pin-hmxcap
say() { echo "$(date '+%F %T') $*" | tee -a $LOG; }
temp() { "${PY[@]}" -m bench.board temp < /dev/null 2>/dev/null | .venv/bin/python -c 'import json,sys; d=json.load(sys.stdin); print(d.get("cpu_max_c"), d.get("npu_max_c"))'; }

say "M9-G5d driver start (sm8750)"
grep -q '^## Amendment M9-G5d' reports/nd/m9_cause_prereg.md || { say "M9-G5d not in the pre-registration; stop"; exit 1; }
[ "$(shasum -a 256 $IDS | cut -c1-16)" = a3fc2c5309dcc5a5 ] || { say "prompt file differs from the registered sha256; stop"; exit 1; }
[[ "$(adb get-state 2>/dev/null)" == device ]] || { say "phone not connected; stop"; exit 1; }
soc=$(adb shell getprop ro.soc.model < /dev/null | tr -d '\r'); [[ $soc == SM8750* ]] || { say "device is $soc; stop"; exit 1; }
fw=$(adb shell getprop ro.build.display.id < /dev/null | tr -d '\r'); say "device $(adb shell getprop ro.product.model < /dev/null | tr -d '\r'), $soc, firmware $fw"
[ "$(adb shell sha256sum /data/local/tmp/llm/$MODEL < /dev/null | cut -c1-13)" = 5aa3ece50ab33 ] || { say "model sha differs; stop"; exit 1; }
adb shell ls $P/bin/llama-server $P/lib/libggml-htp-v79.so < /dev/null > /dev/null 2>&1 || { say "pin-hmxcap (with v79) not on the phone; stop"; exit 1; }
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
"${PY[@]}" -m bench.nd_g5 read $OUT 29 6 > $OUT/reading.json 2>&1
say "M9-G5d done: $(.venv/bin/python -c "import json; r=json.load(open('$OUT/reading.json')); print(r.get('validity'), r.get('default'), r.get('cap'), r.get('reading'))" 2>&1)"
