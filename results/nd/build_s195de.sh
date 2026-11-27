#!/bin/zsh
# M9-S195d/e builds (G, 2026-11-28 laptop clock; TASKS 22:58, Shubham: new points after S195b/c were not buildable). Copy of build_s195.sh with only the list changed:
# pr-99f2676e6 (PR commit 14), pr-bf459be30 (PR commit 15).
# Recipe as registered: bench/nd_build_m3.sh, image v0.8 by digest, HF_UI_VERSION=b12723; ND_JOBS=2 ND_DOCKER_MEM=8g (host load only).
# Per package: tarball of pkg/llama.cpp (MANIFEST.sha256 beside it), unpacked fresh and checked against the manifest, BUILD_RECORD,
# then commit ONLY results/nd/packages/<label>.* , pull --rebase --autostash (stop on conflict markers), push nd-paper. Deletes nothing.
#   nohup caffeinate -dimsu zsh results/nd/build_s195de.sh > results/nd/build_s195de.out 2>&1 < /dev/null &
set -u
cd "${0:A:h}/../.."
export ND_IMAGE=ghcr.io/snapdragon-toolchain/arm64-android@sha256:e39e5e9c0957550a92c0de756b7556d81196c7c7f7328ed80de252bfb4878adf
export HF_UI_VERSION=b12723 ND_JOBS=2 ND_DOCKER_MEM=8g
P=results/nd/packages; ROOT=~/nd-m3-build; CHK=~/nd-m3-build/s195_check
say() { echo "$(date '+%F %T') s195 build: $*"; }
docker info > /dev/null 2>&1 || { open -a Docker; for i in {1..60}; do docker info > /dev/null 2>&1 && break; sleep 5; done; }
docker info > /dev/null 2>&1 || { say "Docker did not start; stop"; exit 1; }
for spec in "99f2676e6c99e089a1c3387d940b4daa1e377861 pr-99f2676e6 PR #32582 commits 1-14 on master b12723" \
            "bf459be305bb9270154334f8d292854e01331e63 pr-bf459be30 PR #32582 commits 1-15 on master b12723"; do
  sha=${spec%% *}; rest=${spec#* }; label=${rest%% *}; what=${rest#* }
  [ -s $P/$label.tar.gz ] && { say "$label: already packaged, skipped"; continue; }
  say "$label: build start ($sha)"; t0=$(date '+%F %T')
  zsh bench/nd_build_m3.sh $sha $label || { say "$label: build failed (log $ROOT/$label/build.log); recorded not buildable here, next"; continue; }
  M=$ROOT/$label/MANIFEST.sha256; n=$(wc -l < $M | tr -d ' ')
  ver=$(cd $ROOT/$label/src && git rev-parse --short=9 HEAD)
  (cd $ROOT/$label && COPYFILE_DISABLE=1 tar -czf $OLDPWD/$P/$label.tar.gz pkg/llama.cpp) || { say "$label: tar failed; stop"; exit 1; }
  (cd $P && shasum -a 256 $label.tar.gz > $label.tar.gz.sha256); cp $M $P/$label.MANIFEST.sha256
  d=$CHK/$label.$(date +%H%M%S); mkdir -p $d && tar -xzf $P/$label.tar.gz -C $d
  ok=$(cd $d/pkg/llama.cpp && shasum -a 256 -c $M 2>/dev/null | grep -c ': OK$')
  [[ $ok == $n ]] || { say "$label: unpacked check $ok / $n; stop (not pushed)"; exit 1; }
  sz=$(stat -f %z $P/$label.tar.gz); (( sz < 100000000 )) || { say "$label: tarball $sz bytes > GitHub limit; stop"; exit 1; }
  key() { grep "  ./$1\$" $M | cut -c1-16; }
  cat > $P/$label.BUILD_RECORD.txt <<EOF
$label (M9-S195d/e), built by G on the Mac, $t0 to $(date '+%F %T') laptop clock
commit $sha ($what); fresh clone in $ROOT/$label/src, HEAD $ver
image $ND_IMAGE (v0.8)
HF_UI_VERSION $HF_UI_VERSION; preset arm64-android-snapdragon-release, -DLLAMA_BUILD_SERVER=ON -DLLAMA_OPENSSL=OFF; bench/nd_build_m3.sh with ND_JOBS=$ND_JOBS ND_DOCKER_MEM=$ND_DOCKER_MEM (host load only)
files $n; MANIFEST.sha256 $(shasum -a 256 $M | cut -c1-16)... (paths relative to pkg/llama.cpp; beside the tarball, not inside); tarball $sz bytes, sha256 $(cut -d' ' -f1 $P/$label.tar.gz.sha256)
tarball unpacked into a fresh folder and checked $ok / $n OK
key files: bin/llama-server $(key bin/llama-server)..., lib/libggml-hexagon.so $(key lib/libggml-hexagon.so)..., lib/libggml-htp-v75.so $(key lib/libggml-htp-v75.so)..., lib/libggml-htp-v79.so $(key lib/libggml-htp-v79.so)...
EOF
  git add $P/$label.tar.gz $P/$label.tar.gz.sha256 $P/$label.MANIFEST.sha256 $P/$label.BUILD_RECORD.txt
  git commit -q -m "nd (G): M9-S195d/e package $label ($sha, $what) built on the Mac, v0.8, UI b12723; $ok/$n files checked

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>" -- $P/$label.tar.gz $P/$label.tar.gz.sha256 $P/$label.MANIFEST.sha256 $P/$label.BUILD_RECORD.txt || { say "$label: commit failed; stop"; exit 1; }
  for try in 1 2 3; do
    git pull -q --rebase --autostash || { say "$label: pull failed; stop"; exit 1; }
    grep -l '<<<<<<<' paper_nd/TASKS.md reports/nd/m9_cause_prereg.md 2>/dev/null && { say "conflict markers after pull; stop"; exit 1; }
    git push -q origin nd-paper && break; sleep 30
  done
  [[ "$(git rev-parse HEAD)" == "$(git rev-parse origin/nd-paper)" ]] || { say "$label: push not confirmed; stop"; exit 1; }
  say "$label: pushed ($(git rev-parse --short HEAD)), tarball sha256 $(cut -c1-16 $P/$label.tar.gz.sha256)..."
done
osascript -e 'quit app "Docker"' 2>/dev/null
say "done"
