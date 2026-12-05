#!/bin/zsh
# Board job queue for the nondeterminism paper. One job per line of a jobs file:
#   <runner: repeat|probs> <requests json> <model gguf> <lane: npu|cpu> <session> <out jsonl> [<build> <board package>]
# build defaults to 99b95488c and the package to the pinned one (bench.board.DEVICE_PKG); module 3 jobs name
# a folder under bench.board.ND_BUILDS.
# For each job: cooling rule (DESIGN, as m1: at least 10 min since the last job ended and
# cpu_max_c <= 35.1 °C), chip temperature, fresh server start (bench.board start refuses a model whose
# board sha256 differs from bench.board.CANDIDATES), 5 repeats, temperature after, lane log, stop.
# A job whose output file already has rows is skipped (resume). Stops on the first failure.
# Optional DEADLINE (epoch s): no job starts after it. Run from the repo root under caffeinate -dimsu.
set -u
cd "${0:A:h}/.."
JOBS=$1; LOG=${2:-${JOBS:r}.log}
DEADLINE=${DEADLINE:-0}
COOL_C=${COOL_C:-35.1}
REPS=${REPS:-5}       # repeats per job (default 5, as m1); M9-5 uses 1 per job   # cooling threshold, degC (m1 rule: 35.1; another board may set its own, pre-registered)
PY=(env -u PYTHONPATH .venv/bin/python)
OFF=${ND_HOST_PORT_OFFSET:-0}   # G 20 Nov: a second device uses laptop ports + offset (bench.board host_port_offset)
typeset -A PORT=(npu $((8080+OFF)) cpu $((8081+OFF)) gpu $((8083+OFF)))
typeset -A MOD=(repeat bench.nd_repeat probs bench.nd_probs)
say() { echo "$(date '+%F %T') $*" | tee -a $LOG; }

cool() {
  while true; do
    c=$("${PY[@]}" -m bench.board temp 2>/dev/null | .venv/bin/python -c 'import json,sys; print(json.load(sys.stdin)["cpu_max_c"])')
    now=$(date +%s)
    echo "$(date '+%F %T') cool cpu_max_c=$c waited=$((now-$1))s" >> $LOG
    if [[ $c != None ]] && [ $((now-$1)) -ge 600 ] && awk "BEGIN{exit !($c <= $COOL_C)}"; then return; fi
    sleep 30
  done
}

last=${LAST_END:-$(( $(date +%s) - 600 ))}   # LAST_END: epoch s when the previous job ended (restart after a pause)
while read -r -u 3 runner req model lane session out build pkg; do
  build=${build:-99b95488c}
  [[ -z ${runner:-} || $runner == \#* ]] && continue
  base=${out:r}
  if [ -s $out ]; then say "skip $out (exists)"; continue; fi
  cool $last
  if [ $DEADLINE -gt 0 ] && [ $(date +%s) -ge $DEADLINE ]; then say "deadline reached, not starting $out"; exit 0; fi
  mkdir -p ${out:h}
  "${PY[@]}" -m bench.board temp > $base.before.json
  "${PY[@]}" -m bench.board start $lane $model ${pkg:-} > $base.start.txt 2>&1 || { say "start failed $out"; exit 1; }
  cmd=("${PY[@]}" -m ${MOD[$runner]} run $req --url http://localhost:${PORT[$lane]} --lane $lane
       --model $model --build $build --session $session --reps $REPS --out $out)
  echo "${cmd[*]}" >> ${out:h}/commands.txt
  say "run $out"
  "${cmd[@]}" > $base.client.txt 2>&1 < /dev/null; rc=$?
  "${PY[@]}" -m bench.board temp > $base.after.json
  "${PY[@]}" -m bench.board log $lane > $base.lane.log 2>&1
  "${PY[@]}" -m bench.board stop > /dev/null
  last=$(date +%s)
  say "done $out rc=$rc rows=$(wc -l < $out)"
  if [ $rc -ne 0 ] && [ "${ALLOW_ERRORS:-0}" = 1 ] && [ -s $out ]; then
    say "client rc=$rc for $out: failed calls recorded, continuing (ALLOW_ERRORS=1)"; tail -1 $base.client.txt | tee -a $LOG
  else
    [ $rc -eq 0 ] || { say "client failed $out"; tail -5 $base.client.txt | tee -a $LOG; exit 1; }
  fi
done 3< $JOBS
say "queue done $JOBS"
