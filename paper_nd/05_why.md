# 5 Why the answers change, and the fix (DRAFT v1.1, S, 2026-11-22: M9-S119–S129 results in; §5.5 evidence chain, 11.6)

## 5.1 What it is not
- **Not precision or the model format.** With the same weights, formats and graph, one HVX thread is bit-identical on both
  chips (m9, M9-1); the 3B at Q8_0 varies like Q4_0 and is fixed the same way (M9-S72).
- **Not a single operation.** An operation-level audit ran every backend case, including the model's largest Q4_0 multiply
  (4096 × 14336, 512 rows, 6 threads): 0 of 5,250 cases nondeterministic (M9-30); one multiply repeated 500 times at 3–8 rows:
  0 of 4,000 (M9-40). Short chains of 20 multiplies vary rarely (9 / 8,000 v75, 4 / 8,000 v79; none reproducible; M9-S49). The
  variation needs a full graph.
- **Not the obvious memory-ordering fix:** a full `syncht` at every HVX / HMX hand-off (29 → 58 in the binary) changes nothing
  (M9-16); neither does a read-back or a poll before returning (M9-23, M9-24), nor turning off operator fusion or batching (M9-31).
- **Not session age:** restarting the server does not reset the record-level rate (M9-S84, M9-S103); it does break garbage
  bursts (M9-S129, §4.2).
- **Not the prompt template:** the template's date line is a separate effect (one reply in five), pinned in every run since 19 Nov.

## 5.2 What decides it
- **The HVX thread count.** Pre-registered sweeps, two passes each (bit-identical share, pass A / B):

| model, chip | 1 | 2 | 3 | 4 | 5 | 6 |
|---|---|---|---|---|---|---|
| Llama 3.2 3B, v75 | 100 / 100 | 86 / 84 | 46 / 33 | 0 / 0 | – | – |
| Qwen3 1.7B, v75 | 97* / 97* | 100 / 100 | 100 / 100 | 89 / 77 | – | – |
| Llama 3.2 3B, v79 | 100 / 100 | 100 / 100 | 100 / 100 | 96 / 100 | 67 / 57 | 0.5 / 0.0 |
| Qwen3 1.7B, v79 | 100 / 100 | 100 / 100 | 100 / 100 | 100 / 100 | 76 / 89 | 12 / 6 |

  (*the one first-call quirk per session, `m9_firstcall_posthoc.md`.) Adding a thread never helps; the safe count depends on chip
  and model (Llama: 1 on v75, 3 on v79).
- **The HMX matrix unit.** HMX takes a multiply only above 4 rows: with micro-batch 4 every call is bit-identical, with 5 every
  call varies, on both chips (`-ub 4` 1.000 / 1.000 vs `-ub 5` 0.004 / 0.000 on v79; 1.000 vs 0.000 on v75; M9-37, M9-S48).
  Moving the multiply off HMX removes it on v79 (m9 cause runs).
- **Timing.** A 100 µs wait before the HMX output copy makes v75 repeatable up to ~1,400-token prompts (M9-22, S50, S55), with a
  sharp threshold at 80 µs (M9-S42); on v79 it is gradual and not a fix over 300-call sessions (71 / 596 odd, M9-44). A probe of
  every output tile found **0 wrong copies in 793,810** while the share still dropped with the probe in place (M9-43, M9-S47): the
  race is timing-dependent and moves when observed. Per-layer synchronisation with a host hash hides it in short sessions only
  (M9-S75 vs M9-S78).
- **Where it starts:** 99.5 % of first differences begin in the prompt (prefill) pass, where the large multiplies run on HMX;
  about one in six to seven record differences reaches the reply text (`review_recheck_2026-11-19.md`).

**Reading.** The variation is a race in multi-threaded work around HMX: which thread reaches HMX's results when, under load and
heat. We locate it (HMX, threads above a chip- and model-specific count, the prefill pass) but do not prove the exact instruction-
level mechanism (§8).

