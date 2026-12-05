# Hexagon ordering rules from public Qualcomm documents (S, 2026-11-24 ~04:20; task 11.49, laptop part)

Read for the cause line (limitation 4): what do Qualcomm's public documents say about ordering and visibility between DMA, HVX and HMX in VTCM?
G's part of 11.49 (the Hexagon SDK inside the build image) is separate.

## Hexagon V79 HVX Programmer's Reference, memory chapter
https://docs.qualcomm.com/bundle/publicresource/80-N2040-61/topics/memory.md (read 2026-11-24)
- "The HVX coprocessor follows the same sequentially consistent memory model as the scalar core for coprocessor packets."
- "Coprocessor threads interleave their coprocessor memory operations with one another in an arbitrary but fair manner." ... "This results in a
  consistent program order that is globally observable by threads in the same order." Exception: scatter operations.
- DMA: "Direct memory access (DMA) through the external AXI slave port are also considered noncoherent with the coprocessor threads and require
  explicit memory synchronizations" ... "through the use of the store release or polling of the DMA descriptor performed by the scalar core."
  (The page does not define "store release"; whether this covers the Hexagon user-DMA engine the backend uses is not stated.)
- Same-thread VMEM store then load to the same address: "The store must fully reach L2 before the load starts" (a performance penalty, not a hazard).
- **HMX is not mentioned.**

## Hexagon V81 HMX Programmer's Reference (80-N2040-62 Rev AA)
https://docs.qualcomm.com/doc/80-N2040-62/80-N2040-62_REV_AA_Qualcomm_Hexagon_V81_HMX_Programmers_Reference_Manual.pdf (text extracted locally)
- Describes the FP16 instructions, the VTCM layouts of activations, weights, bias and results, and examples. It defers the architecture to the
  Hexagon and HVX programmer's references. **No statement on memory ordering, visibility, completion of HMX stores, or synchronisation with HVX,
  other threads or DMA.** (V81 is newer than our V75 / V79.)

## Hexagon V73 Programmer's Reference (scalar, user DMA chapter)
The public link (developer.qualcomm.com/qfile/70668/...) now redirects to a login page; not read.

## What this means for the paper
- HVX-to-HVX ordering across threads is sequentially consistent by Qualcomm's own statement, which fits our finding that `syncht` barriers on
  either side do not help (M9-16, M9-S152 / S153): the race is not between HVX threads.
- Nothing public describes when HMX stores to VTCM become visible to HVX threads, or HVX stores to HMX loads. Our placement result (a wait before
  the output copy fixes it on both chips) therefore cannot be matched to a documented rule. The instruction-level cause needs Qualcomm's
  non-public HMX / user-DMA ordering documentation or their confirmation.

## G's part: the Hexagon SDK inside the build image (G, 2026-11-24 04:44 laptop clock)
**Where I looked:** the pinned build image `ghcr.io/snapdragon-toolchain/arm64-android@sha256:c012b8174f41…` (v0.7; run with
`--network none --read-only`). It has Hexagon SDK **6.6.0.0** (`/opt/hexagon/6.6.0.0`) and Hexagon Tools 19.0.07.

**What I searched:**
- `incs/`;
- `rtos/qurt/computev79/include/` (v75's `qurt_hmx.h` is identical);
- the toolchain's `target/hexagon/include/`.

**Note on quoting:** the SDK has no PDF manuals, only headers and a few `.md` API notes. Several headers are marked "Confidential and
Proprietary - Qualcomm Technologies, Inc.", so the short quotes below are for us. Check the licence before any of them goes into the
paper.

**Searches that found nothing:**
- HMX on the same line as any of coheren / visib / order / drain / complet / flush / fence / barrier / sync;
- VTCM on the same line as coheren / visib / order / flush / fence / barrier.

**What is there:**
1. **`qurt/qurt_user_dma.h`: one explicit DMA completion barrier, which the backend never uses.**
   - The header: `qurt_user_dma_dmsyncht()` "Sends the DMSyncht command to the user DMA engine. Call this function to ensure all posted
     DMA memory operations are complete. This stalls the current thread until the instruction is complete and returns."
   - The matching instruction is `Rd32=dmsyncht` (`Q6_R_dmsyncht`, `hexagon_protos.h`). `dmwait`, `dmpoll`, `dmpause`, `dmresume` and
     `dmtlbsynch` are listed there with assembly syntax only, no description.
   - **What the backend does at pin-nopipe (d0449474e):** `htp/dma-queue.h` `dma_ring_pop` waits with `while (!desc->done) dmpoll();`, a
     poll of the descriptor's done bit. It defines `dmwait()` but never calls it, and it never issues `dmsyncht`.
   - **What the header does not say:** whether a descriptor's done bit means its writes to VTCM are visible to HVX loads, or only that
     the descriptor was processed. This matches the HVX PRM line S quoted above ("explicit memory synchronizations … store release or
     polling of the DMA descriptor"), which treats polling as enough without saying for what.
2. **`qurt/qurt_hmx.h`: lock and unlock only.**
   - `qurt_hmx_unlock()`: "If an HMX unit is locked by the caller thread, unlock the HMX unit and clear its accumulators". There is no
     statement that unlock waits for HMX stores still in flight. UNL's registered assumption ("release waits for the unit to drain")
     stays undocumented.
3. **`hmx_hexagon_protos.h`: 143 HMX intrinsics, given as syntax only.**
   - The output store comes in `:before` and `:after` forms (e.g. `mxmem(Rs32,Rt32):after.hf=acc`, `…:before.hf=acc`, plus `:retain`
     and `:pos` variants). Nothing says what `:after` / `:before` mean, and in particular nothing says they are ordering qualifiers.
   - The backend stores output with `mxmem(out, scale):after.hf = acc` (`htp/hmx-utils.h`, `HMX_STORE_AFTER_F16`).
   - **The `:after` question in the 11.46 spec stays open.**
4. **`HAP_compute_res.h` / `.md`:** HMX locking within the resource manager (lock / lock2 / lock3 / lock4, critical sections, preemption).
   Nothing on memory ordering.

**What this gives 11.46:**
- **One concrete instruction the backend lacks:** `dmsyncht` (or `qurt_user_dma_dmsyncht()`).
  - Where it would go: after a weight DMA is popped and before dequantization reads it. That is the `dma` hand-off, where a 100 µs wait
    removed the race on v79 (M9-S166 DMA 0 / 0) and only partly on v75 (M9-S165 DMA 1 / 3).
  - This is the "completion wait the backend lacks" case of S's 11.49 row, so the consumer-side completion-wait test can be registered
    with this instruction.
  - It covers the DMA hand-off only. Nothing in the SDK gives an HMX-store → HVX-load barrier for the output hand-off, where the wait
    fixed it on both chips.
- **I have not registered or built anything from this.** That is S's call (registration first).
