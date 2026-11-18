#!/bin/zsh
# Amendment M9-S71 (#63): ExecuTorch QNN (HTP) Llama 3.2 1B on the SM8750, 20 agent prompts x 5 per arm, D_a then D_b.
#   ET_PKG=<folder with qnn_llama_runner, *.so, kv_llama_qnn.pte, tokenizer.model> \
#   nohup caffeinate -dimsu zsh results/nd/run_m9_s71.sh sm8750 > results/nd/m9_s71_sm8750.out 2>&1 < /dev/null &
# One fresh runner process per call; the record is the sha256 of the full logits dump (hashed on the board) + the text.
# Pushes into /data/local/tmp/llm/nd_et (sha256-checked); deletes nothing except overwriting its own per-call outputs.
set -u
cd "${0:A:h}/../.."
CHIP=${1:?usage: run_m9_s71.sh sm8750}
[[ $CHIP == sm8750 ]] || { echo "only sm8750 for now"; exit 2; }
export ANDROID_SERIAL=1d9c8f40 COOL_C=36.0
PKG=${ET_PKG:?set ET_PKG}; TOK=${ET_TOKENS:-$HOME/nd-et/m9_s71_tokens}
OUT=results/nd/m9_executorch_$CHIP; mkdir -p $OUT; LOG=$OUT/m9.log
REQ=reports/data/nd_m9_first20.json; BD=/data/local/tmp/llm/nd_et
ENVS="LD_LIBRARY_PATH=$BD ADSP_LIBRARY_PATH=$BD"
PY=(env -u PYTHONPATH .venv/bin/python)
say() { echo "$(date '+%F %T') $*" | tee -a $LOG; }
bsha() { adb shell sha256sum $1 < /dev/null 2>/dev/null | awk '{print $1}'; }
cool() {
  while true; do
    c=$("${PY[@]}" -m bench.board temp 2>/dev/null | .venv/bin/python -c 'import json,sys; print(json.load(sys.stdin)["cpu_max_c"])')
    now=$(date +%s); echo "$(date '+%F %T') cool cpu_max_c=$c waited=$((now-$1))s" >> $LOG
    if [[ $c != None ]] && [ $((now-$1)) -ge 600 ] && awk "BEGIN{exit !($c <= $COOL_C)}"; then return; fi
    sleep 30
  done
}
say "M9-S71 driver start ($CHIP); package $PKG"
grep -q '^## Amendment M9-S71' reports/nd/m9_cause_prereg.md || { say "M9-S71 not in the pre-registration; stop"; exit 1; }
for f in qnn_llama_runner kv_llama_qnn.pte tokenizer.model; do [ -s $PKG/$f ] || { say "$PKG/$f missing; stop"; exit 1; }; done
# wait for any other SM8750 driver (#63 goes next, so the others wait for this one, not the reverse)
while pgrep -f "run_m9_s75.sh sm8750|run_m9_s76.sh|run_m9_s78.sh|run_m9_s79.sh|run_m9_s80.sh|run_m9_s82.sh|run_m9_s83.sh" > /dev/null; do sleep 30; done   # s78 steps aside at its next arm when this driver runs
[[ "$(adb get-state 2>/dev/null)" == device ]] || { say "not connected; stop"; exit 1; }
while [[ -n "$(adb shell pidof llama-server nd_litert_runner qnn_llama_runner < /dev/null 2>/dev/null | tr -d '\r')" ]]; do sleep 30; done
adb shell mkdir -p $BD/prompts < /dev/null
(cd $PKG && shasum -a 256 * 2>/dev/null | grep -v SHA256SUMS > SHA256SUMS.push)
while read -r sha f; do
  adb push $PKG/$f $BD/$f < /dev/null > /dev/null || { say "push $f failed; stop"; exit 1; }
  [[ $(bsha $BD/$f) == $sha ]] || { say "$f sha256 differs on the board; stop"; exit 1; }
