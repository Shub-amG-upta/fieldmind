# 5 Why the answers change, and the fix (DRAFT v1, S, 2026-11-22; replaces v0 of 13 Nov)

## 5.1 What it is not
- **Not precision or the model format.** With the same weights, formats and graph, one HVX thread is bit-identical on both
  chips (m9, M9-1); the 3B at Q8_0 varies like Q4_0 and is fixed the same way (M9-S72).
- **Not a single operation.** An operation-level audit ran every backend case, including the model's largest Q4_0 multiply
  (4096 × 14336, 512 rows, 6 threads): 0 of 5,250 cases nondeterministic (M9-30); one multiply repeated 500 times at 3–8 rows:
  0 of 4,000 (M9-40). Short chains of 20 multiplies vary rarely (9 / 8,000 v75, 4 / 8,000 v79; none reproducible; M9-S49). The
  variation needs a full graph.
- **Not the obvious memory-ordering fix:** a full `syncht` at every HVX / HMX hand-off (29 → 58 in the binary) changes nothing
  (M9-16); neither does a read-back or a poll before returning (M9-23, M9-24), nor turning off operator fusion or batching (M9-31).
- **Not session age:** restarting the server does not reset it (M9-S84, M9-S103).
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
cover two requests served at once:** with `-np 2` and the 3-thread fix, v79 varies again (20 / 20 and 7 / 8 prompts, M9-S101g;
the v75 twin was void, M9-S106). [PENDING M9-S124: two separate NPU processes, both chips, with and without the fix.]
[PENDING M9-S127: the fix under stress for Qwen3-1.7B and Llama-1B.]

## 5.4 Genie and LiteRT
Their kernels are closed (QNN HTP), so the llama.cpp fix does not apply. Genie's only thread knob does not fix it (n-threads 1:
7 odd, ST-2); its variation sits above 85 °C (post hoc) but a cool hold still left 2 / 300 odd [PENDING M9-S121 B]. LiteRT exposes
no NPU setting through its Android API (checked); its variation appeared only with two processes on the NPU and not in one hotter
process (interim) [PENDING M9-S119 A2 / A3, M9-S124].
