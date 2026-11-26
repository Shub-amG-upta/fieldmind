#!/bin/zsh
# Module 3 builds (human OK 2026-11-10: Docker on the Mac). One llama.cpp commit per call:
#   bench/nd_build_m3.sh <full commit sha> <label>
# Same container (by digest), preset and flags as the pinned board package (reports/phase0b_board_setup.md):
#   ghcr.io/snapdragon-toolchain/arm64-android@sha256:c012b817..., preset arm64-android-snapdragon-release,
#   -DLLAMA_BUILD_SERVER=ON -DLLAMA_OPENSSL=OFF, then cmake --install into pkg/llama.cpp.
# Each commit gets its own full clone (a worktree's .git points at a host path the container cannot see,
# which would stamp the build "unknown"). Output: ~/nd-m3-build/<label>/pkg/llama.cpp + MANIFEST.sha256.
set -eu
COMMIT=$1; LABEL=$2
ROOT=~/nd-m3-build
# The pinned board package's image, by digest. Override with ND_IMAGE only for a commit whose own README names a newer
# toolchain (current upstream needs arm64-android:v0.8 for its v85 target); record the digest used in the results README.
IMAGE=${ND_IMAGE:-ghcr.io/snapdragon-toolchain/arm64-android@sha256:c012b8174f4154088ee027077e9cb80e68cc9a494d46f63454a050fa4789897b}
SRC=$ROOT/$LABEL/src
mkdir -p $ROOT/$LABEL
[ -d $SRC ] || git clone -q $ROOT/llama.cpp $SRC
git -C $SRC checkout -q $COMMIT
[ "$(git -C $SRC rev-parse HEAD)" = "$COMMIT" ] || { echo "checkout is not $COMMIT"; exit 1; }
# A CMake build folder caches the compiler paths of the image that configured it, so a different image gets its own
# folder (named by the last 12 characters of its reference). The default image keeps "build-snapdragon".
# HF_UI_VERSION (optional, passed into the container): the web-UI asset version to download. A commit more than one
# above a tag can name a build number with no published UI assets (b11373 failed, 18 Nov); b11371 = the pinned UI.
BDIR=build-snapdragon${ND_IMAGE:+-${ND_IMAGE: -12}}
# ND_JOBS (optional, default 8): parallel compile jobs. ND_DOCKER_MEM (optional, e.g. 4g): docker run --memory cap. Both only limit
# host load (added 2026-11-26 for M9-S191 so the build cannot trip M9-G4's swap watchdog); neither changes the build's output.
JOBS=${ND_JOBS:-8}; memarg=(); [[ -n ${ND_DOCKER_MEM:-} ]] && memarg=(--memory $ND_DOCKER_MEM --memory-swap $ND_DOCKER_MEM)
uienv=(); [[ -n ${HF_UI_VERSION:-} ]] && uienv=(-e HF_UI_VERSION=$HF_UI_VERSION)   # an array: zsh passes "${x:+-e A=$x}" as one word
echo "$(date '+%F %T') build $LABEL $COMMIT in $BDIR"
docker run --rm --platform linux/amd64 -u $(id -u):$(id -g) --volume $SRC:/workspace -e BDIR=$BDIR -e JOBS=$JOBS $memarg $uienv $IMAGE bash -lc '
  set -e; cd /workspace
  cp docs/backend/snapdragon/CMakeUserPresets.json .
  cmake --preset arm64-android-snapdragon-release -B $BDIR -DLLAMA_BUILD_SERVER=ON -DLLAMA_OPENSSL=OFF
  cmake --build $BDIR -j $JOBS
  cmake --install $BDIR --prefix pkg/llama.cpp' > $ROOT/$LABEL/build.log 2>&1
rm -rf $ROOT/$LABEL/pkg; mv $SRC/pkg $ROOT/$LABEL/pkg
(cd $ROOT/$LABEL/pkg/llama.cpp && find . -type f | sort | xargs shasum -a 256) > $ROOT/$LABEL/MANIFEST.sha256
echo "$(date '+%F %T') done $LABEL files=$(wc -l < $ROOT/$LABEL/MANIFEST.sha256)"
