#!/bin/zsh
# Reading test Amendment A6 (agreed 2026-11-14 18:16): H5 on Qwen2.5 7B and Llama 3.1 8B at 4-bit, Mac, per_case only.
# HANDOFF_READING_TEST.md section 7: TEP first, then set H, then Cranfield. Not scored here.
set -u
cd "${0:A:h}/.."
G=~/fieldmind-build/gguf
ARMS=(m3_qwen25_7b_q4_0 $G/Qwen2.5-7B-Instruct-Q4_0-pure-embq8.gguf  m4_llama31_8b_q4_0 $G/Meta-Llama-3.1-8B-Instruct-Q4_0-pure-embq8.gguf)
say() { echo "$(date '+%F %T') [A6] $*"; }
say "start"
REQ=reports/data/reading_requests_tep.json SUFFIX=_tep TESTS=per_case zsh bench/reading_test_runs.sh $ARMS || { say "TEP FAILED rc=$?"; exit 1; }
say "TEP done"
TESTS=per_case zsh bench/reading_test_runs.sh $ARMS || { say "set H FAILED rc=$?"; exit 1; }
say "set H done"
REQ=reports/data/reading_requests_cranfield.json SUFFIX=_cranfield TESTS=per_case zsh bench/reading_test_runs.sh $ARMS || { say "Cranfield FAILED rc=$?"; exit 1; }
say "Cranfield done"
for f in results/echo/reading_per_case_m3_qwen25_7b_q4_0*.jsonl results/echo/reading_per_case_m4_llama31_8b_q4_0*.jsonl; do
  say "$f rows $(wc -l < $f) not-ok $(grep -vc '"status": "ok"' $f)"
done
say "all done"
