#!/bin/zsh
# Reading test Amendment A9 (fixed by commit 0a7830e, Shubham's instruction): per_case_ci on Gagan's Mac, HANDOFF section 8.
# Step 1 Llama 3B TEP (primary), step 2 Llama 3B set H, step 3 Qwen 7B + Llama 8B (4- and 8-bit) TEP. Commit + push after each step. Not scored.
set -u
cd "${0:A:h}/.."
U=ssh://git@ssh.github.com:443/Gagan-453/field-mind.git
G=~/fieldmind-build/gguf
L3=(m1_q4_0 $G/board/Llama-3.2-3B-Instruct-Q4_0-pure-embq8.gguf  m2_q8_0 $G/Llama-3.2-3B-Instruct-Q8_0-pure.gguf)
say() { echo "$(date '+%F %T') [A9] $*"; }
hand() {
  git add -f results/echo/reading_per_case_ci_*.jsonl results/echo/RUNLOG_reading.txt
  git commit -q -m "A9 per_case_ci: Mac runs, step $1 (not scored)

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>" && git push -q $U bc-runs && say "step $1 committed and pushed ($(git rev-parse --short HEAD))"
}
say "start"
REQ=reports/data/reading_requests_tep.json SUFFIX=_tep TESTS=per_case_ci zsh bench/reading_test_runs.sh $L3 || { say "step 1 FAILED"; exit 1; }
hand 1
TESTS=per_case_ci zsh bench/reading_test_runs.sh $L3 || { say "step 2 FAILED"; exit 1; }
hand 2
REQ=reports/data/reading_requests_tep.json SUFFIX=_tep TESTS=per_case_ci zsh bench/reading_test_runs.sh \
  m3_qwen25_7b_q4_0 $G/Qwen2.5-7B-Instruct-Q4_0-pure-embq8.gguf  m3_qwen25_7b_q8_0 $G/Qwen2.5-7B-Instruct-Q8_0-pure.gguf \
  m4_llama31_8b_q4_0 $G/Meta-Llama-3.1-8B-Instruct-Q4_0-pure-embq8.gguf  m4_llama31_8b_q8_0 $G/Meta-Llama-3.1-8B-Instruct-Q8_0-pure.gguf || { say "step 3 FAILED"; exit 1; }
hand 3
for f in results/echo/reading_per_case_ci_*.jsonl; do say "$f rows $(wc -l < $f) not-ok $(grep -vc '"status": "ok"' $f)"; done
say "all done"
