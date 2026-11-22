# 11.22 — why M9-16's barriers did not help: code reading against M9-S137's first pass — report

## Status
DONE (2026-11-22 20:49 laptop clock). Source reading at the pin (99b95488c: `htp/matmul-ops.c`, `htp/hmx-mm-kernels-tiled.h`, `htp/hmx-queue.c`) plus
M9-16's patch (`reports/nd/m9_p1_sm8750.md`) and M9-S137's interim first pass (log counts, not the registered reading). **A hypothesis,
not a result**; the direct test is registered (M9-S148 / S151, pairs of stages inline).

## Findings
1. **M9-16's barriers covered the dequantization hand-off.** Its four `syncht` sit on the thread-pool worker after its share (before the
   barrier), on the main thread after its share, on the HMX queue thread after each job, and before an HMX descriptor is published. So the
   dequantized tiles were ordered before HMX read them. "HMX reads the weight tiles too early" is ruled out for the points patched.
2. **No overlapping writes inside dequantization.** The task split is disjoint by whole 32 × 32 tiles (`n_tiles_per_task` = ceil(total /
   threads)); the Q4_0 task writes exactly its own tile (16 × 128-byte stores = one 2,048-byte tile) and reads only its own raw tile.
3. **Who observes completion vs who reads the data (the pattern that matches M9-S137's first pass):**

| stage | completion of the producing engine observed by | data read by | same thread? | M9-S137 pass a, inline |
|---|---|---|---|---|
| activation conversion | each worker, its own DMA queue `ctx->dma[i]` | the same worker | yes | no effect (20 / 20 vary) |
| weight dequantization | the main thread (`dma_queue_pop` on `dma[0]`) | the worker threads | **no** | halves it (11 / 20) |
| output copy | the HMX queue thread / main (`hmx_queue_pop`) | the worker threads | **no** | slight (18 / 20) |
| all three inline | – | – | – | removes it (0 / 20) |

**Hypothesis:** the race is in **cross-thread consumption of data written by an asynchronous engine (DMA, HMX) whose completion was
observed on another thread**. M9-16's barriers were on the producing (store) side, not on the consuming threads before their first read,
which would explain why they changed nothing. It also predicts: only the two cross-thread stages matter; **dequantization + output copy
inline should remove it** (the guess registered for M9-S148 / S151), and activation conversion inline should add nothing.

## What would test it further (task 11.41, refined)
A **consumer-side** barrier build: at the start of each worker's dequantization and output-copy task, before its first VTCM read (the
Hexagon programmer's reference names the instruction; not checked here), at full thread count. Reading if registered: removes it at about
1.0× → the instruction-level mechanism and an upstream fix. Build by G; only after M9-S137's and M9-S148's readings.

## What I could not verify
- Whether DMA or HMX completion, as observed by `dma_queue_pop` / `hmx_queue_pop`, guarantees visibility to *other* HVX contexts' loads:
  this needs the Hexagon V75 / V79 programmer's reference (not read).
- M9-S137 pass b; the registered reading may differ from pass a.
- The tiny Qwen2.5-0.5B (repeatable at 6 threads) is not yet explained by this; it may have too few chunks to hit the window (11.24).
