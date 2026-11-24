# 5 Why the answers change, and the fix (DRAFT v1.2, S, 2026-11-24: §5.5 evidence chain updated to M9-S173 pass a; 11.47)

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

### Cost of every mitigation, per call (weaknesses #8 and #9; S, 2026-11-24)
Energy is the fuel gauge's reading per call, as read (E1–E3); time is the median call. Ratios are against the default on the same chip.

| mitigation | removes it? | v75 time | v75 energy | v79 time | v79 energy | source |
|---|---|---|---|---|---|---|
| **HMX matrix multiplies on one thread (the fix)** | yes, both chips | ×1.08 | **×1.07 / ×1.11** | ×1.05 | ×1.01 / ×1.32 | M9-S144, M9-S145 |
| fewest threads overall (v75 1, v79 3) | yes, both chips | ×1.96 | ×1.85 / ×1.90 | ×1.10 | ×0.87 | energy_threads (v75), M9-36 (v79) |
| 100 µs wait before the output copy | yes at 100 calls (M9-S165 / S166); erodes over long warm sessions (M9-44, v79) | ×1.17 | ×1.13 / ×1.16 | ×1.20 | – | energy_fix (v75), M9-S166 |
| synchronous loop (`ND_NOPIPE`) | no (v75 partly, v79 not) | ×1.01 | – | ×1.00 | – | M9-S171, M9-S173 |
| synchronous loop + output wait | yes over 300 warm calls, both chips | ×1.10–1.13 (first 98 calls of each arm; whole-arm medians ×1.13–1.16) | – | ×1.08 | – | M9-S173 |
| detect and switch (canary pair every 20 calls, then the fix) | yes after the switch (0 varying), switch at the 2nd–3rd check; the canary can miss | +2 calls per 20 (×1.10) + the fix | – | same | – | M9-S162, M9-S170 |
| re-ask the riskiest 20 % (margin flag) | catches 42 % / 91 % of changes on v75; 25–35 % on v79 | ×1.20 calls | ≈ ×1.2 | ×1.20 | ≈ ×1.2 | M9-S126 (derived: one extra call each) |
| majority vote of 3 runs | no (GSM8K vote ≤ +0.02 on v75) | ×3 | ≈ ×3 | ×3 | ≈ ×3 | §6, 4.3 analysis |
| **per correct GSM8K answer** | – | – | – | default costs ×1.43 time and ×1.53 energy vs the fix (a garbage burst in one pass) | | M9-S149 |
| the DMA completion barrier (`dmsyncht`) | not testable: the server aborts on the first prompt on both chips (`dspqueue_read failed: 0x2e`, 0 / 100 answered); arm void | – | – | – | – | M9-S174 (v75, v79) |

**Reading.** The thread cap is the cheapest full fix: about 5–8 % more time and 1–32 % more energy per call (fuel gauge), and on the
8 Elite it is cheaper than the default per correct answer, because the default's garbage bursts waste whole replies. Every other full fix
costs more (fewest threads ×1.96 time on v75; a wait ×1.17–1.20) or leaks when the chip is hot (a wait alone). Re-asking and voting
cost 20 % to 3× and do not remove it. Detection plus the cap costs ~10 % extra calls and is the option when the cap cannot be set
by default.

## 5.4 Genie and LiteRT
Their kernels are closed (QNN HTP), so the llama.cpp fix does not apply. **We found no fix for either:** we could only test the levers an app can reach, and a real fix needs the vendors' code. This is a limit of access, not of effort: both ship as closed binaries that we could observe but not inspect, patch or rebuild. **Genie:** its only thread knob does not fix it
(n-threads 1: 7 odd, ST-2); holding every call below 80 °C cuts it 5× (10 → 2 / 300) but does not remove it (M9-S121), so the
usable mitigation is cooling, not a fix. **LiteRT:** no NPU setting is exposed through its Android API (checked); its trigger is
a second process on the NPU (M9-S119: one process 0 / 598 hot and 0 / 598 cool; two processes 65 and 49 / 598), so the
mitigation is one NPU user at a time, which an app cannot enforce from inside LiteRT (§4.4).

## 5.5 The evidence chain (11.6): what is shown, what is inferred, what is open
By *timing margin* (step 13) we mean the slack in the relative timing of units, not a circuit guardband. <!-- source: rw_part6 "What it means" 4 (R9) -->

