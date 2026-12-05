#!/bin/zsh
# SM8750 queue v6 (G, 2026-11-23 20:30 laptop clock), S's 19:57 row: M9-S166 (running) -> M9-S169 -> M9-S170 -> M9-S160 -> M9-S161.
# Replaces queue v5 (19:02), whose remaining steps were M9-S160 -> M9-S161. M9-S169 needs S's model build records
# (results/nd/m9_s168_models/<name>.json) and the GGUFs in ~/fieldmind-build/gguf; if no model has its record when its turn comes,
# its driver logs "not run" and this queue tries it once more at the end. Each driver checks its own registration and files.
# Waits for pid $1 (M9-S166's driver, run_m9_s165.sh sm8750).
#   nohup caffeinate -dimsu zsh results/nd/chain_g_sm8750_queue_v6.sh <pid> > results/nd/chain_g_sm8750_queue_v6.out 2>&1 < /dev/null &
cd "${0:A:h}/../.."
P=${1:?pid}; E=(env ANDROID_SERIAL=1d9c8f40 WAIT_FOR=none-xyz)
say() { echo "$(date '+%F %T') queue v6: $*"; }
s169_ready() {   # at least one model whose record exists and whose GGUF is on this laptop with the record's sha256
  local j f s
  for j in results/nd/m9_s168_models/*.json; do
    [[ $j == */predictions.json ]] && continue
    f=$(.venv/bin/python -c "import json,sys; print(json.load(open(sys.argv[1]))['file'])" $j 2>/dev/null)
    s=$(.venv/bin/python -c "import json,sys; print(json.load(open(sys.argv[1]))['sha256'])" $j 2>/dev/null)
    [[ -n $f && -s $HOME/fieldmind-build/gguf/$f && "$(shasum -a 256 $HOME/fieldmind-build/gguf/$f | cut -d' ' -f1)" == $s ]] && return 0
  done
  return 1; }
say "start; waiting for pid $P"
while kill -0 $P 2>/dev/null; do sleep 60; done
late=0
if s169_ready; then say "M9-S169"; $E zsh results/nd/run_m9_s168.sh sm8750 >> results/nd/m9_s169_sm8750.out 2>&1 < /dev/null
else say "M9-S169: no model build record yet; moved to the end"; late=1; fi
say "M9-S170"; $E zsh results/nd/run_m9_s162.sh sm8750 >> results/nd/m9_s170_sm8750.out 2>&1 < /dev/null
say "M9-S160"; $E zsh results/nd/run_m9_s160.sh >> results/nd/m9_s160.out 2>&1 < /dev/null
say "M9-S161"; $E zsh results/nd/run_m9_s161.sh >> results/nd/m9_s161.out 2>&1 < /dev/null
if (( late )); then
  if s169_ready; then say "M9-S169 (late)"; $E zsh results/nd/run_m9_s168.sh sm8750 >> results/nd/m9_s169_sm8750.out 2>&1 < /dev/null
  else say "M9-S169: still no model build record; not run"; fi
fi
say "done"
