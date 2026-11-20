#!/bin/zsh
# Amendment ST-1 (TASKS 8.1-8.3, stress across engines): long prompts (1,400 / 2,500 tokens) in a long session, one
# server start per arm. SM8750 copy (G): D (pinned, default 6 HVX threads, 300 calls), C (pin-hmxcap, HMX-only cap 1,
# 300), T (pinned, 3 HVX threads, 300), CPU (pinned, 96), GPU (pinned OpenCL, 96). Genie 1B and LiteRT CPU: follow-up.
# Cooling rule as every run (>= 10 min and cpu_max_c <= COOL_C). The prompts are saved token ids (date fixed by
# construction). Deletes nothing; an arm with an analysis file is skipped (resume).
#   nohup caffeinate -dimsu zsh results/nd/run_st1_sm8750.sh > results/nd/st1_sm8750.out 2>&1 < /dev/null &
set -u
cd "${0:A:h}/../.."
CHIP=${1:-sm8750}
case $CHIP in
  sm8750) export ANDROID_SERIAL=1d9c8f40 COOL_C=36.0; DEF=6; V=v79 ;;   # G: SM8750 copy (ST-1 note G1)
  *) echo "usage: run_st1_sm8750.sh sm8750"; exit 2 ;;
esac
OUT=results/nd/st1_$CHIP; mkdir -p $OUT; LOG=$OUT/st1.log
PY=(env -u PYTHONPATH .venv/bin/python)
IDS=reports/data/nd_stress_ids.json; GREQ=reports/data/nd_stress_genie.json
MODEL=Llama-3.2-3B-Instruct-Q4_0-pure-embq8.gguf; P=/data/local/tmp/llm/nd_m3/pin-hmxcap
DEADLINE=$(date -j -f '%Y-%m-%d %H:%M:%S' '2026-11-20 14:00:00' +%s)
say() { echo "$(date '+%F %T') $*" | tee -a $LOG; }
temp() { "${PY[@]}" -m bench.board temp < /dev/null 2>/dev/null | .venv/bin/python -c 'import json,sys; print(json.load(sys.stdin).get("cpu_max_c"))'; }
cool() { local c; while true; do c=$(temp); [[ $c != None ]] && [ $(( $(date +%s) - $1 )) -ge 600 ] && awk "BEGIN{exit !($c <= $COOL_C)}" && break; sleep 30; done; say "cooled to $c C"; }

say "ST-1 driver start ($CHIP)"
grep -q '^## Amendment ST-1' reports/nd/m9_cause_prereg.md || { say "ST-1 not in the pre-registration; stop"; exit 1; }
[ "$(shasum -a 256 $IDS | cut -c1-16)" = a3fc2c5309dcc5a5 ] && [ "$(shasum -a 256 $GREQ | cut -c1-16)" = a8297448c8e91335 ] || { say "prompt files differ from the registered sha256; stop"; exit 1; }
while pgrep -f "run_m9_s95.sh|chain_s95.sh" > /dev/null; do sleep 60; done   # G: after M9-S95
[[ "$(adb get-state 2>/dev/null)" == device ]] || { say "$CHIP not connected; stop"; exit 1; }
soc=$(adb shell getprop ro.soc.model < /dev/null | tr -d '\r'); [[ $soc == ${(U)CHIP}* ]] || { say "board is $soc; stop"; exit 1; }
while [[ -n "$(adb shell pidof llama-server genie-t2t-run < /dev/null 2>/dev/null | tr -d '\r')" ]]; do sleep 30; done
adb shell ls $P/bin/llama-server < /dev/null > /dev/null 2>&1 || say "pin-hmxcap not on the board: arm C will not run"

last=$(( $(date +%s) - 600 ))
for spec in "D npu pin 25" "C npu cap 25" "T npu t3 25" "CPU cpu pin 8" "GPU gpu pin 8"; do   # G: Genie 1B and LiteRT CPU follow (ST-1 note G1)
  arm=${spec%% *}; rest=(${=spec#* }); lane=$rest[1]; v=$rest[2]; reps=$rest[3]
  [ -s $OUT/$arm.analysis.json ] && { say "arm $arm: done before, skipped"; continue; }
  [ $(date +%s) -ge $DEADLINE ] && { say "deadline reached: $arm not run"; break; }
  [[ $v == cap ]] && ! adb shell ls $P/bin/llama-server < /dev/null > /dev/null 2>&1 && { say "arm C skipped: no pin-hmxcap"; continue; }
  cool $last
  "${PY[@]}" -m bench.board temp > $OUT/$arm.before.json 2>&1
  if [[ $lane == genie ]]; then
    say "arm $arm start (Genie, reps $reps) cpu_max_c=$(temp)"
    "${PY[@]}" -m bench.nd_genie run $GREQ --session $arm --reps $reps --out $OUT/$arm.jsonl > $OUT/$arm.client.txt 2>&1 < /dev/null; rc=$?
  else
    envs=""; [[ $v == cap ]] && envs="ND_HMX_NHVX=1"; [[ $v == t3 ]] && envs="GGML_HEXAGON_NHVX=3"
    pkg=""; [[ $v == cap ]] && pkg=$P
    ND_LANE_ENV="$envs" "${PY[@]}" -m bench.board start $lane $MODEL ${=pkg} > $OUT/$arm.start.txt 2>&1 < /dev/null || { say "arm $arm: start failed; stop"; exit 1; }
    typeset -A PORT=(npu 8080 cpu 8081 gpu 8083); url=http://127.0.0.1:${PORT[$lane]}
    ok=0; for i in {1..150}; do curl -s -m 2 $url/health | grep -q ok && { ok=1; break; }; sleep 2; done
    [ $ok = 1 ] || { say "arm $arm: lane not healthy; stop"; "${PY[@]}" -m bench.board stop > /dev/null; exit 1; }
    "${PY[@]}" -m bench.board log $lane > $OUT/$arm.lane.log 2>&1 < /dev/null
    hw=$(grep -o "hwinfo: threads [0-9]*" $OUT/$arm.lane.log | head -1)
    say "arm $arm start ($lane, env '$envs', $hw, reps $reps) cpu_max_c=$(temp)"
    "${PY[@]}" -m bench.nd_stress run $IDS --url $url --session $arm --reps $reps --out $OUT/$arm.jsonl --lane $lane > $OUT/$arm.client.txt 2>&1 < /dev/null; rc=$?
    "${PY[@]}" -m bench.board log $lane > $OUT/$arm.lane.log 2>&1 < /dev/null
    "${PY[@]}" -m bench.board stop > /dev/null 2>&1
    want=$DEF; [[ $v == t3 ]] && want=3
    [[ $lane == npu ]] && ! grep -q "hwinfo: threads $want," $OUT/$arm.lane.log && say "arm $arm: thread count not $want: arm not valid"
    [[ $v == cap ]] && { grep -q "nd hmxcap" $OUT/$arm.lane.log && say "arm $arm: 'nd hmxcap' in the lane log" || say "arm $arm: 'nd hmxcap' MISSING: arm not valid"; }
  fi
  last=$(date +%s)
  "${PY[@]}" -m bench.board temp > $OUT/$arm.after.json 2>&1
  "${PY[@]}" -m bench.nd_stress analyse $OUT/$arm.jsonl > $OUT/$arm.analysis.json 2>&1
  say "arm $arm end rc=$rc: $(.venv/bin/python -c "import json; d=list(json.load(open('$OUT/$arm.analysis.json')).values())[0]; d.pop('varying_ids'); print(d)") cpu_max_c=$(temp)"
done
say "ST-1 done ($CHIP)"
