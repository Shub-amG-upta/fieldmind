#!/bin/zsh
# Amendment M9-S195, chain v2 (Shubham, 27 Nov evening: "push the build requests to gagan"). G builds the three PR-bisection packages on
# his Mac with the registered recipe (bench/nd_build_m3.sh, image v0.8 by digest, HF_UI_VERSION=b12723) and pushes tarballs to
# results/nd/packages/<label>.{tar.gz,tar.gz.sha256,MANIFEST.sha256,BUILD_RECORD.txt}. After M9-S193 ends, this chain pulls every 5 min;
# a package is used when its tarball sha256 equals the pushed .sha256 and its files equal the manifest. Any package still missing at
# FALLBACK_AT is built here (old chain's recipe, Docker only after S193). Then each package is staged on the SM8650 with every sha256
# checked and screened (M9-S195a, b, c in order). Extracts into ~/nd-m3-build/<label>/g (never over an existing folder). Deletes nothing.
#   nohup caffeinate -dimsu zsh results/nd/chain_s195_sm8650_v2.sh > results/nd/chain_s195_sm8650_v2.out 2>&1 < /dev/null &
set -u
cd "${0:A:h}/../.."
export ANDROID_SERIAL=ab8f6592
LOG=results/nd/chain_s195_sm8650.log; say() { echo "$(date '+%F %T') v2: $*" | tee -a $LOG; }
ROOT=~/nd-m3-build; SRCREPO=~/fieldmind-build/llama.cpp; P=results/nd/packages
export ND_IMAGE=ghcr.io/snapdragon-toolchain/arm64-android@sha256:e39e5e9c0957550a92c0de756b7556d81196c7c7f7328ed80de252bfb4878adf
export HF_UI_VERSION=b12723 ND_JOBS=${ND_JOBS:-3}
FALLBACK_AT=$(date -j -f '%Y-%m-%d %H:%M:%S' "${FALLBACK_AT:-2026-11-28 00:30:00}" +%s)
SPECS=("M9-S195a pr-abca69200 abca6920035ed77c1d80eaf23d066e9d3a7c5b23"
       "M9-S195b pr-e17f76366 e17f76366f156d06616cb2dd0747e4ffcd40ab2b"
       "M9-S195c pr-d8b42399c d8b42399c3a4dd6a91428bc47a39bd44c4000299")
typeset -A PKG MAN
say "chain v2 start"
grep -q '^## Amendment M9-S195 ' reports/nd/m9_cause_prereg.md || { say "M9-S195 not registered; stop"; exit 1; }
take_g() {   # label -> 0 if G's package is here and checks
  local label=$1 d=$ROOT/$1/g
  [ -s $P/$label.tar.gz ] && [ -s $P/$label.tar.gz.sha256 ] || return 1
  [[ "$(shasum -a 256 $P/$label.tar.gz | cut -d' ' -f1)" == "$(awk '{print $1}' $P/$label.tar.gz.sha256)" ]] || { say "$label: G tarball sha differs from its .sha256; not used"; return 1; }
  if [ ! -d $d ]; then mkdir -p $d && tar -xzf $P/$label.tar.gz -C $d || { say "$label: unpack failed"; return 1; }; fi
  local pk=$(cd $d && find . -type d -path '*pkg/llama.cpp' | head -1) mf=$(cd $d && find . -name MANIFEST.sha256 | head -1)
  [[ -n $pk ]] || { say "$label: tarball lacks pkg/llama.cpp"; return 1; }
  if [[ -n $mf ]]; then mf=$d/$mf; elif [ -s $P/$label.MANIFEST.sha256 ]; then mf=$PWD/$P/$label.MANIFEST.sha256; else say "$label: no manifest"; return 1; fi
  (cd $d/$pk && shasum -a 256 -c $mf --quiet) || { say "$label: G package differs from its manifest; not used"; return 1; }
  PKG[$label]=$d/$pk; MAN[$label]=$mf; return 0; }
