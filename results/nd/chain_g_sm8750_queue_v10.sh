#!/bin/zsh
# SM8750 queue v10 (G, 2026-11-24 14:4x laptop clock), for S's 12:59 row ("M9-S174 first, with a one-arm smoke test"). Replaces queue v9, stopped at
# 14:4x with M9-S172 between arms (W60_b done 13:57, W30_b cooling, not started; its driver skips finished arms on resume).
# Order: M9-S174 smoke (arm S_a only, run_m9_s174_smoke.sh) -> if S_a answered >= 90 calls (bench.nd_s174 MIN_OK), the full M9-S174 driver (skips S_a);
# if not, M9-S174 is recorded void on S and stopped, as S asked -> M9-S172 resume -> M9-S160 -> M9-S161.
#   nohup caffeinate -dimsu zsh results/nd/chain_g_sm8750_queue_v10.sh > results/nd/chain_g_sm8750_queue_v10.out 2>&1 < /dev/null &
cd "${0:A:h}/../.."
E=(env ANDROID_SERIAL=1d9c8f40 WAIT_FOR=none-xyz); PY=(env -u PYTHONPATH .venv/bin/python)
say() { echo "$(date '+%F %T') queue v10: $*"; }
say "start"
say "M9-S174 smoke (S_a)"; $E zsh results/nd/run_m9_s174_smoke.sh sm8750 >> results/nd/m9_s174_sm8750.out 2>&1 < /dev/null
n=$("${PY[@]}" -c "
import json,sys; sys.path.insert(0,'.')
from bench.nd_s135 import arm_stats
print(arm_stats([json.loads(l) for l in open('results/nd/m9_s174_sm8750/S_a.jsonl')])['calls'])" 2>/dev/null || echo 0)
say "S_a answered calls: $n"
if (( n >= 90 )); then say "M9-S174 (rest)"; $E zsh results/nd/run_m9_s174.sh sm8750 >> results/nd/m9_s174_sm8750.out 2>&1 < /dev/null
else say "M9-S174: S_a void (answered $n < 90); stopped as S asked, not run further"; fi
say "M9-S172 (resume)"; $E zsh results/nd/run_m9_s172.sh sm8750 >> results/nd/m9_s172_sm8750.out 2>&1 < /dev/null
say "M9-S160"; $E zsh results/nd/run_m9_s160.sh >> results/nd/m9_s160.out 2>&1 < /dev/null
say "M9-S161"; $E zsh results/nd/run_m9_s161.sh >> results/nd/m9_s161.out 2>&1 < /dev/null
say "done"
