#!/bin/zsh
# SM8750 queue v7 (G, 2026-11-23 23:20 laptop clock), S's 22:15 row: M9-S166 (running) -> M9-S171 -> M9-S169 -> M9-S170 -> M9-S172
# -> M9-S160 -> M9-S161. Replaces queue v6 (20:30), whose order was M9-S166 -> M9-S169 -> M9-S170 -> M9-S160 -> M9-S161.
# M9-S171 and M9-S172 need G's pin-nopipe build (results/nd/m9_s171_build.txt + ~/nd-m3-build/pin-nopipe); if it is not there when
# their turn comes, their drivers log "not run" and this queue tries each once more at the end. Space: pin-hmxcap was deleted on the
# board at 23:18 with Gagan's OK, so Granite (M9-S169) still fits after pin-nopipe is pushed. Each driver checks its own registration.
# Waits for pid $1 (M9-S166's driver, run_m9_s165.sh sm8750).
#   nohup caffeinate -dimsu zsh results/nd/chain_g_sm8750_queue_v7.sh <pid> > results/nd/chain_g_sm8750_queue_v7.out 2>&1 < /dev/null &
cd "${0:A:h}/../.."
P=${1:?pid}; E=(env ANDROID_SERIAL=1d9c8f40 WAIT_FOR=none-xyz)
say() { echo "$(date '+%F %T') queue v7: $*"; }
nopipe_ready() { [ -s results/nd/m9_s171_build.txt ] && [ -s $HOME/nd-m3-build/pin-nopipe/MANIFEST.sha256 ]; }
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
l171=0; l169=0; l172=0
if nopipe_ready; then say "M9-S171"; $E zsh results/nd/run_m9_s171.sh sm8750 >> results/nd/m9_s171_sm8750.out 2>&1 < /dev/null
else say "M9-S171: no pin-nopipe build yet; moved to the end"; l171=1; fi
if s169_ready; then say "M9-S169"; $E zsh results/nd/run_m9_s168.sh sm8750 >> results/nd/m9_s169_sm8750.out 2>&1 < /dev/null
else say "M9-S169: no model build record yet; moved to the end"; l169=1; fi
say "M9-S170"; $E zsh results/nd/run_m9_s162.sh sm8750 >> results/nd/m9_s170_sm8750.out 2>&1 < /dev/null
if nopipe_ready; then say "M9-S172"; $E zsh results/nd/run_m9_s172.sh sm8750 >> results/nd/m9_s172_sm8750.out 2>&1 < /dev/null
else say "M9-S172: no pin-nopipe build yet; moved to the end"; l172=1; fi
say "M9-S160"; $E zsh results/nd/run_m9_s160.sh >> results/nd/m9_s160.out 2>&1 < /dev/null
say "M9-S161"; $E zsh results/nd/run_m9_s161.sh >> results/nd/m9_s161.out 2>&1 < /dev/null
(( l171 )) && { if nopipe_ready; then say "M9-S171 (late)"; $E zsh results/nd/run_m9_s171.sh sm8750 >> results/nd/m9_s171_sm8750.out 2>&1 < /dev/null; else say "M9-S171: still no build; not run"; fi; }
(( l169 )) && { if s169_ready; then say "M9-S169 (late)"; $E zsh results/nd/run_m9_s168.sh sm8750 >> results/nd/m9_s169_sm8750.out 2>&1 < /dev/null; else say "M9-S169: still no model build record; not run"; fi; }
(( l172 )) && { if nopipe_ready; then say "M9-S172 (late)"; $E zsh results/nd/run_m9_s172.sh sm8750 >> results/nd/m9_s172_sm8750.out 2>&1 < /dev/null; else say "M9-S172: still no build; not run"; fi; }
say "done"
