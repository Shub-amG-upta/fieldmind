# M9-S135 — which HMX matmuls carry the race (SM8650) — report

## Status
DONE (report 2026-11-23 00:58 laptop clock; run 2026-11-22 21:52–23:53). Amendments M9-S135 / S136 and M9-S135 note 1, registered
before any call. Package `pin-hmxsel` (commit 2e37d47f6, equal to the laptop's by sha256 on the board). Llama 3.2 3B Q4_0 (pure,
embedding Q8_0), the 20 agent prompts × 5, default 4 HVX threads, date pinned, one server per arm, cooling between arms. Synthetic
plant data. Raw data: `results/nd/m9_s135_sm8650/` (worktree nd-run14). The SM8750 twin (M9-S136) is in G's queue.

## Registered reading
Validity: (i) D varies (20 / 20 in both passes); (ii) C fixes it (0 / 0); (iii) every lane log shows "hwinfo: threads 4"; (iv) in
A and F arms the "nd hmxsel" lines show capped and uncapped weights and every capped name contains the match. No void arms.
Per class: **attn alone "does not fix it"** (share 0.0059 / 0.0019 < 0.95 in both passes); **ffn alone "fixes it"** (0 / 0).
**Reading: "the race sits in the ffn HMX matmuls".** The registered guess (FFN alone fixes it) was right.

| arm | capped HMX matmuls | varying (of 20) a / b | reply text a / b | clean vs C, a / b (secondary, note 1) | median call |
|---|---|---|---|---|---|
| D | none | 20 / 20 | 10 / 8 | 15 / 98, 19 / 98 | 2.89 / 2.91 s |
| A | attention projections (q, k, v, output) | 20 / 20 | 8 / 7 | 31 / 98, 29 / 98 | 2.84 / 2.92 s |
| **F** | **feed-forward (gate, up, down)** | **0 / 0** | **0 / 0** | **98 / 98, 98 / 98** | 2.97 / 2.97 s |
| C | every HMX matmul (the fix) | 0 / 0 | 0 / 0 | – (reference) | 3.07 / 3.02 s |

Off-reference records that recur: 0 in every arm. Capped set checked in the lane logs: in F, attention projections and the
output head (`token_embd`, tied) stay at 4 threads; in A, the feed-forward matmuls and the output head do.

## What it means
1. **The race is in the feed-forward matmuls.** With only those on one thread, all 196 calls give the fix's own answer bit for bit,
   while the attention projections and the output head still run on 4 threads. Capping attention alone leaves every prompt varying.
2. **F's answers equal C's bit for bit (98 / 98 both passes):** the partial fix returns the same race-free answer as the full fix.
3. **With M9-S137** (dequantization inline 0.20 → 0.84 clean), the race sits mainly in **the hand-off of dequantized feed-forward
   weights**: the largest multiplies (3072 × 8192 against 3072 × 3072 or × 1024 for attention), with the most weight chunks per call.
   Why size matters is not tested (see below).
4. **Cost (post hoc, medians, one run):** F 1.02× D, C 1.05× D (M9-S85: C 1.06×). A feed-forward-only fix would cost about half
   of the full fix. Not a registered measure; a cost claim needs its own run.
5. **Post hoc, not explained:** capping attention alone, which does not stop the variation, roughly doubles the clean share
   (A 60 / 196 vs D 34 / 196, Fisher two-sided p = 0.003). Either the attention matmuls carry a small part of the race, or capping
   them changes the timing the feed-forward race depends on. Neither is tested; recorded as unexplained.

## Verification
| step | result |
|---|---|
| ran the scorer | `python -m bench.nd_s135 read results/nd/m9_s135_sm8650`: validity all true, attn "does not fix it", ffn "fixes it", reading as above; hmxsel ok for A_a, A_b, F_a, F_b |
| self-tests | `tests/test_nd_s135.py` 5 passed |
| independent re-derivation | my own md5 over each call's `tokens` (sorted-key JSON; first 2 rows of each file aside), not the scorer's or `bench.nd_clean`'s code: varying prompts D_a 20, A_a 20, F_a 0, C_a 0, C_b 0, F_b 0, A_b 20, D_b 20; text 10 / 8 / 0 / 0 / 0 / 0 / 7 / 8; clean vs C 15 / 31 / 98 / 98 / 98 / 98 / 29 / 19. **Identical to the scorer and to `bench.nd_clean` (relative difference 0)** |
| mutation check | `SHARE_FAIL` 0.95 → 0.001: `test_readings` **fails** (caught), and the scorer on the real data reads attn "partly". Restored, `__pycache__` cleared, 5 pass |

## Direction checks
| claim | expected | measured | |
|---|---|---|---|
| the default varies | D ≥ 10 / 20 | 20 / 20 both passes | OK |
| the full cap fixes it | C ≤ 1 / 20 | 0 / 0 | OK |
| capping fewer matmuls costs less | A, F median ≤ C median | A 2.84–2.92, F 2.97, C 3.02–3.07 s | OK |
| capping slows calls | F, C median > D | F 2.97, C 3.02–3.07 vs D 2.89–2.91 s | OK |

## Disagreements recorded, not resolved
- A's clean share (0.31) above D's (0.17), item 5: unexplained.

## Blocked / needs a decision
- None. Follow-ups that would sharpen it (not registered, not queued; Shubham's call): (a) cap only `ffn_down` or only
  `ffn_gate+up` (one more whitelist value, a G build); (b) F under ST-1 stress and on the SM8750 (M9-S136 covers the SM8750 at
  agent prompts); (c) a registered cost run for the F-only fix.

## What I could not verify
- Only the first 48 HMX decisions are printed per server; the name rule decides every later op the same way (per-op parameters,
  checked in the source on 22 Nov), but later decisions are not seen in the log.
- Whether the KV products in attention go through HMX at these shapes is not shown in the printed lines; F's result says that
  whatever stays uncapped does not vary at these prompts.
- One model (3B), short prompts, one chip. Long prompts are M9-S143's stage test, not this class split.
- The instruction-level cause (which read of which buffer races) is still open: thread caps move timing, they do not observe the race.
