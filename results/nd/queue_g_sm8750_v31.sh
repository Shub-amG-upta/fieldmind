#!/bin/zsh
# SM8750 queue v31 (G, 2026-11-27 08:5x laptop clock): M9-S192e after its pointer header (queue v30's attempt stopped before any call on the
# heading match). pin-qunlock already staged and checked by v30 (07:27); this re-checks every board sha256 against the manifest, then S's command.
cd "${0:A:h}/../.."
export ANDROID_SERIAL=1d9c8f40
SHA=d1089f97d0e2400b205f115af880093404f6cc1e; L=pin-qunlock; SRC=~/nd-m3-build/$L/pkg/llama.cpp; MANI=~/nd-m3-build/$L/MANIFEST.sha256; DST=/data/local/tmp/llm/nd_m3/$L
say() { echo "$(date '+%F %T') queue v31: $*"; }
pids=$(adb shell pidof llama-server genie-t2t-run < /dev/null 2>/dev/null | tr -d '\r'); [[ -z $pids ]] || { say "a model process is running on the board ($pids); stop"; exit 1; }
files=(./bin/llama-server ${(f)"$(cd $SRC && ls ./lib/*.so)"})
for f in $files; do
  want=$(grep "  $f\$" $MANI | cut -d' ' -f1); b=$(adb shell "sha256sum $DST/${f#./} 2>/dev/null" < /dev/null | tr -d '\r' | cut -d' ' -f1)
  [[ -n $want && $b == $want ]] || { say "$f: board sha256 differs from the manifest; stop"; exit 1; }
done
say "board package re-checked: ${#files} files equal to the manifest"
say "M9-S192e"
env -u PYTHONPATH .venv/bin/python -B -m bench.nd_rewrite_screen --rewrite-sha $SHA --run-id M9-S192e --serial 1d9c8f40 --threads 6 --out results/nd/m9_s192e_sm8750 --execute >> results/nd/m9_s192e_sm8750.out 2>&1 < /dev/null
say "M9-S192e rc=$?: $(tail -1 results/nd/m9_s192e_sm8750.out | cut -c1-200)"
say "done"
