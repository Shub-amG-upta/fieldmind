#!/usr/bin/env bash
# Build Qualcomm's LiteRT NPU dispatch library (libLiteRtDispatch_Qualcomm.so, android_arm64) from LiteRT commit dcb657e8,
# the commit LiteRT-LM v0.19.1 pins (its WORKSPACE LITERT_REF). For S's M9-S101 (LiteRT on the SM8650 NPU): every published
# Qualcomm dispatch library (Google Maven litert-npu-runtime-qualcomm 2.3.0 / 2.3.2) exports the OLD interface
# (LiteRtDispatchGetApi); LiteRT-LM v0.19.1 needs the NEW one (LiteRtDispatchQueryInterface). On S's ARM Mac the x86 build
# container could not download Bazel's dependencies; a native x86_64 Linux machine avoids that.
#
# Run on an x86_64 Linux laptop (Fedora tested by design, not yet run) from the field-mind repo root:
#     bash results/nd/build_litert_dispatch_linux.sh
# Needs: docker or podman, git, ~16 GB RAM, ~25 GB free disk, internet. Takes ~1-3 h. Touches only ~/nd-litert-build and
# results/nd/litert_dispatch_build/ in this repo (plus a container image and a container volume). Deletes nothing.
set -euo pipefail
REPO=$(cd "$(dirname "$0")/../.." && pwd)
W=$HOME/nd-litert-build
OUT=$REPO/results/nd/litert_dispatch_build
REF=dcb657e8a537b2dc944e53e14c7eb43bcd9ededa
TARGET=//litert/vendors/qualcomm/dispatch:dispatch_api_so
mkdir -p "$W" "$OUT"
LOG=$OUT/build.log
say() { echo "$(date '+%F %T') $*" | tee -a "$LOG"; }

say "start; host $(uname -sm); repo commit $(git -C "$REPO" rev-parse --short HEAD)"
[[ $(uname -s) == Linux && $(uname -m) == x86_64 ]] || { say "needs x86_64 Linux; stop"; exit 1; }
mem_gb=$(awk '/MemTotal/ {print int($2/1048576)}' /proc/meminfo)
disk_gb=$(df -Pk "$HOME" | awk 'NR==2 {print int($4/1048576)}')
say "RAM ${mem_gb} GB, free disk ${disk_gb} GB"
[ "$disk_gb" -ge 25 ] || { say "less than 25 GB free; stop"; exit 1; }
if command -v docker >/dev/null 2>&1; then C=docker; elif command -v podman >/dev/null 2>&1; then C=podman;
else say "neither docker nor podman installed (Fedora: sudo dnf install podman); stop"; exit 1; fi
say "container tool: $C"
JOBS=$(( $(nproc) > 2 ? $(nproc) - 2 : 1 )); [ "$mem_gb" -lt 16 ] && JOBS=2
RAM_MB=$(( mem_gb * 1024 * 6 / 10 ))

# 1. LiteRT source at the pinned commit (resumable)
if [ ! -d "$W/LiteRT/.git" ]; then
  git init -q "$W/LiteRT"
  git -C "$W/LiteRT" remote add origin https://github.com/google-ai-edge/LiteRT.git
fi
if [ "$(git -C "$W/LiteRT" rev-parse HEAD 2>/dev/null || true)" != "$REF" ]; then
  git -C "$W/LiteRT" fetch -q --depth 1 origin "$REF"
  git -C "$W/LiteRT" checkout -q FETCH_HEAD
fi
[ "$(git -C "$W/LiteRT" rev-parse HEAD)" == "$REF" ] || { say "LiteRT checkout is not $REF; stop"; exit 1; }
say "LiteRT at $REF"

# 2. LiteRT's own hermetic build image
(cd "$W/LiteRT/docker_build" && $C build -t litert_build_env -f hermetic_build.Dockerfile . >> "$LOG" 2>&1) \
  || { say "image build failed (see build.log); stop"; exit 1; }
say "image litert_build_env built"

# 3. Bazel inside it; output root on a container volume; generous download retries
$C volume create nd_bazel_root >/dev/null 2>&1 || true
$C rm -f nd_dispatch_build >/dev/null 2>&1 || true
say "bazel build $TARGET (jobs $JOBS, ram ${RAM_MB} MB)"
# Optional (A, 21 Nov): LOCAL_QAIRT=<dir holding qairt/2.50.0.260828> uses a local copy of the pinned QAIRT SDK through
# LiteRT's own LITERT_QAIRT_SDK switch (third_party/qairt/workspace.bzl), because Bazel restarts its 2.6 GB download from
# zero on every cut. Unset = unchanged behaviour (Bazel downloads it). The trailing "/" is needed: repo.bzl joins
# LITERT_QAIRT_SDK + "qairt/2.50.0.260828" without a separator.
QAIRT_ARGS=()
if [ -n "${LOCAL_QAIRT:-}" ]; then
  [ -d "$LOCAL_QAIRT/qairt/2.50.0.260828" ] || { say "LOCAL_QAIRT has no qairt/2.50.0.260828; stop"; exit 1; }
  QAIRT_ARGS=(-e LITERT_QAIRT_SDK=/qairt_sdk/ -v "$LOCAL_QAIRT":/qairt_sdk:ro,Z)
  say "using local QAIRT SDK $LOCAL_QAIRT"
fi
set +e
$C run --name nd_dispatch_build --security-opt seccomp=unconfined -e HOME=/bazelroot -e USER=builder "${QAIRT_ARGS[@]}" \
  -v nd_bazel_root:/bazelroot -v "$W/LiteRT":/litert_build:Z -w /litert_build litert_build_env \
  bash -c "source /setup_bazel_env.sh && bazel --output_user_root=/bazelroot/out build \
    --http_timeout_scaling=4 --experimental_repository_downloader_retries=6 \
    --config=android_arm64 -c opt --jobs=$JOBS --local_ram_resources=$RAM_MB $TARGET && \
    f=\$(bazel --output_user_root=/bazelroot/out cquery --config=android_arm64 -c opt --output=files $TARGET 2>/dev/null | grep 'libLiteRtDispatch_Qualcomm.so$' | head -1) && \
    cp -L \"\$f\" /bazelroot/libLiteRtDispatch_Qualcomm.so" >> "$LOG" 2>&1
rc=$?
set -e
say "bazel exit $rc"
$C cp nd_dispatch_build:/bazelroot/libLiteRtDispatch_Qualcomm.so "$OUT/" >> "$LOG" 2>&1 \
  || { say "no library produced (see the ERROR lines in build.log); stop"; exit 1; }

# 4. Checks: an aarch64 ELF that exports the NEW interface
L=$OUT/libLiteRtDispatch_Qualcomm.so
file "$L" | tee -a "$LOG"
file "$L" | grep -q "ARM aarch64" || { say "not an aarch64 library; stop"; exit 1; }
syms=$(readelf --dyn-syms --wide "$L" | awk '{print $8}' | grep -E '^LiteRtDispatch' | sort -u | tr '\n' ' ')
say "exported LiteRtDispatch symbols: $syms"
echo "$syms" | grep -q "LiteRtDispatchQueryInterface" || { say "LiteRtDispatchQueryInterface NOT exported; stop"; exit 1; }
sha=$(sha256sum "$L" | cut -d' ' -f1)
say "OK: $(du -h "$L" | cut -f1), sha256 $sha"
echo "$sha  libLiteRtDispatch_Qualcomm.so" > "$OUT/SHA256SUMS"
say "done. Commit and push: git add results/nd/litert_dispatch_build && git commit -m 'LiteRT Qualcomm dispatch built (dcb657e8)' && git push origin nd-paper"
