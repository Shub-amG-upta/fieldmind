# Spare builds (laptop only, never run on a board)

Built 2026-11-15 by a parallel session (its amendments M9-27..29 were **withdrawn before any run**: see
`reports/nd/m9_cause_prereg.md`). They are kept for possible later use, under new amendment numbers.

| build | base | change | laptop folder | files |
|---|---|---|---|---|
| F4 "relock", 5d0ba8451 | pinned 99b95488c | `hmx_unlock(q); hmx_lock(q);` after each HMX job, before `done` (`htp/hmx-queue.c`) | `~/nd-m3-build/pin-srelock` | 134 |
| master + W100, 8ddbfd97e | master adde94c11 | 100 µs busy-wait at the entry of `transfer_output_chunk_threaded` | `~/nd-m3-build/master-swait` | 141 |

- **The patches:** `patch_*.diff` (`git format-patch`).
- **Package checksums:** `*_MANIFEST.sha256`.
- **To rebuild:** `bench/nd_build_m3.sh <sha> <label>` after applying the patch to its base. The master build needs
  `ND_IMAGE=ghcr.io/snapdragon-toolchain/arm64-android@sha256:e39e5e9c0957550a92c0de756b7556d81196c7c7f7328ed80de252bfb4878adf`.
