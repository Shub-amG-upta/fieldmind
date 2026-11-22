# Weakness fixes 11.1–11.4 (laptop analyses), S, 2026-11-22

## Status
DONE for 11.1–11.4 (analysis of finished runs; no board calls). Every number is from a registered run's report unless marked
post hoc; text level = reply text (the only level every runtime shares). Synthetic plant data, public prompts.

## 11.1 — Operating envelope: it varies in ordinary use, not only under our stress (answers weakness 9, "the stress looks artificial")
| condition | SM8650 (v75) default | SM8750 (v79) default | with the fix | source |
|---|---|---|---|---|
| **ordinary: the agent, 18 episodes, cool start, ~1 k-token prompts, short answers** | replies differ on **86 / 3,560 ticks (2.4 %)**; published top cause on 4 | 73 / 3,555 (2.1 %); top cause 0 | 0 / 3,560 both chips | M9-S93, M9-S95 |
| ordinary: 100 agent prompts × 3 | – | **17–18 / 100 prompts' text varies** | 0 / 100 | M9-S76 + `audit_2026-11-21.md` |
| ordinary: MMLU, one-letter answers | 4 / 300 questions | 2 / 300 | 0 | m8, M9-S65 |
| ordinary: GSM8K, 100 questions, worked answers | 77 and 99 / 1,000 pairs differ; accuracy 0.64–0.67 | accuracy **0.13–0.63**; 514 / 1,000 garbage | 0; 0.72 every pass (v79) | M9-S51, M9-41 |
| stress: ST-1 (2.5 k tokens, 300 calls back to back) | text 11 / 12 prompts, 42 / 298 odd (14 %) | text 12 / 12, 91 / 298 (31 %) | 0 | ST-1 |
| stress: hot (randomised blocks) | [PENDING M9-S130] | odd 151 / 178 hot vs 132 / 180 cool, p = 0.005 | – | M9-S125 |

**Reading.** The variation is present in ordinary use at the default: about one agent reply in 40 changes on both chips, and on
the 8 Elite 17–18 of 100 ordinary prompts change their text. Stress (long prompts, long sessions, heat, concurrency) raises it
5–15×, which is what makes it visible in benchmarks. Phones reach these conditions in normal use (sustained load heats them;
two apps can use the NPU). **For the paper:** lead with the ordinary-use numbers, then stress as the amplifier.

## 11.2 — Consequences (answers weakness 4, "so what?")
| consequence | number | source |
|---|---|---|
| **a benchmark score depends on the run** | v79 default GSM8K: 0.13–0.63 across identical passes (fix: 0.72 every pass); pass-to-pass SD 5× what independent answer changes give | M9-41, v1 §5 |
| **comparing two settings needs many runs** | ~15 passes per side to resolve a 1-point GSM8K difference; single passes put the CPU ahead in 6 / 100, tied in 29, though the 10-pass means differ by 1.2 points | m10 |
| **most changes are silent** | v75: 20 of 54 differing GSM8K replies change the final answer, none flagged (no garbage on v75); v79: without the "@" replies, 33 / 163 differing replies change the answer (15 right → wrong, 8 wrong → right) | E5 post hoc |
| **visible failures are the minority on v75, the majority on v79** | v79 GSM8K 514 / 1,000 garbage ("@", detectable); v75 0 | M9-41, M9-S51 |
| **the engineer's screen changes** | agent top cause 4 / 3,560 ticks at the default (v75); with a model-wins merge rule 13 ticks, 4 of them right ↔ wrong | M9-S93, m6 |
| **safeguards do not catch it** | re-ask policies change 1–6 decisions; checks catch failed calls, not well-formed different answers | M9-S68 |
| **averaged metrics hide it** | perplexity within 0.01 % across runs whose chunks differ | M9-S108, S112 |
| [PENDING M9-S128] | the agent under stress (hot, back to back) | – |

**Reading.** The damage is (1) unreliable benchmarks and A/B comparisons, (2) silent answer changes that a checker cannot see,
and (3) a small but real effect on an agent's published decisions that grows if the model is given more authority.

