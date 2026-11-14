#!/bin/zsh
# H5 on the NPU (reports/reading_test_prereg.md, Amendment A5): the one-word check (per_case form) of the Llama 3.2 3B,
# 4-bit then 8-bit, on the phone NPU at 2 HVX threads. TEP (primary, 1,466 calls per arm), then set H (also reported,
# 1,354 calls per arm). Not scored here. Run only after A5 is agreed.
#   BOARD_SERIAL=1d9c8f40 nohup caffeinate -dimsu zsh results/run_h5_npu.sh > results/echo/h5_npu.out 2>&1 < /dev/null &
# Resumable: reading_test.py skips a call already in its file. Works on either chip; the label carries the chip.
set -u
cd "${0:A:h}/.."
export ANDROID_SERIAL=${BOARD_SERIAL:?set BOARD_SERIAL to the board serial}
VPY=${PYBIN:-$([ -x .venv/bin/python ] && echo $PWD/.venv/bin/python || echo /Users/shubhamgupta/Desktop/field-mind/.venv/bin/python)}
PY=(env -u PYTHONPATH $VPY)
LOG=results/echo/RUNLOG_h5_npu.txt
Q4=Llama-3.2-3B-Instruct-Q4_0-pure-embq8.gguf
Q8=Llama-3.2-3B-Instruct-Q8_0-pure.gguf
TEP=reports/data/reading_requests_tep.json
SETH=reports/data/echo_4bit_requests.json
mkdir -p results/echo
say() { echo "$(date '+%F %T') $*" | tee -a $LOG; }
temp() { "${PY[@]}" -m bench.board temp < /dev/null 2>/dev/null | $VPY -c 'import json,sys; d=json.load(sys.stdin); print(d["cpu_max_c"], d.get("npu_max_c"))'; }
# Cooling (A5 section 4): idle + 5 C, at most 900 s. Idle is measured below, after 2 min with no lane, as in
# results/run_sm8650_6_1_2.sh (the SM8750's own idle was 33.8 C, so 38.8 C, reports/ext_faultexplainer_prereg.md A2).
cool() {
  local t0=$(date +%s) c
  while true; do
    c=$(temp | cut -d' ' -f1)
    [[ -n $c && $c != None ]] && awk "BEGIN{exit !($c <= $COOL_C)}" && break
    [ $(( $(date +%s) - t0 )) -ge 900 ] && break
    sleep 20
  done
  say "cooled to $c C after $(( $(date +%s) - t0 )) s"
}
failed() { $VPY -c "import json,sys; r=[json.loads(l) for l in open(sys.argv[1])]; print(len(r), sum(x.get('status')!='ok' for x in r))" $1; }

soc=$(adb shell getprop ro.soc.model < /dev/null | tr -d '\r')
case $soc in SM8750*) chip=npu8750 ;; SM8650*) chip=npu8650 ;; *) say "unknown chip '$soc'; stop"; exit 1 ;; esac
say "H5 NPU driver start: board $ANDROID_SERIAL $soc, labels ${chip}_q4_0 / ${chip}_q8_0"
"${PY[@]}" -m bench.board stop < /dev/null > /dev/null
[[ -z "$(adb shell pidof llama-server < /dev/null | tr -d '\r')" ]] || { say "a llama-server is still running; stop"; exit 1; }
if [ -z "${COOL_C:-}" ]; then
  sleep 120; idle=$(temp | cut -d' ' -f1); COOL_C=$(awk "BEGIN{print $idle + 5}")
  say "idle $idle C after 2 min with no lane; cooling target $COOL_C C"
fi

lane() {  # model label: start the NPU lane at 2 HVX threads and check it (A5 section 2)
  local model=$1 label=$2 info=results/echo/lane_h5_$2.txt
  "${PY[@]}" -m bench.board stop < /dev/null > /dev/null
  ND_LANE_ENV="GGML_HEXAGON_NHVX=2" "${PY[@]}" -m bench.board start npu $model < /dev/null > $info 2>&1
  $VPY -c 'import json,sys; d=json.load(open(sys.argv[1])); sys.exit(0 if d.get("nd_env")==["GGML_HEXAGON_NHVX=2"] else 1)' $info \
    || { say "$label: lane start failed or lacks NHVX=2 (sha256, file or board); stop"; cat $info >> $LOG; return 2; }
  "${PY[@]}" -m bench.board log npu < /dev/null | grep -i -E "hwinfo|offloaded|HTP0 model buffer" | tee -a $info >> $LOG
  grep -q "hwinfo: threads 2, hvx 2" $info || { say "$label: lane log does not show 2 HVX threads; stop"; return 2; }
}
step() {  # model label requests out
  local model=$1 label=$2 req=$3 out=$4 n nf
  cool; say "$label ${out:t}: start, temp $(temp)"
  "${PY[@]}" bench/reading_test.py run per_case $req --url http://127.0.0.1:8080 --lane npu --model $model \
      --label $label --out $out < /dev/null >> $LOG 2>&1
  say "$label ${out:t}: end rc=$?, temp $(temp); rows, failed = $(failed $out)"
}
for pair in "${Q4}:${chip}_q4_0" "${Q8}:${chip}_q8_0"; do
  model=${pair%%:*}; label=${pair#*:}
  lane $model $label || exit 1
  for spec in "${TEP}:results/echo/reading_per_case_${label}_tep.jsonl:1466" "${SETH}:results/echo/reading_per_case_${label}.jsonl:1354"; do
    req=${spec%%:*}; rest=${spec#*:}; out=${rest%%:*}; want=${rest#*:}
    step $model $label $req $out
    read n nf <<< "$(failed $out)"
    # A5 section 4: more than 5% failed calls -> move the file aside, one rerun at the same settings, never change threads.
    if (( nf * 20 > want )); then
      mkdir -p results/echo/npu_failed; mv $out results/echo/npu_failed/${out:t:r}_try1.jsonl
      say "$label: $nf of $n calls failed (> 5%); moved to npu_failed/; one rerun"
      lane $model $label || exit 1
      step $model $label $req $out
    fi
  done
done
"${PY[@]}" -m bench.board stop < /dev/null > /dev/null
say "H5 NPU driver done (not scored)"
