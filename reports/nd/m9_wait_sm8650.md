# nd module 9, amendment M9-22 / the wait test on the SM8650 (v75): report

## Status
DONE. Amendment M9-22 (`reports/nd/m9_cause_prereg.md`, committed `4e38e79` before any run).
- **Run by:** Shubham (task #7) from his laptop, 2026-11-14 19:49–22:02. Raw data on branch `sm8650-m9-22` (`258b9c4`),
  merged into `nd-paper`. The reading was applied by G.
- **Board:** SM8650 `ab8f6592`, 4 HVX threads (the default).

Synthetic plant data; only model calls run on the board; no energy figures. Data: `results/nd/m9_wait_sm8650/`.

## Builds and checks
- **W (f7a381369):** a 100 µs wait before the HMX output copy. Its v75 library was pushed: 26 files equal by sha256;
  `--version` printed f7a381369.
- **Pinned:** 99b95488c.
- **Every lane log** shows the arm's build, `hvx 4, hmx 1`, and `flash_attn = auto` (on) or `disabled` (`-fa off`), as the
  arm requires.

## Results
Llama 3.2 3B Q4_0, NPU lane, 20 agent prompts × 5 calls per arm. Order: W, Bf, B0, Wf, Wf, B0, Bf, W. 800 calls, 0 failed.

| arm | build | fused attention | bit-identical, primary | prompts varying | reply pairs differing | median call |
|---|---|---|---|---|---|---|
| **W_a** | wait | on | **100%** | 0 / 20 | 0 / 192 | 3.37 s |
| Bf_a | pinned | off | 94.3% | 1 / 20 | 4 / 192 | 4.73 s |
| **B0_a** | pinned | on | **0.18%** | 20 / 20 | 34 / 192 | 2.96 s |
| Wf_a | wait | off | 0.78% | 20 / 20 | 38 / 192 | 5.46 s |
| Wf_b | wait | off | 99.4% | 1 / 20 | 0 / 192 | 5.45 s |
| **B0_b** | pinned | on | **0.0%** | 20 / 20 | 34 / 192 | 2.96 s |
| Bf_b | pinned | off | 99.4% | 1 / 20 | 0 / 192 | 4.62 s |
| **W_b** | wait | on | **99.85%** | 1 / 20 | 4 / 192 | 3.48 s |

"Prompts varying" counts token ids, log-probabilities and the top alternatives.

## Pre-registered reading
**2, "the wait fixes v75 entirely":** both W arms ≥ 0.99 (1.000, 0.9985), with fused attention on.
- **Reading 1** ("same race, matrix-multiply part") is not met: Wf_a is 0.0078.
- **Expected (a guess):** 1. **Wrong.** The wait also removes the variation that on v75 came mostly from fused attention.

## What it means, in plain words
1. **The same fix works on the older chip.** On the SM8650 (v75), a 100 µs wait before the matrix multiply's output copy
   makes the default setting, with fused attention on, bit-identical: 100% and 99.85%, against 0.0–0.18% for the pinned
   build.
2. **So the race is the same on both chip generations,** or the wait also covers v75's fused-attention path. That is
   **not yet separated.** In m9, fused attention off removed most of v75's variation; here, fused attention on plus the
   wait removes it too.
3. **Cost on v75:** 3.37–3.48 s against 2.96 s per call (+14–18%), similar to the SM8750 (+17–19%). The fixed wait is a
   test, not the fix.
4. **Fused attention off** (pinned) is 94–99% repeatable on v75, as in m9.

## Post hoc, labelled
**Wf_a's variation is a single shift late in the session, not call-to-call jitter.**
- In all 20 prompts, passes 1–4 agree with each other and pass 5 (calls 80–99) differs, in the same way for every prompt.
- Its twin Wf_b, and both Bf arms, show no such shift.
- **The chip reached 78.3 °C by the end of Wf_a** (from 33.2 °C). A clock or thermal state change mid-session is a
  candidate, not tested.

## Verification
| step | result |
|---|---|
| ran it | 8 arms, 800 calls, 0 failed (Shubham's run); build, threads and fused-attention setting checked per lane log |
| self-tests | `bench.nd_probs` unchanged; no new analysis code |
| independent re-derivation | the shares were recomputed by G from the raw rows with `bench.nd_probs.analyse`: equal to the driver's values for all 8 arms. Prompts varying were counted separately, by pooled hashes of token, log-probability and top alternatives: this agrees (a first version without the top alternatives missed W_b's one varying prompt; corrected) |
| mutation check | not applicable (no new code) |

## Direction checks
| claim | expected | measured | |
|---|---|---|---|
| the wait makes the default repeatable on v75 | W ≥ 0.99 | 1.000, 0.9985 | OK |
| the wait costs time | W slower than B0 | 3.37–3.48 vs 2.96 s | OK |
| fused attention off is mostly repeatable (m9) | Bf high | 94.3%, 99.4% | OK |

## Disagreements recorded, not resolved
- **Wf_a (0.78%) against Wf_b (99.4%):** the pass-5 shift. Unexplained.
- **Why a wait in the matrix-multiply copy also fixes v75's fused attention:** not known.

## Blocked / needs a decision
None.

## What I could not verify
- **Whether v75's fused-attention path has its own race** that the wait happens to cover.
- **The cause of the Wf_a pass-5 shift.**