## 5.3 The fix and its cost
| fix | v75 | v79 | v73 | cost |
|---|---|---|---|---|
| **HMX matrix multiplies on one thread, the rest at default** (`pin-hmxcap`, cap 1) | 0 / 0 varying (M9-S85) | 0 / 0 (M9-S90) | 0 (M9-S96) | **1.06× / 1.06× / 1.10×** short prompts; ~2 % over 300-call sessions (M9-S99); ~20 % on 2,500-token prompts cool, ~0 hot (`audit_2026-11-21.md` §4) |
| fewest threads (v75 1, v79 3) | holds, long prompts too (0 / 144 cells, M9-S57) | holds (0 / 1,998 in one 2,000-call session, M9-S54; 6 models to 2,500 tokens, M9-S53) | holds | 1.6–2.1× (v75, M9-S57), 1.07–1.12× (v79) |
| HMX cap at 3 threads | – | does **not** fix (18 / 18 varying, M9-S83) | – | – |
| reading-pass cap at 1 (v75) | 0 / 0 (M9-S88) | – | – | 1.11× |

The fixes hold under background CPU load (v79 0 / 596 at 108 °C, M9-49; cap 0 / 596, M9-S109; v75 4 × 0 / 298, M9-S87), with
seeded sampling (M9-S100, M9-S113), for Phi-3.5 (M9-S74, S81), for 8-bit (M9-S72), and on the newest master (M9-S59). **They do not
cover two requests served at once in one server:** with `-np 2` and the 3-thread fix, v79 varies again (20 / 20 and 7 / 8
prompts, M9-S101g; the v75 twin was void, M9-S106). **Two separate NPU servers with the fix stay exact** (v79, 0 odd in 2 × 300,
M9-S124; the v75 twin was stopped by the watchdog, no reading). **Under stress for two more models** (1,400- and 2,500-token
prompts back to back, 92–94 °C, v79): Qwen3-1.7B default 286 / 318 odd → fix 0; Llama 3.2 1B 207 / 318 → 0, no garbage with the
fix (M9-S127); on v75 the same: Qwen3-1.7B 227 / 318 → 0, Llama 3.2 1B 199 / 318 → 0, every prompt varying at the default and none
with the fix (M9-S127, v75). **CPU load at the default does not raise it** (v75, reply text 103 / 596 odd under load vs 99 / 596
quiet, p = 0.41, M9-S131).

## 5.4 Genie and LiteRT
Their kernels are closed (QNN HTP), so the llama.cpp fix does not apply. **Genie:** its only thread knob does not fix it
(n-threads 1: 7 odd, ST-2); holding every call below 80 °C cuts it 5× (10 → 2 / 300) but does not remove it (M9-S121), so the
usable mitigation is cooling, not a fix. **LiteRT:** no NPU setting is exposed through its Android API (checked); its trigger is
a second process on the NPU (M9-S119: one process 0 / 598 hot and 0 / 598 cool; two processes 65 and 49 / 598), so the
mitigation is one NPU user at a time, which an app cannot enforce from inside LiteRT (§4.4).

