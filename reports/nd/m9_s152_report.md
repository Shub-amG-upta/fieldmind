# M9-S152 — is the race a work-queue worker re-running a task? (SM8650) — report

## Status
DONE (run 2026-11-23 04:57–06:58 laptop clock). Amendment M9-S152 + note 1, registered before any call. Package `pin-wqonce`
(G's build 0bbf51190, tree efae0ed9ab52 = S's; tarball and MANIFEST checked on S's laptop). Llama 3.2 3B, 20 agent prompts × 5,
default 4 threads, date pinned. Synthetic plant data not involved.

## Registered reading
Valid: D varies (20 / 20 both), C fixes it (0 / 0), threads 4 everywhere, every arm's `nd wq:` line shows its bits (D, C 0; W 8; B 16).
**W (`ND_WQ_ONCE`): "does not fix it"** (20 / 20 prompts varying in both passes). **Counter: R = 0** (no `nd wqdup` line in any arm).
**Reading: "the work-queue re-run hypothesis is refuted".** **B (`ND_WQ_CBAR`): "a consumer-side barrier does not remove it"** (20 / 20).
The registered guess (W fixes it, B does not) was half wrong.

| arm | prompts varying a / b | text varying | clean vs C (secondary) | median call |
|---|---|---|---|---|
| D (nothing) | 20 / 20 | 7 / 5 | 16, 29 / 98 | 2.96 / 2.81 s |
| W (once) | 20 / 20 | 5 / 6 | 26, 36 / 98 | 2.82 / 2.83 s |
| B (barrier) | 20 / 20 | 8 / 7 | 25, 31 / 98 | 2.85 / 2.81 s |
| C (HMX cap) | 0 / 0 | 0 / 0 | – | 3.05 / 3.02 s |

## What it means, in plain words
1. **The thread-pool double run (PR #29606's mechanism) is not what changes the answers.** Preventing it changes nothing.
2. **A barrier where workers read DMA / HMX output does not help either**, as M9-16's producer-side barriers did not.
3. The race stays located as before (HMX matmuls, feed-forward, dequantization / output copy hand-offs) but its instruction-level
   cause is open again.
4. Post hoc: W and B arms are slightly cleaner than D (W 62 / 196, B 56, D 45); not part of the reading, not tested.

## What I could not verify
- **The counter has no positive control on the device.** R = 0 means either no double runs or a failed DSP-to-host counter path; the
  laptop simulation checked the counting logic, not the response-field path. The refutation rests on W not fixing it, which does
  not depend on the counter.
- Whether the double run happens on the device at all (it would be harmless to answers, per W).
