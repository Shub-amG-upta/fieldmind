#!/bin/zsh
# Queue on Gagan's Mac (human 2026-11-14 ~04:05: "he committed something else also, analyze it, push into queue"):
# HANDOFF_READING_TEST.md section 5 (Amendment A1 + A2 agreed by Shubham 03:58). Waits for the set-H reading run to end,
# commits its outputs (hand-back, not scored), fast-forwards to origin/fe-baseline, runs the tests, both pilots (row counts
# checked against the handoff), then the full TEP and Cranfield runs with the handoff's exact command.
set -u
cd "${0:A:h}/.."
L=results/echo/RUNLOG_reading.txt
say() { echo "$(date '+%F %T') [queue] $*" | tee -a $L; }
say "waiting for the set-H reading run to end"
while pgrep -f "bench/reading_test_runs.sh m1_q4_0" > /dev/null; do sleep 60; done
grep -q "arms done" results/echo/reading_full_run.out || say "note: set-H run ended without 'arms done' (see reading_full_run.out)"
git add -f results/echo/reading_*.jsonl results/echo/RUNLOG_reading.txt results/echo/reading_full_run.out
git commit -q -m "reading test, set H: Mac runs (not scored)

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>" && say "set H committed: $(git log --oneline -1)"
git merge --no-edit origin/fe-baseline > /dev/null 2>&1 || { git merge --abort 2>/dev/null; say "merge of origin/fe-baseline failed (conflict?); stop"; exit 1; }
say "merged origin/fe-baseline: $(git log --oneline -1 | cut -c1-80)"
env -u PYTHONPATH .venv/bin/python -m pytest -q tests/test_reading_test.py tests/test_echo_4bit.py > /tmp/reading_tests.txt 2>&1 \
  || { say "tests failed; stop"; tail -5 /tmp/reading_tests.txt >> $L; exit 1; }
say "tests: $(tail -1 /tmp/reading_tests.txt)"
Q4=~/fieldmind-build/gguf/board/Llama-3.2-3B-Instruct-Q4_0-pure-embq8.gguf
chk() {  # dir suffix n_orig n_list n_case
  local ok=1
  for pair in "h_prior_pilot$2.jsonl:$3" "reading_list_pilot$2.jsonl:$4" "reading_per_case_pilot$2.jsonl:$5"; do
    f=$1/${pair%%:*}; want=${pair#*:}; n=$(wc -l < $f 2>/dev/null | tr -d ' '); k=$(grep -c '"status": "ok"' $f 2>/dev/null)
    say "pilot $f rows ${n:-0} ok ${k:-0} (want $want)"; [[ $n == $want && $k == $want ]] || ok=0
  done
  return $(( 1 - ok ))
}
LIMIT=2 REQ=reports/data/reading_requests_tep.json SUFFIX=_tep OUT=/tmp/reading_pilot2 zsh bench/reading_test_runs.sh pilot $Q4 > /dev/null 2>&1
chk /tmp/reading_pilot2 _tep 2 6 7 || { say "TEP pilot did not match the handoff; stop"; exit 1; }
LIMIT=2 REQ=reports/data/reading_requests_cranfield.json SUFFIX=_cranfield OUT=/tmp/reading_pilot3 zsh bench/reading_test_runs.sh pilot $Q4 > /dev/null 2>&1
chk /tmp/reading_pilot3 _cranfield 2 6 5 || { say "Cranfield pilot did not match the handoff; stop"; exit 1; }
G=~/fieldmind-build/gguf
ARMS=(m1_q4_0 $G/board/Llama-3.2-3B-Instruct-Q4_0-pure-embq8.gguf  m2_q8_0 $G/Llama-3.2-3B-Instruct-Q8_0-pure.gguf
      m3_qwen25_7b_q8_0 $G/Qwen2.5-7B-Instruct-Q8_0-pure.gguf  m4_llama31_8b_q8_0 $G/Meta-Llama-3.1-8B-Instruct-Q8_0-pure.gguf
      m7_qwen3_17b_q8_0 $G/Qwen3-1.7B-Q8_0-pure.gguf)
say "full run TEP start"
REQ=reports/data/reading_requests_tep.json SUFFIX=_tep zsh bench/reading_test_runs.sh $ARMS
say "full run TEP end; Cranfield start"
REQ=reports/data/reading_requests_cranfield.json SUFFIX=_cranfield zsh bench/reading_test_runs.sh $ARMS
say "full run Cranfield end; queue done"