until grep -q "M9-S193 done" results/nd/m9_s193_agent_sm8650/m9.log 2>/dev/null || ! pgrep -f "zsh results/nd/run_m9_s19[3]" > /dev/null; do sleep 120; done
say "M9-S193 finished; looking for G's packages"
while true; do
  git pull -q --no-rebase --no-edit origin nd-paper > /dev/null 2>&1
  missing=0; for spec in $SPECS; do set -- ${=spec}; [[ -n ${PKG[$2]:-} ]] || take_g $2 || missing=$((missing + 1)); done
  [ $missing -eq 0 ] && { say "all three packages from G"; break; }
  [ $(date +%s) -ge $FALLBACK_AT ] && { say "$missing package(s) still missing at the fallback time; building them here"; break; }
  sleep 300
done
need_build=0; for spec in $SPECS; do set -- ${=spec}; [[ -n ${PKG[$2]:-} ]] || need_build=1; done
if [ $need_build -eq 1 ]; then
  docker info > /dev/null 2>&1 || { open -a Docker; for i in {1..60}; do docker info > /dev/null 2>&1 && break; sleep 10; done; }
  docker pull -q $ND_IMAGE > /dev/null 2>&1 || say "image pull failed"
  for spec in $SPECS; do
    set -- ${=spec}; rid=$1; label=$2; sha=$3
    [[ -n ${PKG[$label]:-} ]] && continue
    if [ ! -s $ROOT/$label/MANIFEST.sha256 ]; then
      [ -d $ROOT/$label/src ] || git clone -q $SRCREPO $ROOT/$label/src
      say "$label: build here $sha (jobs $ND_JOBS, image v0.8, UI $HF_UI_VERSION)"
      zsh bench/nd_build_m3.sh $sha $label >> $LOG 2>&1 || { say "$label: build failed; recorded as not buildable"; continue; }
    fi
    PKG[$label]=$ROOT/$label/pkg/llama.cpp; MAN[$label]=$ROOT/$label/MANIFEST.sha256
  done
  osascript -e 'quit app "Docker"' 2>/dev/null; sleep 20
fi
for spec in $SPECS; do
  set -- ${=spec}; rid=$1; label=$2; sha=$3
  SRC=${PKG[$label]:-}; MANI=${MAN[$label]:-}; DST=/data/local/tmp/llm/nd_m3/$label
  [[ -n $SRC && -s $MANI ]] || { say "$rid: no package; not run"; continue; }
  (cd $SRC && shasum -a 256 -c $MANI --quiet) || { say "$rid: package differs from its manifest; not run"; continue; }
  while [[ -n "$(adb shell pidof llama-server genie-t2t-run < /dev/null 2>/dev/null | tr -d '\r')" ]]; do sleep 60; done
  files=(./bin/llama-server ${(f)"$(cd $SRC && ls ./lib/*.so)"}); bad=0
  for f in $files; do
    want=$(grep "  $f\$" $MANI | cut -d' ' -f1)
    adb shell mkdir -p $DST/${${f#./}:h} < /dev/null; adb push $SRC/$f $DST/${f#./} < /dev/null > /dev/null; adb shell chmod 755 $DST/${f#./} < /dev/null
    b=$(adb shell sha256sum $DST/${f#./} < /dev/null | tr -d '\r' | cut -d' ' -f1); [[ -n $want && $b == $want ]] || { bad=1; say "$rid: $f board sha differs"; }
  done
  ver=$(adb shell "LD_LIBRARY_PATH=$DST/lib ADSP_LIBRARY_PATH=$DST/lib $DST/bin/llama-server --version 2>&1" < /dev/null | grep -o "commit [0-9a-f]*" | head -1)
  say "$rid: staged ${#files} files at $DST from $SRC (bad=$bad); --version $ver"
  [[ $bad == 0 && $ver == "commit ${sha:0:9}"* ]] || { say "$rid: staging check failed; not run"; continue; }
  sleep 600
  env -u PYTHONPATH .venv/bin/python -B -m bench.nd_rewrite_screen --rewrite-sha $sha --run-id $rid --serial ab8f6592 --threads 4 \
    --out results/nd/${(L)rid//-/_}_sm8650 --execute > results/nd/${(L)rid//-/_}_sm8650.out 2>&1
  say "$rid: $(tail -1 results/nd/${(L)rid//-/_}_sm8650.out)"
done
say "chain done"
