#!/bin/zsh
# Amendment M9-S122 (reports/nd/m9_cause_prereg.md): pre-registered test of the flip-fitted law (v2) on a THIRD prompt family (GSM8K joined 32 per source).
# Per arm: session R (reference, 2 reps) -> prediction written (sha256 + laptop time in the log) -> passes LA (order A)
# and LB (order B), 5 reps each, a new server and a cool start (<= 35.1 C, >= 600 s gap) for every session. Then score.
# Run from a FULL nd-paper checkout (needs fieldmind/ and reports/data/). Never deletes anything.
#   nohup caffeinate -dimsu zsh results/nd/run_m9_s122.sh sm8650 > results/nd/m9_s122_sm8650.out 2>&1 < /dev/null &
set -u
cd "${0:A:h}/../.."
CHIP=${1:-sm8650}
case $CHIP in
  sm8650) export ANDROID_SERIAL=${ANDROID_SERIAL:-ab8f6592}; SOC=SM8650; ARMS=("D:v75_t4::4" "T3:v75_t3:GGML_HEXAGON_NHVX=3:3");;
  sm8750) SOC=SM8750; ARMS=("D:v79_t6::6" "T5:v79_t5:GGML_HEXAGON_NHVX=5:5");;
  *) echo "chip must be sm8650 or sm8750"; exit 1;;
