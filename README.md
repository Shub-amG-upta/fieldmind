# NDGuard llama.cpp patches (backup)

Our own llama.cpp changes for the NDGuard / NPU nondeterminism work. These lived only on one laptop
(local branches whose origin was deleted), so they are kept here. They are not part of field-mind's code.

## nd-m3-build.bundle: the ND_* Hexagon NPU experiment branches (Nov 2026)
Branches: nd-hmxsel, nd-nopipe, nd-readcap, nd-s74-layerhash (ND_LINE, ND_NOPIPE, ND_DMSYNC, ND_HMX_INLINE,
ND_READ_NHVX, layer-hash callback; M9-S74 to M9-S174). The bundle holds only the commits on top of upstream
llama.cpp, so it needs upstream commit `99b95488cac0f00ce3f05af113a8c1e287753f87`.

    git clone https://github.com/ggml-org/llama.cpp && cd llama.cpp
    git fetch /path/to/nd-m3-build.bundle 'refs/heads/*:refs/heads/*'
    git checkout nd-nopipe

## toolchain-nd6a-patches/: test-backend-ops repeat mode (nd #6a, Gagan, 14-15 Nov 2026)
Two patches; apply on upstream `99b95488c` (build b11371) with `git am toolchain-nd6a-patches/*.patch`.

Source: project1-NDGuard_ESW_archive (archives/llama_cpp_builds/nd-m3-build, tools/model_build_toolchain/llama.cpp).
