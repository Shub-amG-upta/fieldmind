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
