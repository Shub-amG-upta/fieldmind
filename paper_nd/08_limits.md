# 8. Limitations (DRAFT v0, 2026-11-13)

1. **One runtime.** Every NPU result uses llama.cpp's Hexagon backend (pinned build b11371), which its authors call
   experimental. We did not test Qualcomm's own runtime (QNN/Genie) or a GPU path. So the mechanism is shown for this
   backend; whether vendor runtimes share it is open.
2. **Two NPU generations, small models.**
   - **Chips:** Snapdragon 8 Gen 3 (v75) and 8 Elite (v79).
   - **Models:** 0.5–3B, 4-bit (one 8-bit arm).
   - **Coverage:** the thread switch is shown for two models (Llama 3.2 3B, Qwen3-1.7B) and, for Llama, all 100 agent
     prompts; two threads were not tested on v75.
   - **Not explained:** why some models never vary.
3. **Mechanism not identified.** We locate the variation in multithreaded HMX work but do not distinguish a varying
   reduction order from a race on shared on-chip memory. A patched kernel would settle it.
4. **Sample sizes.** Repeat tests use 20–100 prompts × 5 calls, on one boot per experiment. Temperature was controlled in
   one experiment (M9-5).
5. **Synthetic plant data.** The agent's episodes are generated, not recorded from a plant. The agent ran on a laptop with
   only model calls on the board, so per-tick timings are not board timings.
6. **The rarer failures are described, not explained.** The degenerate-token bursts and the broken phone NPU have no
   tested cause. The phone's matches a known upstream report.
7. **No energy measurements.** The boards expose no usable power reading.
8. **Pre-registration deviations.**
   - The hot two-thread arm started at 75.7 °C, not above 80 °C.
   - One expectation compared single-pair and multi-arm rates and was badly posed (m6).
   - An operation-checker repeat test was uninformative, because the tool draws new random inputs each run.

   All are reported, not tuned away.
