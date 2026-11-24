#!/bin/zsh
# SM8750 queue v15 (G, 2026-11-24 22:46 laptop clock), S's 19:56 / 21:06 rows: M9-S177 (sm8750 case added by S at 21:06) -> M9-S160 -> M9-S161.
# Replaces queue v14, which started M9-S160 at 22:42 because G had not pulled S's 21:06 commit; M9-S160 was stopped at its first arm (15 rows,
# kept as G_a.void_stopped_2245.*). Holds until 22:55:40, 10 min after the last board call (a freshly started driver does not keep the gap).
#   nohup caffeinate -dimsu zsh results/nd/chain_g_sm8750_queue_v15.sh > results/nd/chain_g_sm8750_queue_v15.out 2>&1 < /dev/null &
cd "${0:A:h}/../.."
E=(env ANDROID_SERIAL=1d9c8f40 WAIT_FOR=none-xyz COOL_C_SM8750=42.0)
say() { echo "$(date '+%F %T') queue v15: $*"; }
say "start; holding until 22:55:40"
until [[ $(date +%H%M%S) > 225540 ]]; do sleep 10; done
say "M9-S177 (sm8750)"; $E zsh results/nd/run_m9_s177.sh sm8750 >> results/nd/m9_s177_sm8750.out 2>&1 < /dev/null
say "M9-S160"; $E zsh results/nd/run_m9_s160.sh >> results/nd/m9_s160.out 2>&1 < /dev/null
say "M9-S161"; $E zsh results/nd/run_m9_s161.sh >> results/nd/m9_s161.out 2>&1 < /dev/null
say "done"