## 5.5 The evidence chain (11.6): what is shown, what is inferred, what is open
| step | claim | status | evidence |
|---|---|---|---|
| 1 | the variation is in the NPU path, not the model or the prompt | **shown** | board CPU, Adreno GPU, Mac Metal, LiteRT CPU 0 everywhere on the same files (ST-1, M9-S70, S107, S66); 8-bit varies like 4-bit (M9-S72) |
| 2 | it needs HMX | **shown** (both chips) | micro-batch 4 (no HMX) bit-identical, 5 (HMX) varies on every call (M9-37, M9-S48); moving the multiply off HMX removes it on v79 |
| 3 | it needs more than a chip- and model-specific number of HVX threads | **shown** | registered thread sweeps, two passes each (§5.2 table) |
| 4 | capping only the HVX threads that feed HMX is enough | **shown** (3 chips) | `pin-hmxcap` cap 1: 0 / 0 varying on v75, v79, v73 (M9-S85, S90, S96); holds under load, sampling, other models, two servers, stress (§5.3) |
| 5 | it starts in the prompt pass | **shown** | 99.5 % of first differences in prefill (`review_recheck_2026-11-19.md`) |
| 6 | it needs a full graph, not one operation | **shown** (negative) | 0 / 5,250 op-audit cases, 0 / 4,000 repeated multiplies; short chains rarely, never reproducibly (M9-30, M9-40, M9-S49) |
| 7 | it is a data race, not floating-point reordering | **supported by three lines** | (a) code: inside an HMX multiply the thread count only splits three element-wise stages (activation conversion, weight dequantization, output copy), and HMX sums k in a fixed order, so threads cannot change the arithmetic (source reading, 13 Nov, `NOVELTY_REVIEW.md` §6b); (b) data: the fix returns the default's own race-free answer bit for bit (38–40 % of default calls equal it; 1,342 / 1,344 changed calls are one-offs; `clean_answer_2026-11-22.md`, post hoc); (c) timing: a 100 µs wait before the output copy fixes v75 up to ~1,400 tokens (M9-22, S42), and a tile probe finds 0 wrong copies while the share falls (M9-43, S47), so observing it moves it |
| 8 | heat amplifies it | **shown** (both chips) | randomised blocks: v79 p = 0.005 (M9-S125), v75 p = 0.042 (M9-S130); odds × 2 per 13 °C (M9-S103) |
| 9 | which HMX matmuls carry it (attention projections or feed-forward) | **open, registered** | [PENDING M9-S135 v75, M9-S136 v79: cap only one class] |
| 10 | where exactly: which stage, which hand-off | **located mainly at dequantization (registered M9-S137); the hand-off hypothesis under test** | barriers at every producer-side hand-off do not help (M9-16), but they never sat on the threads that *read* data written by the DMA engine or by HMX; the race matches the two stages where completion is observed on one thread and the data read on others (weight dequantization, output copy), not activation conversion, where each thread fetches and reads its own data (`barrier_reading_2026-11-22.md`) M9-S137 (§5.6): no single stage removes it, weight dequantization carries most of it [PENDING M9-S143 (long prompts), M9-S148 / S151 (pairs)] |
| 11 | Genie and LiteRT share the cause | **not claimed** | closed kernels; different triggers (heat; a second process); the claim is "the Qualcomm NPU stack is not reliably repeatable under stress", not "one bug" |

**How to read it.** Steps 1–6 rest on registered contrasts with the opposite outcome on the same files, so they are the paper's
mechanism claims. Step 7 now rests on three independent lines (code, bit-level data, timing); it is still not an instruction-level proof,
because every probe that could show the racing load moves the race. Steps 9–10 are what remains; 9 is a thread-count contrast that observes nothing inside the kernels.

## 5.6 Which stage of the HMX multiply (registered, M9-S137, v75)
`pin-hmxinl` runs one stage of every HMX multiply on a single thread (inline) while the others keep the default 4 threads; Llama
3.2 3B, 20 agent prompts × 5, two passes per arm.

| inline on one thread | prompts varying (of 20), pass a / b | reply text varying | calls equal to the fix's answer |
|---|---|---|---|
| nothing (default) | 20 / 20 | 8 / 5 | 20 % |
| activation conversion | 20 / 20 | 8 / 6 | 31 % |
| **weight dequantization** | **11 / 13** | **1 / 1** | **84 %** |
| output copy | 18 / 20 | 4 / 5 | 53 % |
| all three | 0 / 0 | 0 / 0 | 100 % |
| the fix (HMX on one thread) | 0 / 0 | 0 / 0 | – |

**Reading (registered): no single stage removes it; it needs two or more inline.** Weight dequantization carries most of it, the
output copy about half of the rest, activation conversion very little, which matches the two stages where one thread observes that
the DMA engine or HMX has finished and other threads read the result. With all three stages inline the answers equal the fix's bit
for bit (98 / 98 in both passes) although the two settings split the work differently: the fix changes timing, not arithmetic.
Post hoc, the stages are not independent (one stage inline helps more than independence allows). [PENDING M9-S143: long prompts;
M9-S148 / S151: pairs of stages; M9-S138: the 8 Elite.]