## 11.3 — One cross-runtime table in matched units (answers weakness 1, "just a llama.cpp bug?")
Share of calls whose **reply text** differs from the prompt's most common reply, under each runtime's hardest stress:
| runtime on the device | trigger found | text-level odd calls | fix | source |
|---|---|---|---|---|
| **llama.cpp NPU, 8 Elite (v79)** | multi-threaded HMX work; heat amplifies (causal) | **91 / 298 (30.5 %)** + garbage bursts | HMX on 1 thread (1.06×) or 3 threads; restart breaks garbage bursts (0.255 → 0.030) | ST-1, M9-S90, M9-S125, M9-S129 |
| **llama.cpp NPU, 8 Gen 3 (v75)** | same | **42 / 298 (14.1 %)** | HMX on 1 thread (1.06×) | ST-1, M9-S85 |
| llama.cpp NPU, 8 Gen 2 (v73, retail phone) | same, weak (chip ≤ 65 °C) | 1 / 298 (0.3 %) | cap (1.10×) | ST-1, M9-S96 |
| **Qualcomm Genie, v79 (1B)** | heat above ~85 °C (post hoc); not only heat (cool hold 2 / 300) | ~89 / ~2,100 (≈ 4 %) | none (closed kernels; n-threads 1 does not fix) | ST-1, ST-2, M9-S121 |
| Qualcomm Genie, v75 (3B) | – | ~1 / ~1,800 | – | ST-1, ST-2 |
| **Google LiteRT NPU, v75 and v79** | **two processes sharing the NPU** (registered; one process holds hot) | **42 / 1,192 (3.5 %), 36 / 1,196 (3.0 %)**; also on plain GSM8K prompts (12 + 32 odd) | one process at a time | M9-S117, M9-S119, M9-S120b |
| board CPU, Adreno GPU, Mac Metal, LiteRT CPU | – | 0 everywhere | – | ST-1, M9-S70 / S107, M9-S66 |
| **Apple Neural Engine** (full Llama 1B) | – | **0 / 8,072** (ST-1a 2,100 + ST-1a2 5,972) | – | ST-1a, ST-1a2 |
| **Intel Meteor Lake NPU** (Llama 3B) | – | **0 / 3,900** incl. 101 °C and two NPU processes | – | ST-1i, ST-1i2, ST-1i3 |

**Reading.** Every runtime on the Qualcomm NPU changes answers under some stress, by three different triggers (thread race,
heat, concurrency); no non-Qualcomm NPU and no CPU / GPU does, including Intel's NPU with two processes and at 101 °C. The
argument against "just a llama.cpp bug": Qualcomm's own runtime and Google's runtime vary on the same NPU, and the same stress
leaves other vendors' NPUs exact. The honest limit: the three triggers differ, so the claim is "the Qualcomm NPU stack is not
reliably repeatable under stress", not "one bug everywhere". [PENDING M9-S123: MediaTek and Google Tensor.]

## 11.4 — Novelty (answers weakness 1)
Searches 22 Nov (web summaries, not full reads; adds to `paper_nd/NOVELTY_REVIEW.md` of 13 Nov): no paper or issue measuring
run-to-run repeatability on phone NPUs was found; the nearest are GPU studies (Yuan et al., NeurIPS 2025: configuration
changes, not repeated runs of one configuration) and llama.cpp HMX commits that fix wrong-output corner cases (e.g. a NaN case
for gemma on v79), not run-to-run variation.
| already known (cite prominently) | what we add |
|---|---|
| llama.cpp #29977 (v81 logits differ run to run; "fixed" by #30067) | the #30067 fix does not remove it (m3, m4) |
| llama.cpp #26759 (v75 HMX fused-attention race in the op checker; partly fixed by #27042) | the race reaches **answers**, in full models, at default settings, on three generations; it needs a full graph (single ops 0 / 5,250) |
| GPU nondeterminism comes from batching; "fixed shape ⇒ deterministic" (Thinking Machines) | **contradicted on the NPU:** fixed shape, one request, still varies; it follows the HVX thread count |
| GPU run-to-run variation (Yuan et al., Atil et al.) | the first **controlled, pre-registered phone-NPU measurement** with CPU / GPU / Metal / two non-Qualcomm NPU controls |
| – | **a cheap fix with measured cost** on three chips (1.06–1.10×) holding under load, sampling, other models, two processes |
| – | **three runtimes, three triggers** on the same NPU; heat shown causal by randomisation |
| – | **consequences for agents and benchmarks**, level by level |
| – | a released **stress protocol and phone checker**; a margin-based flag that catches 42–91 % of changes at a 20 % re-ask budget on v75 (forward-tested; 25–35 % on v79, where garbage dominates: it fails the registered bar there, M9-S126) |

## Verification
| step | result |
|---|---|
| ran the analysis | tables assembled from the cited reports; nothing recomputed except below |
| independent re-derivation | the agent's 86 / 3,560 changed replies (M9-S93) recounted tick by tick from `ticks_D_a_D_b.json` (aligned ticks with `reply` differing): 86, equal to `bench.nd_decisions`' summary; ST-1 SM8650 42 / 298 re-derived from raw on 22 Nov (full review) |
| self-tests / mutation | no new code |

## What I could not verify
- The two web searches read result summaries only; a full related-work pass before submission is still needed.
- Genie's call counts are approximate (~2,100 / ~1,800, from the stress tables).
- E5's answer-change counts are post hoc.
