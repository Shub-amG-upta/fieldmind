# M9-S139 — forward test of the per-token race hazard (SM8650) — report

## Status
DONE (run 2026-11-22 23:54 → 2026-11-23 02:09 laptop clock). Amendment M9-S139 (registered 22 Nov 14:32, before any call; laws frozen
in `reports/data/nd_s139_laws.json`). Llama 3.2 3B, `pin-hmxsel` at the default 4 threads; prompts: M9-S38's TEP sources cut to 250 /
500 / 1,000 / 2,000 tokens (6 sources each); arms R (HMX cap, the reference), K_a / K_b (each call starts at CPU ≤ 45 °C), W_a / W_b
(60 ST-1 warm-up calls, not counted). Every call evaluated its full prompt (lane logs: 250 / 500 / 1,000 / 2,000 tokens; prompts
rotate, so no cache reuse). Synthetic plant data not involved.

## Registered reading
**Law A (length only): "fails"** (0 of 8 cells inside the 95 % band; Spearman 0.56). **Law B (length × heat): "fails"** (0 of 8;
Spearman 0.33). P1 (clean falls with length): K no, W yes. P2 (warm ≤ cool at every length): no. Expected: "A fails on W; B ranks
the cells". **B was expected to rank them and did not.**

| cell | median start °C | clean (scorer) | law A predicted | law B predicted |
|---|---|---|---|---|
| K, 250 | 39 | 58 / 58 | 0.71 | 0.86 |
| K, 500 | 42 | 57 / 58 | 0.51 | 0.70 |
| K, 1,000 | 39 | 60 / 60 | 0.26 | 0.53 |
| K, 2,000 | 39 | 59 / 60 | 0.07 | 0.29 |
| W, 250 | 54 | 58 / 58 | 0.71 | 0.68 |
| W, 500 | 51 | 58 / 58 | 0.51 | 0.52 |
| W, 1,000 | 51 | 60 / 60 | 0.26 | 0.27 |
| W, 2,000 | 52 | **45 / 60** | 0.07 | 0.07 |

## What it means, in plain words
1. **The per-token rate fitted on agent prompts does not carry to another prompt family.** On these plant-process prompts the race is
   rare: cool calls are clean 98–100 % even at 2,000 tokens, where the law predicted 7–29 %. The agent prompts (630–815 tokens) are
   clean only about 20 % of the time on the same chip (M9-S135 / S137 D arms).
2. **Heat still matters:** warm 2,000-token calls are clean 75 %, cool ones 98 %.
3. **So "1.35 per 1,000 tokens" is a description of the agent prompts, not a law.** What makes the agent prompts so much more exposed is
   open. One structural difference, noted and not tested: the agent prompts end in a small second micro-batch (512 + 118–303 rows),
   the 500- and 1,000-token TEP prompts in one or two large ones (500; 512 + 488).
4. Consequence for the paper: §4.7's per-token rates are reported as post hoc and prompt-family specific, with this failed forward
   test stated.

## Verification
| step | result |
|---|---|
| ran the scorer | `bench.nd_s139 score … v75`: table above; the driver's own reading line agrees |
| self-tests | `tests/test_nd_s139.py` 4 passed |
| independent re-derivation | own md5 of each call's token record against R's (R: one record per prompt, 24 / 24), counting every call: K 60, 59, 60, 59 / 60; W 60, 60, 60, 45 / 60 — the scorer's counts after its first-two-calls rule; the one shortfall cell (W 2,000) is 45 in both |
| mutation check | not repeated (scorer mutation-checked when registered, 22 Nov); no code changed |

## Disagreements recorded, not resolved
- The registered expectation ("B ranks the cells") is wrong. Not adjusted; the laws are not re-fitted on this data.
- Agent prompts vs TEP prompts: about 20 % vs 98–100 % clean at similar or greater length, cause unexplained.

## What I could not verify
- Whether the prompt-family difference comes from the micro-batch split, the prompt format (chat template vs plain text), or reply
  length; M9-S140 (SM8750, G) will show whether the other chip agrees.