esac
OUT=results/nd/m9_s122_$CHIP; mkdir -p $OUT; LOG=$OUT/run.log
PY=(env -u PYTHONPATH .venv/bin/python); SRC=reports/data/nd_s122_sources.json; PRM=reports/data/nd_s122_params.json
MODEL=Llama-3.2-3B-Instruct-Q4_0-pure-embq8.gguf; URL=http://127.0.0.1:8080; LENS=1400,480,2500,1000,1900
PRM_SHA=1269ecc1f6dc87b834cbf3004125d14c8f84f1b8ef3a4412e477e5b4dd8cf883   # frozen at registration
SRC_SHA=470cce27469729ff1255a1893500540e038fdaaea072fff8aebcecb148ec7ce9
WAIT_FOR=${WAIT_FOR:-"run_m9_s119.sh"}
say() { echo "$(date '+%F %T') $*" | tee -a $LOG; }
temp() { "${PY[@]}" -m bench.board temp < /dev/null 2>/dev/null | .venv/bin/python -c 'import json,sys; print(json.load(sys.stdin)["cpu_max_c"])'; }
cool() { local c; while true; do c=$(temp); now=$(date +%s); [[ -n $c && $c != None ]] && [ $((now-$1)) -ge 600 ] && awk "BEGIN{exit !($c <= 35.1)}" && break; sleep 30; done; say "cooled to $c C"; }
say "M9-S122 driver start ($CHIP); waiting for: $WAIT_FOR"
grep -q "^## Amendment M9-S122" reports/nd/m9_cause_prereg.md 2>/dev/null || { say "pre-registration missing; stop"; exit 1; }
[[ "$(shasum -a 256 $PRM | cut -c1-64)" == $PRM_SHA ]] || { say "params file differs from the registered one; stop"; exit 1; }
[[ "$(shasum -a 256 $SRC | cut -c1-64)" == $SRC_SHA ]] || { say "sources file differs from the registered one; stop"; exit 1; }
while pgrep -f "$WAIT_FOR" > /dev/null; do sleep 60; done
[[ "$(adb get-state 2>/dev/null)" == device ]] || { say "board not connected; stop"; exit 1; }
soc=$(adb shell getprop ro.soc.model < /dev/null | tr -d '\r'); [[ $soc == $SOC* ]] || { say "board is $soc, not $SOC; stop"; exit 1; }
while [[ -n "$(adb shell pidof llama-server llama-perplexity < /dev/null 2>/dev/null | tr -d '\r')" ]]; do say "a model process is running; waiting"; sleep 60; done
last=$(( $(date +%s) - 600 ))
for spec in $ARMS; do
  IFS=: read -r arm setting envs thr <<< "$spec"
  for pass in R LA LB; do
    out=$OUT/${arm}_$pass.jsonl
    # runner note 1 (G, 21 Nov): on a resume after R, write the missing prediction from the existing R file before any test pass
    if [[ $pass != R ]] && [ ! -s $OUT/${arm}_pred.json ]; then
      [ -s $OUT/${arm}_R.jsonl ] || { say "$arm: no R file and no prediction; stop"; exit 1; }
      "${PY[@]}" bench/nd_hazard/s122.py predict $PRM $setting $OUT/${arm}_R.jsonl --out $OUT/${arm}_pred.json < /dev/null >> $LOG 2>&1 || { say "$arm prediction failed; stop"; exit 1; }
      say "$arm PREDICTION WRITTEN (on resume) before any test pass: sha256 $(shasum -a 256 $OUT/${arm}_pred.json | cut -c1-64)"
    fi
    [ -s $out ] && { say "$arm $pass done before, skipped"; continue; }
    cool $last
    ND_LANE_ENV="$envs" "${PY[@]}" -m bench.board start npu $MODEL < /dev/null > $OUT/${arm}_$pass.start.txt 2>&1 || { say "$arm $pass: start failed; stop"; exit 1; }
    ok=0; for i in {1..150}; do curl -s -m 2 $URL/health | grep -q ok && { ok=1; break; }; sleep 2; done
    [ $ok = 1 ] || { say "$arm $pass: lane not healthy; stop"; exit 1; }
    "${PY[@]}" -m bench.board log npu < /dev/null > $OUT/${arm}_$pass.lane.log 2>&1
    hw=$(grep -o "hwinfo: threads [0-9]*" $OUT/${arm}_$pass.lane.log | head -1); off=$(grep -o 'offloaded [0-9/]* layers' $OUT/${arm}_$pass.lane.log | head -1)
    say "$arm $pass start ($setting, env '$envs'): $hw; $off; temp $(temp)"
    [[ $hw == "hwinfo: threads $thr" ]] || { say "$arm $pass: thread count not $thr; stop"; "${PY[@]}" -m bench.board stop < /dev/null > /dev/null; exit 1; }
    if [ ! -s $OUT/ids.json ]; then
      "${PY[@]}" -m bench.nd_length_sweep prepare $SRC --url $URL --out $OUT/ids.json < /dev/null >> $LOG 2>&1 || { say "prepare failed; stop"; "${PY[@]}" -m bench.board stop < /dev/null > /dev/null; exit 1; }
    fi
    case $pass in R) reps=2; ord=A;; LA) reps=5; ord=A;; LB) reps=5; ord=B;; esac
    "${PY[@]}" -m bench.nd_length_sweep run $OUT/ids.json --url $URL --session ${arm}_$pass --order $ord --reps $reps --lengths $LENS --out $out < /dev/null >> $LOG 2>&1
    "${PY[@]}" -m bench.board stop < /dev/null > /dev/null
    last=$(date +%s); say "$arm $pass end: rows $(wc -l < $out), temp $(temp)"
    if [[ $pass == R ]]; then
      "${PY[@]}" bench/nd_hazard/s122.py predict $PRM $setting $out --out $OUT/${arm}_pred.json < /dev/null >> $LOG 2>&1 || { say "$arm prediction failed; stop"; exit 1; }
      say "$arm PREDICTION WRITTEN before any test pass: sha256 $(shasum -a 256 $OUT/${arm}_pred.json | cut -c1-64); $(.venv/bin/python -c 'import json,sys; d=json.load(open(sys.argv[1])); print("pooled", round(d["pooled"],4), "by_length", {k: round(v,4) for k,v in d["by_length"].items()}, "excluded", d["excluded"])' $OUT/${arm}_pred.json)"
    fi
  done
done
specs=(); for spec in $ARMS; do IFS=: read -r arm setting envs thr <<< "$spec"; specs+=("$setting:$OUT/${arm}_pred.json:$OUT/${arm}_LA.jsonl,$OUT/${arm}_LB.jsonl"); done
"${PY[@]}" bench/nd_hazard/s122.py score $PRM $specs --out $OUT/score.json > $OUT/score.txt 2>&1 || { say "scoring failed"; exit 1; }
say "M9-S122 done: $(.venv/bin/python -c 'import json; d=json.load(open("'$OUT'/score.json")); print(d["headline"], "| P4", d.get("P4_order"), "| P5", d.get("P5"), "|", {k: (round(v["pred"],3), round(v["obs"],3), v["P1_rate"], v["P2_shape"], v["P3_skill"]) for k,v in d["arms"].items()})')"
