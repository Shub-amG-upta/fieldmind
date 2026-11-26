#!/bin/zsh
# Board-owner handoff for S185 r3 (amendment M9-S185 r3: r2 plus --topup on every arm). Dry-run is the default.
export M9_S185_TOPUP=1
set -eu
cd "${0:A:h}/../.."

if (( $# == 0 )); then
  echo "M9-S185 r3 (r2 + hot-arm top-up) · SM8750 · baseline at most 55 °C after load and warm-up."
  echo "On a baseline miss only, restart from arm one at 60 °C in a separate directory."
  echo "Hot arms start at 74.5–<95 °C. Pass --execute after the owner hands off the board."
  exit 0
fi
[[ $# == 1 && $1 == --execute ]] || exit 2

supervisor_rc=0
pgrep -f '[c]hain_g_sm8750' >/dev/null || supervisor_rc=$?
if (( supervisor_rc != 1 )); then
  echo "Hand off the previous Elite queue supervisor before launching S185 r3." >&2
  exit 1
fi
export ANDROID_SERIAL=1d9c8f40
if [[ $(adb get-state 2>/dev/null) != device ]]; then
  echo "SM8750 ($ANDROID_SERIAL) is not connected." >&2
  exit 1
fi
rc=0
M9_S185_RETRY_BASELINE=55 zsh results/nd/run_m9_s185.sh || rc=$?
if (( rc == 75 )); then
  echo "55 °C baseline missed. Starting a separate, complete 60 °C attempt."
  exec env M9_S185_RETRY_BASELINE=60 zsh results/nd/run_m9_s185.sh
fi
exit "$rc"
