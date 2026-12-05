#!/bin/zsh
# Board-owner handoff for S186/S187. Dry-run is the default.
set -eu
cd "${0:A:h}/../.."

usage() {
  echo 'usage: zsh results/nd/run_concurrency_next.sh {sm8650|sm8750} [--execute]' >&2
  exit 2
}

(( $# == 1 || $# == 2 )) || usage
mode=${2:-}
[[ -z $mode || $mode == --execute ]] || usage
args=()
case $1 in
  sm8650)
    id=M9-S186
    serial=ab8f6592
    supervisors='[c]hain_s_sm8650'
    ;;
  sm8750)
    id=M9-S187
    serial=1d9c8f40
    supervisors='[c]hain_g_sm8750'
    args=(--gen3-result results/nd/m9_s186_sm8650/summary.json)
    ;;
  *) usage ;;
esac
out=results/nd/${(L)id//-/}_$1
if [[ $mode == --execute ]]; then
  # This launcher is used after the board owner has completed the current
  # arm and handed off the previous supervisor. It never stops a process.
  supervisor_rc=0
  pgrep -f "$supervisors" >/dev/null || supervisor_rc=$?
  if (( supervisor_rc == 0 )); then
    echo "Previous queue supervisor still present; hand off at a run boundary first." >&2
    exit 1
  elif (( supervisor_rc != 1 )); then
    echo "Cannot verify that the previous queue supervisor is gone." >&2
    exit 1
  fi
  args+=(--execute)
fi
exec env -u PYTHONPATH "${ND_QUEUE_PYTHON:-.venv/bin/python}" -B -m bench.nd_queue_followups matched-context \
  --run-id "$id" --serial "$serial" --out "$out" "${args[@]}"