| step | claim | status | evidence |
|---|---|---|---|
| 1 | the variation is in the NPU path, not the model or the prompt | **shown** | board CPU, Adreno GPU, Mac Metal, LiteRT CPU 0 everywhere on the same files (ST-1, M9-S70, S107, S66); 8-bit varies like 4-bit (M9-S72) |
| 2 | it needs HMX | **shown** (both chips) | micro-batch 4 (no HMX) bit-identical, 5 (HMX) varies on every call (M9-37, M9-S48); moving the multiply off HMX removes it on v79 |
| 3 | it needs more than a chip- and model-specific number of HVX threads | **shown** | registered thread sweeps, two passes each (§5.2 table) |
| 4 | capping only the HVX threads that feed HMX is enough | **shown** (3 chips) | `pin-hmxcap` cap 1: 0 / 0 varying on v75, v79, v73 (M9-S85, S90, S96); holds under load, sampling, other models, two servers, stress (§5.3) |
| 5 | it starts in the prompt pass | **shown** | 99.5 % of first differences in prefill (`review_recheck_2026-11-19.md`) |
| 6 | it needs a full graph, not one operation | **shown** (negative) | 0 / 5,250 op-audit cases, 0 / 4,000 repeated multiplies; short chains rarely, never reproducibly (M9-30, M9-40, M9-S49) |
| 7 | it is a data race, not floating-point reordering | **supported by three lines** | (a) code: inside an HMX multiply the thread count only splits three element-wise stages (activation conversion, weight dequantization, output copy), and HMX sums k in a fixed order, so threads cannot change the arithmetic (source reading, 13 Nov, `NOVELTY_REVIEW.md` §6b); (b) data: the fix returns the default's own race-free answer bit for bit (38–40 % of default calls equal it; 1,342 / 1,344 changed calls are one-offs; `clean_answer_2026-11-22.md`, post hoc); (c) timing: a 100 µs wait before the output copy fixes v75 up to ~1,400 tokens (M9-22, S42), and a tile probe finds 0 wrong copies while the share falls (M9-43, S47), so observing it moves it |
| 8 | heat amplifies it | **shown on both chips (registered)** | randomised blocks: v79 p = 0.005 (M9-S125); v75 p = 0.042 (M9-S130), p = 0.116 (M9-S150, registered "no heat effect"), then the powered run M9-S167: hot 464 / 478 vs cool 423 / 480 odd, **p = 5 × 10⁻⁸** (first 4 calls of each block, registered secondary: p = 8 × 10⁻¹⁴). Post hoc, the "cool" blocks stay cool for only ~4 long prompts: on those calls cool vs hot is 0.52 vs 0.84, 0.47 vs 0.83, 0.63 vs 0.90 odd (p 0.0001, 0.00006, 0.0007), and the odds rise × 1.9–2.8 per 10 °C (`rawdata_review_2026-11-23.md` §2). M9-S167 tested this as its registered secondary (above). |
| 9 | which HMX matmuls carry it | **shown, chip-specific** | v75: the feed-forward matmuls (M9-S135); v79: both classes are needed and the remainder lies outside the ffn and the output head (M9-S136, M9-S157: token_embd 20 / 20, ffn + token_embd 5 / 6 varying) |
| 10 | which stage of the multiply | **shown (pairs)** | one stage on one thread: v75 none (M9-S137, S143), v79 the output copy (M9-S138); **dequantization + output copy together on one thread remove it on both chips** (M9-S148, M9-S151; on v79 also activation + output, not activation + dequantization) |
| 11 | which hand-off | **shown by placement** | one 100 µs wait per arm (M9-S165 v75, M9-S166 v79): **before the output copy 0 / 0 on both chips**; after the DMA and after dequantization 1–3 prompts on v75, 0–1 on v79; on the HMX thread before `done` 4 / 2 on v75, 0 / 0 on v79; once before the loop and an HMX release-and-retake do nothing (20 / 20, both chips). Registered: v75 "one hand-off: output"; v79 "several hand-offs: a timing effect" |
| 12 | what it is not | **refuted (registered)** | a work-queue worker running a task twice (M9-S152 / S153 W arms; the counter works on both chips, M9-S158); a missing barrier on the producer side (M9-16) or the consumer side (M9-S152 / S153 B arms); the pipelined overlap of HMX and HVX work as the sole cause (M9-S171: synchronous loop 2 / 4 varying on v75, 17 / 16 on v79; over 300 warm calls on v75 16 / 20 in pass a and 20 / 20 in pass b, M9-S173 (74 of 298 calls odd in pass b)); the idle HMX thread's HVX release (M9-S171, 20 / 20 both chips); an HMX unlock (M9-S165 / S166); overlapping buffers (the layout code allocates every live buffer separately) |
| 13 | it is a timing margin that heat erodes | **margin inferred, not observed; a relation of temperature and wait to the change rate forward-tested on both chips (M9-S172), constants per chip (M9-S176 "partly")** | a fresh session on a cool chip gives the race-free answer on 75–100 % of its first 20 calls, then it switches on within 20–60 calls (both chips, 11 arms); shorter waits fail earlier as the chip warms (wait sweep M9-S42); 100 µs held over 300 calls on v75 (M9-S55) but not on the hotter v79 (M9-44) (post hoc, `rawdata_review_2026-11-23.md`). **M9-S172 (v75, registered): logit P(changed) = 0.80 + 2.00·(T − 60 °C)/10 − 5.91·wait/100 µs, fitted on pass a, predicted every pass-b arm: changed calls 38 vs 26 observed (100 µs), 165 vs 177 (60 µs), 249 vs 251 (30 µs), 286 vs 277 (0 µs) — "the margin law holds forward"** (2 of 4 arms within the 15-call tolerance rather than 2 SD); 8 Elite: holds forward, 4 of 4 arms within 2 SD alone (§4.7) |
| 14 | the instruction | **open** | which completion wait or fence the backend lacks needs the Hexagon HMX / VTCM ordering rules (task 11.49); every probe that could observe the late write moves the race; the one documented candidate we could build, a DMA completion barrier (`dmsyncht`) after every DMA completion poll, is **not testable**: the server aborts on the first prompt on both chips (M9-S174, `dspqueue_read failed: 0x2e`; QuRT's own `dmsyncht` wrapper is a kernel call, not the bare instruction) |
| 15 | Genie and LiteRT share the cause | **not claimed** | closed kernels; different triggers (heat; a second process); the claim is "the Qualcomm NPU stack is not reliably repeatable under stress", not "one bug" |

**How to read it (v2, S, 2026-11-24 ~04:00).** Steps 1–6 and 9–12 rest on registered contrasts with the opposite outcome on the same files. Together they
locate the race at the **cross-thread hand-offs inside the HMX chunk loop**: an HVX thread reads data that the DMA engine, HMX or another HVX thread
wrote moments earlier, and the answer depends on whether that write has landed. Every working fix either adds time at a hand-off (a wait) or leaves
fewer threads to consume at once (one thread, the cap), and heat is inferred to erode the slack between units (step 13, inferred). What is not shown is the
instruction (step 14): the mechanism is **located and characterised, inferred at the level of "late-landing write", open at the instruction level**.
Two post hoc results (§5.7) fit the reading: a longer wait makes the disturbance smaller, not only rarer, and changed calls run about
1 % slower than race-free calls with the same tokens at the same temperature.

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
Post hoc, the stages are not independent (one stage inline helps more than independence allows). Since then: on long prompts v75 still
has no single stage (M9-S143); on v79 the output copy alone removes it (M9-S138); dequantization + output copy together remove it on both chips
(M9-S148, M9-S151), see §5.5 steps 10–12.

## 5.7 What the race does to the answers and the numbers (post hoc, S, 2026-11-24; registered tonight as M9-S175 S1–S3)
All of this section is post hoc on existing rows (`rawdata_review_2026-11-24.md`; 22 runs with a fix arm, Llama 3.2 3B, 20 agent prompts,
2,396 default calls on the 8 Gen 3 and 1,554 on the 8 Elite). Three of its four results were then registered as secondaries of M9-S175 (a fresh 8 Gen 3 session), and **all three held**: S1 "repeatable", 118 of
131 changed answers (0.90) were alternatives already seen in earlier runs; S2 "the wait shrinks the disturbance", smaller at 60 µs than at no wait on
19 of 20 prompts (median ratio 0.87); S3 "changed calls are slower", +1.3 % (t = 7.1, 1,896 calls).

| what | 8 Gen 3 (v75) | 8 Elite (v79) | reading |
|---|---|---|---|
| fix's answer per prompt, across runs | identical in every run (64 prompt × chip references) | same | the fix is a stable reference |
| fix's answers equal across chips | 17 of 20 prompts | | |
| changed answers (token ids) / distinct | 379 / **42** | 109 / **31** | a few alternatives, not noise |
| share of changes taken by each prompt's top alternative | 0.68 | 0.66 | |
| runs (days) in which the top alternative recurs | 7–11 | 3–9 | repeatable |
| alternatives that also occur on the other chip | 16 of 42 | | shared |
| disturbed calls with a unique first-token top-20 vector | 1,965 of 1,965 | 934 of 934 | the numbers vary continuously |
| size of the disturbance (max \|Δ log-prob\| over the first token's top 20), median / p90 | 0.042 / 0.081 | 0.042 / 0.085 | same size on both chips |

**The answers.** The race does not produce broken answers. It flips near-ties (§4, the margin result) to one of a few alternatives that the
same model also gives on other days and, for 16 of 42, on the other chip. On the three prompts where the two chips' fix answers differ, the
race moves one chip to the other chip's answer (prompt 2: all 15 changes on the 8 Elite give the 8 Gen 3's answer). So the variation is of
the same kind as the difference between two correct devices, but which answer you get depends on the chip's temperature at that moment.

**A longer wait shrinks the disturbance, not only its frequency (8 Gen 3, M9-S172).** Within each prompt, the median size of a changed
call's disturbance under a 60 µs wait is 0.80 of its size without a wait (smaller on 18 of 20 prompts); by a second measure (mean
|Δ log-prob| of the chosen token over the first 5 matching tokens) 0.68, again 18 of 20. Heat raises it slightly (the hotter half of each
arm 1–9 % larger). This fits a consumer that reads a buffer while part of it is still being written, the wait letting more of it land,
better than a single all-or-nothing missing instruction. It is a hint, not a test: which output elements differ was not measured
(planned: an element-dump build, G, after M9-S175).

**Changed calls run slower.** Same prompt, same tokens, same arm: changed calls take 4.1 % longer at the median (508 of 580 groups, 18 runs,
both chips). Most of that is heat and call position; with per-call temperature (M9-S172, 1,872 calls, fixed effects per prompt, token
sequence and arm), changed calls are still **+1.0 % (s.e. 0.17)** slower. The race happens on calls where something ran a little late,
as a timing race should. As a detector it is useless (AUC 0.56).
