#!/bin/zsh
# Amendment M9-S195 (reports/nd/m9_cause_prereg.md): after M9-S193 ends, build the three PR-bisection packages HERE (Shubham,
# 2026-11-27: "build them here only"), stage each on the SM8650 with every sha256 checked, then run M9-S195a, b, c in order.
# Builds run only while no board run is in progress (the laptop hung once with Docker beside a run). Deletes nothing.
#   nohup caffeinate -dimsu zsh results/nd/chain_s195_sm8650.sh > results/nd/chain_s195_sm8650.out 2>&1 < /dev/null &
set -u
cd "${0:A:h}/../.."
export ANDROID_SERIAL=ab8f6592
LOG=results/nd/chain_s195_sm8650.log; say() { echo "$(date '+%F %T') $*" | tee -a $LOG; }
ROOT=~/nd-m3-build; SRCREPO=~/fieldmind-build/llama.cpp
export ND_IMAGE=ghcr.io/snapdragon-toolchain/arm64-android@sha256:e39e5e9c0957550a92c0de756b7556d81196c7c7f7328ed80de252bfb4878adf   # v0.8, as the PR head package (rewrite-1f17b366a)
export HF_UI_VERSION=b12723 ND_JOBS=${ND_JOBS:-3}      # web-UI of the PR's base tag for every package (host-side only, M9-S192 UI check)
SPECS=("M9-S195a pr-abca69200 abca6920035ed77c1d80eaf23d066e9d3a7c5b23"
       "M9-S195b pr-e17f76366 e17f76366f156d06616cb2dd0747e4ffcd40ab2b"
       "M9-S195c pr-d8b42399c d8b42399c3a4dd6a91428bc47a39bd44c4000299")
say "chain start"
grep -q '^## Amendment M9-S195 ' reports/nd/m9_cause_prereg.md || { say "M9-S195 not registered; stop"; exit 1; }
until grep -q "M9-S193 done" results/nd/m9_s193_agent_sm8650/m9.log 2>/dev/null || ! pgrep -f run_m9_s193.sh > /dev/null; do sleep 120; done
say "M9-S193 finished (or its driver is gone); builds may start"
docker info > /dev/null 2>&1 || { open -a Docker; for i in {1..60}; do docker info > /dev/null 2>&1 && break; sleep 10; done; }
docker info > /dev/null 2>&1 || { say "Docker did not start; stop"; exit 1; }
docker pull -q $ND_IMAGE > /dev/null 2>&1 || { say "image pull failed; stop"; exit 1; }
for spec in $SPECS; do
  set -- ${=spec}; rid=$1; label=$2; sha=$3
  if [ -s $ROOT/$label/MANIFEST.sha256 ]; then say "$label: built before, kept"; else
    [ -d $ROOT/$label/src ] || git clone -q $SRCREPO $ROOT/$label/src
    say "$label: build $sha (jobs $ND_JOBS, image v0.8, UI $HF_UI_VERSION)"
    zsh bench/nd_build_m3.sh $sha $label >> $LOG 2>&1 || { say "$label: build failed (log $ROOT/$label/build.log); recorded as not buildable, next"; continue; }
  fi
  stamp=$(grep -o "build [0-9]* ([0-9a-f]*)" $ROOT/$label/build.log | head -1)
  say "$label: $(wc -l < $ROOT/$label/MANIFEST.sha256 | tr -d ' ') files, MANIFEST $(shasum -a 256 $ROOT/$label/MANIFEST.sha256 | cut -c1-16); $stamp"
done
osascript -e 'quit app "Docker"' 2>/dev/null; sleep 20
for spec in $SPECS; do
  set -- ${=spec}; rid=$1; label=$2; sha=$3
  SRC=$ROOT/$label/pkg/llama.cpp; MANI=$ROOT/$label/MANIFEST.sha256; DST=/data/local/tmp/llm/nd_m3/$label
  [ -s $MANI ] || { say "$rid: no package; not run"; continue; }
  (cd $SRC && shasum -a 256 -c $MANI --quiet) || { say "$rid: package differs from its manifest; not run"; continue; }
  while [[ -n "$(adb shell pidof llama-server genie-t2t-run < /dev/null 2>/dev/null | tr -d '\r')" ]]; do sleep 60; done
  files=(./bin/llama-server ${(f)"$(cd $SRC && ls ./lib/*.so)"}); bad=0
  for f in $files; do
    want=$(grep "  $f\$" $MANI | cut -d' ' -f1)
    adb shell mkdir -p $DST/${${f#./}:h} < /dev/null; adb push $SRC/$f $DST/${f#./} < /dev/null > /dev/null; adb shell chmod 755 $DST/${f#./} < /dev/null
    b=$(adb shell sha256sum $DST/${f#./} < /dev/null | tr -d '\r' | cut -d' ' -f1); [[ $b == $want ]] || { bad=1; say "$rid: $f board sha differs"; }
  done
  ver=$(adb shell "LD_LIBRARY_PATH=$DST/lib ADSP_LIBRARY_PATH=$DST/lib $DST/bin/llama-server --version 2>&1" < /dev/null | grep -o "commit [0-9a-f]*" | head -1)
  say "$rid: staged ${#files} files at $DST (bad=$bad); --version $ver"
  [[ $bad == 0 && $ver == "commit ${sha:0:9}"* ]] || { say "$rid: staging check failed; not run"; continue; }
  sleep 600
  env -u PYTHONPATH .venv/bin/python -B -m bench.nd_rewrite_screen --rewrite-sha $sha --run-id $rid --serial ab8f6592 --threads 4 \
    --out results/nd/${(L)rid//-/_}_sm8650 --execute > results/nd/${(L)rid//-/_}_sm8650.out 2>&1
  say "$rid: $(tail -1 results/nd/${(L)rid//-/_}_sm8650.out)"
done
say "chain done"