done < $PKG/SHA256SUMS.push
adb shell chmod 755 $BD/qnn_llama_runner < /dev/null
adb push $TOK/. $BD/prompts/ < /dev/null > /dev/null
say "pushed: $(wc -l < $PKG/SHA256SUMS.push | tr -d ' ') package files equal by sha256; pte $(grep kv_llama_qnn.pte $PKG/SHA256SUMS.push | cut -c1-16); tokens $(ls $TOK/*.bin | wc -l | tr -d ' ')"
call() {   # id rep arm -> one JSON row
  local id=$1 rep=$2 arm=$3 n=$(.venv/bin/python -c "import json; print(json.load(open('$TOK/lengths.json'))['$1'] + 60)")
  local t0=$(.venv/bin/python -c 'import time; print(time.time())')
  local res=$(adb shell "cd $BD && rm -f out.txt logits.bin && $ENVS ./qnn_llama_runner --decoder_model_version llama3 --model_path kv_llama_qnn.pte --tokenizer_path tokenizer.model --tokenized_prompt prompts/p$id.bin --seq_len $n --eval_mode 0 --temperature 0 --output_path out.txt --dump_logits_path logits.bin > run.log 2>&1; echo rc=\$?; sha256sum logits.bin 2>/dev/null; stat -c %s logits.bin 2>/dev/null" < /dev/null | tr -d '\r')
  local t1=$(.venv/bin/python -c 'import time; print(time.time())')
  adb pull $BD/out.txt $OUT/.last_out.txt < /dev/null > /dev/null 2>&1
  .venv/bin/python - "$id" "$rep" "$arm" "$t0" "$t1" "$res" $OUT/.last_out.txt >> $OUT/$arm.jsonl <<'EOF'
import json, sys
pid, rep, arm, t0, t1, res, outp = sys.argv[1:8]
lines = res.split("\n"); rc = next((l[3:] for l in lines if l.startswith("rc=")), "?")
sha = next((l.split()[0] for l in lines if len(l.split()) == 2 and len(l.split()[0]) == 64), None)
size = next((l for l in lines if l.isdigit()), None)
try: text = open(outp, errors="replace").read()
except OSError: text = None
ok = rc == "0" and sha is not None
print(json.dumps({"id": pid, "rep": int(rep), "status": "ok" if ok else "error", "rc": rc, "logits_bytes": size,
                  "reply": text, "tokens": [{"logits_sha256": sha, "text": text}] if ok else None,
                  "latency_ms": round((float(t1) - float(t0)) * 1000, 1)}))
EOF
}
# smoke: one call, must give rc 0, a logits dump and text
rm -f $OUT/smoke.jsonl; call 0 0 smoke; adb pull $BD/run.log $OUT/smoke.run.log < /dev/null > /dev/null 2>&1
grep -q '"status": "ok"' $OUT/smoke.jsonl || { say "smoke call failed (see smoke.run.log); stop before any counted call"; exit 1; }
say "SMOKE TEST PASSED: $(.venv/bin/python -c "import json; r=json.loads(open('$OUT/smoke.jsonl').read()); print('logits', r['logits_bytes'], 'B,', r['latency_ms'], 'ms, text', repr((r['reply'] or '')[:80]))")"
last=$(( $(date +%s) - 600 ))
for arm in D_a D_b; do
  [ -s $OUT/$arm.score.json ] && { say "arm $arm: already done, skipped (resume)"; continue; }
  cool $last
  "${PY[@]}" -m bench.board temp > $OUT/$arm.before.json 2>/dev/null
  say "arm $arm"; rm -f $OUT/$arm.jsonl
  for rep in 0 1 2 3 4; do for id in $(.venv/bin/python -c "import json; print(' '.join(str(r['id']) for r in json.load(open('$REQ'))['requests']))"); do call $id $rep $arm; done; done
  last=$(date +%s)
  "${PY[@]}" -m bench.board temp > $OUT/$arm.after.json 2>/dev/null
  "${PY[@]}" -m bench.nd_stats one $OUT/$arm.jsonl > $OUT/$arm.score.json
  s=$(.venv/bin/python -c "import json; d=json.load(open('$OUT/$arm.score.json')); print('calls',d['calls'],'odd',d['odd'],'prompts varying',d['prompts_varying'],'failed',d['failed'])")
  say "$arm done: $s"
done
say "M9-S71 done ($CHIP)"
