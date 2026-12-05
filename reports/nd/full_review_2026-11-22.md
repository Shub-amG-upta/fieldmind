# Full review, 22 Nov 02:50: every claim re-checked against the data, and what is new (S)

Scope: the nondeterminism (ND) paper on `nd-paper` (both QIDK boards SM8650 / SM8750, the OnePlus SM8550 phone, G's Mac M5,
Aarav's Intel Meteor Lake laptop), with the claims as they stand in `paper_nd/00_abstract.md` v2.1 (21 Nov), the findings map,
the engine table and the 19–21 Nov reviews, plus everything that landed tonight (M9-S116 both chips, M9-S117 both chips, M9-S118
SM8650, ST-1i2, the v2 prediction analysis, and seven SM8650 data folders that had never been pushed). Agent-paper branches are
covered at the end. **Verified** = re-derived from raw data or logs in this sweep, or read from a registered result;
**speculative** = post hoc, one observation, or not yet tested. Synthetic plant data; no energy numbers are new here.

## Summary (read this first)
1. **The core result stands and got broader.** llama.cpp's Hexagon NPU path changes answers at default settings on all three
   Qualcomm chips; fewer threads / the HMX-only cap remove it on all three (verified, registered). **New tonight:** Google's
   LiteRT on the same Qualcomm NPU also changes answers under the hardest stress, on both boards (registered, M9-S117), so three
   runtimes on the Qualcomm NPU now vary (llama.cpp, Genie, LiteRT). Every non-NPU path and both non-Qualcomm NPUs repeat.
2. **Seven abstract statements need correcting** (§2): three numbers are SM8750-only but read as general; "the trigger is heat"
   is overstated (the stock default varies on a cool chip too; LiteRT's variation does not follow heat at all); "non-Qualcomm
   paths" wrongly includes the boards' own (Qualcomm) CPU and GPU; "perplexity identical to four decimals" is off by one in the
   fourth decimal; "no fix covers two requests" rests on one chip.
3. **Two earlier claims are wrong** (verified): "'@' garbage only at 6 threads on v79" (18 garbage runs at 5 threads on long
   prompts, M9-S116), and v1's "the prediction law gets the rate within 0.01–0.04 out of sample" (1.6–5× low on a new prompt
   family, registered M9-S116).
4. **Strongest new leads:** (a) **concurrency** may be a cross-runtime trigger (llama.cpp `-np 2` varies even with the fix;
   LiteRT varies only in the two-process tier) — M9-S119 tests it tonight; (b) the v2 prediction law **picks out which replies
   will change** (AUC 0.82–0.90 within a length, post hoc; registered forward test M9-S122 queued); (c) **garbage arrives in
   bursts** (P(next garbage | garbage) 0.74–0.89), which argues for a restart, not a retry, after a garbage reply.
5. **Biggest weaknesses:** the "non-Qualcomm NPUs repeat" half of the story has never been tested hot (Apple ST-1a2 and Intel
   ST-1i3 pending); perplexity "does not move" was never measured on a hot chip on either board; the LiteRT–llama.cpp comparison
   is confounded by reply content (LiteRT continues the filler, llama.cpp answers); M9-S120's prompts produce empty replies.
6. **Data hygiene:** seven SM8650 result folders behind the engine table (ST-1, ST-2, M9-S97 1B, M9-S108, M9-S106/S112/S113)
   existed only on S's laptop until tonight; all pushed and checked identical, and the ST-1 SM8650 row re-derives exactly.

## 1. Claims that hold (re-checked)
| # | claim | chips | how sure | check done in this sweep |
|---|---|---|---|---|
| H1 | llama.cpp NPU default varies; CPU, GPU hold (ST-1: v75 12 / 12 prompts, 285 odd, text 11 / 12, 42; cap and 1 thread 0) | v75, v79, v73 | **verified, registered** | ST-1 SM8650 recomputed from the just-pushed raw (`st1_sm8650/D,C,T.jsonl`): identical to the engine table |
| H2 | Fewer threads / HMX-only cap at 1 remove it; cap costs 1.06× (v75, v79), 1.10× (v73) | all three | **verified, registered** | read from M9-S85 / S90 / S96 |
| H3 | The fix holds under CPU load | v75, v79 | **verified, registered** | M9-S87 SM8650 log: L_a, L_b, Q_a, Q_b each 0 / 298 odd (1 thread); M9-49 / M9-S109 v79 0 / 596 |
| H4 | The fix holds with seeded sampling | v75, v79 | **verified** | M9-S113 SM8650: cap 0 / 0; the 1-thread arms' only odd call is prompt 18's **first occurrence** (row 18) in both sessions, text unchanged = the known deterministic first-call quirk (`m9_firstcall_posthoc.md`), not run-to-run variation |
| H5 | The fixed agent repeats every decision (0 / 3,560 ticks) | v75 (1 thread), v79 (3 threads) | **verified, registered** | read from M9-S93 / S95 |
| H6 | Qualcomm Genie: v79 1B varies under stress (89 odd in ~2,100), v75 3B almost never (1 in ~1,800); 88 / 89 odd calls above 85 °C | v75, v79 | **verified counts; the 85 °C reading is post hoc** | ST-2 SM8650 raw now pushed; M9-S121 (registered) tests "cool fixes Genie" |
| H7 | Non-NPU paths repeat everywhere: board CPU and GPU, Mac Metal / CPU, LiteRT CPU | all | **verified, registered** | – |
| H8 | Apple Neural Engine (full Llama 1B, 2,100 calls) and Intel NPU (Llama 3B, 2,700 calls incl. ST-1i2) repeat | Mac, Intel | **verified, registered — but never hot** | ST-1i2: its "hot" arm was not hot (watchdog); S_b 1.75× slower after a reboot with identical answers |
| H9 | Perplexity hides it: values agree across runs whose chunks differ | v75, v79, v73 | **verified, but cool / warm only** | M9-S108 SM8750 default runs ended ≤ 60 °C; M9-S112 SM8650 "hot" runs peaked at 51.9 °C (below v75's ~60 °C onset): hot perplexity untested on both chips |
| H10 | Answers change more with longer answers (MMLU 2 / 300 questions, agent ~2 % of ticks, GSM8K 13–63 % accuracy on v79) | v79 (GSM8K), both | **verified** | – |
| H11 | LiteRT on the Qualcomm NPU varies under VERY HARD, holds in ordinary use, LITE and MEDIUM | v75, v79 | **verified, registered** (new) | odd calls recounted from raw by a second script: 22 + 20, 20 + 16 |

## 2. Claims to correct (all verified)
| # | where | statement now | what the data say | correction |
|---|---|---|---|---|
| W1 | abstract | "numbers change on 90–94 of 100 agent prompts and the reply text on 17–18" | M9-S76 is **SM8750 only** | say "on the 8 Elite"; the SM8650 counterpart is m1 (47 / 100 requests vary, same pinned build, 9 Nov, date not yet pinned) |
| W2 | abstract | "identical GSM8K runs score between 13 % and 63 %" | M9-41 is **SM8750**; SM8650 0.64–0.67 (M9-S51) | name the chip, give both |
| W3 | abstract | "long prompts turn into garbage tokens" | garbage only ever seen on **v79** (never on v75) | name the chip |
| W4 | abstract | "The trigger is heat, not session age" | heat **raises** it (v79 ×2 odds per 13 °C) but the **stock default varies on a cool chip** (M9-5: 7 / 20 prompts at a cool start; M9-S103: 0.23–0.27 odd at 35–38 °C; M9-S116: the first pass of sessions that started at ~38 °C already has odd calls); "clean when cool" holds for the partly fixed 75 µs build (M9-S84); **LiteRT's variation does not follow heat** (flat by thirds; SM8750 17 °C hotter, same rate) | "heat amplifies it; cooling cuts it by two thirds (stock v79) or removes it (partly fixed builds)"; keep "not session age" (restarts do not help, M9-S84 / S103) |
| W5 | abstract | "Every non-Qualcomm path we tested repeats exactly: the boards' CPU and GPU, …" | the boards' CPU and Adreno GPU **are Qualcomm** | "every non-NPU path, and both non-Qualcomm NPUs, repeat"; add LiteRT NPU to the Qualcomm side |
| W6 | abstract | "perplexity is identical to four decimals" | SM8650 3B: D_b 11.8343 vs F 11.8344; M9-S112 H4 11.8345 | "agrees within 0.01 %" |
| W7 | abstract | "no fix covers two requests served at once" | v79 only (M9-S101g); the v75 twin M9-S106 was void (all calls timed out) | "on the 8 Elite" |
| W8 | `review_full_2026-11-19.md`, TASKS #2, v1 §3 | "'@' only at v79 ≥ 6 threads"; "0 / 4,000 at 1–5 threads" | M9-S116 v79 **5 threads: 18 garbage runs of 800** ("@@@@…", non-finite log-probabilities), on 480–2,500-token prompts; the 0 / 4,000 came from a different, earlier run (its prompt lengths not re-checked here) | "garbage at 5 threads too on long prompts; 3 threads (and the cap) never" |
| W9 | `prediction_formulas_2026-11-21.md` | "predicts each setting's rate out of sample within 0.01–0.04" | true within a prompt family only; registered M9-S116 on a new family: 1.6–5× low | replaced by v2 (§3) |
| W10 | `FINDINGS_MAP.md` (14 Nov) | "a 100 µs wait makes every call bit-identical" | superseded long ago: not a fix on v79 over 300 calls (M9-44, 71 / 596), v75 partial beyond ~1,400 tokens (M9-S50) | mark the map as superseded (it predates 15 reports) |

## 3. New since the abstract (ranked by impact on the paper, then certainty)
| rank | item | type | status | impact |
|---|---|---|---|---|
| 1 | **LiteRT on the Qualcomm NPU varies** in VERY HARD on both chips (3.5 % / 3.0 % of calls, 11–14 of 20 prompts), holds otherwise | finding | **verified, registered** | **high**: a third runtime on the same NPU; the "it's llama.cpp's bug" reading no longer covers everything |
| 2 | **Same tiers on llama.cpp (Gemma 3 1B): 1 odd in 598** in VERY HARD (Fisher p = 6e-7 vs LiteRT), 0 in LITE / MEDIUM | finding | **verified, registered** ("both vary"), **confounded**: LiteRT's Gemma continues the filler (90–100 % of replies), llama.cpp's answers the maths (100 %) | high once the confound is removed (M9-S120b proposed) |
| 3 | **Concurrency as the shared trigger** (llama.cpp `-np 2` varies even with the fix; LiteRT only in its two-process tier; LiteRT not heat-driven) | cause | **speculative**; M9-S119 (running) separates one process / heat held down / two processes | **high** if it holds: a cross-runtime cause with a simple rule (one NPU session at a time) |
| 4 | **v2 prediction law** (fitted to flips): rate within 1–6 % inside a prompt family; on a new family 26–48 % low, but **which replies change: AUC 0.82–0.90 within a length**; settings ranked 4 / 4 | method | **post hoc**; registered forward test M9-S122 queued (both chips) | medium–high: a formula plus a usable risk flag |
| 5 | **Garbage bursts**: P(garbage | previous garbage) 0.74–0.89 vs 0.004–0.03 after a clean call (3 data sets; ST-1 an exception, 1×) | finding | **verified** counts; the slow pass-level swings at constant 95 °C (GSM8K 0.10–0.81) **unexplained** | medium: explains why session garbage rates differ 3×; suggests restart-not-retry (fix lead, untested) |
| 6 | **Why the v1 law missed** (heat ruled out, reference run ruled out, noise transfer not the cause; the noise-fitting step was) | method | **verified** | medium (methods paragraph; a negative result reviewers like) |
| 7 | **Gemma 3 1B is nearly immune on llama.cpp** (m1b 0 / 4,500; M9-7 replies 0 / 200; M9-S118 1 / 598 hot) while Llama 3B varies; consistent with margins (Gemma's median top-1 / top-2 gap 4.15 nats, M9-7) | finding | **verified counts; the margin explanation is speculative** (v2 law would quantify it) | medium |
| 8 | **LiteRT heats the SM8750 to 105 °C within ~90 s** (LITE), against ~80–83 °C for llama.cpp NPU runs on that board | finding | **verified** (G's temperature log) | low–medium (thermal / energy angle) |
| 9 | **Silent NPU hangs on the SM8750 when hot**: llama-server stops answering (`/health` ok, no tokens) right after a peak above 100 °C, twice (M9-S115 3B F_b; M9-S118 MEDIUM after 49 calls at 103.1 °C); a third failure mode beside changed answers and garbage | finding | **verified** (logs), 2 cases, one board | medium: an agent's watchdog has to catch it; M9-S118 note 1 adds a restart guard |
| 10 | **Intel NPU output unchanged across a 1.75× speed change** (ST-1i2 S_b after a reboot) | finding | **verified**, cause of the slowdown unexplained | low–medium: a contrast with Qualcomm, where timing changes output |

## 4. Negative results and failed steps (all to be reported, not hidden)
- **M9-S116** (registered): v1 rate 1.6–5× low; only 1 / 4 arms within tolerance.
- **v2 one-constant recalibration** on the 2-run reference session: fails (0–9 flips are too few).
- **The burst law does not explain GSM8K's pass-to-pass spread** (predicts SD 0.044–0.048 vs 0.16).
- **M9-S120 as registered** (Gemma chat markers in the raw prompt): the smoke reply is empty (0 pieces, 381 ms); the arm will
  most likely read "no reading". Cause not known (runtime tokenizer or an implicit template).
- **M9-S112** (hot perplexity, v75): never hot (≤ 51.9 °C); **ST-1i2's hot arm** was not hot; **M9-S106** void (timeouts);
  M9-S104, M9-S105, M9-S98, M9-S111 no reading (from earlier reports); LiteRT GPU unreachable on v79; ST-1r (Galaxy S26)
  stalled at upload.

## 5. Where the paper is weak (ranked)
1. **The non-Qualcomm contrast is untested hot.** Intel repeated with its CPU at 41–87 °C, Apple's temperatures were not reported as hot; the Snapdragon variation
   is largest when hot. Until ST-1a2 and ST-1i3 run hot, a reviewer can say the comparison is not matched. (Both are running / queued.)
2. **One model family carries most numbers** (Llama 3.2 3B); the model sweep (M9-S46) covers 6 more models at short prompts only.
3. **The mechanism is located, not proven** ("a race around HMX"): the tile probe found 0 wrong copies (M9-43, M9-S47); the
   layer-hash and wait experiments are fragile. The fix is solid; the exact instruction-level cause is not.
4. **Heat is observed, not set**: every heat claim is from temperatures the runs reached; no independent heater worked
   (M9-S98 no reading).
5. **The LiteRT comparison is confounded** by reply content until M9-S120b.

## 6. Ideas for a different paper (speculative)
- **"Concurrency breaks NPU determinism across runtimes"** (if M9-S119 confirms): `-np 2` on llama.cpp, two LiteRT processes;
  a short systems paper with a one-line rule.
- **"Which answers to trust"**: the v2 law as an online risk score from one run's margins (AUC 0.82–0.90 post hoc); pairs with
  the agent's gate (re-ask only high-risk replies).
- **A cross-vendor phone study** (MediaTek via LiteRT on a vivo X300 / Dimensity 9500: Google publishes `…_mt6993.litertlm`),
  and heat-aware NPU scheduling (TASKS 5.5, parked).

## 7. Agent-paper branches (not re-derived in this sweep)
`accuracy-fixes` (8 Nov): mock backend only — its numbers measure the deterministic and retrieval layers, **not agent results**
(TEP case top-1 0.416 → 0.512 is the conservative gain; boiler unchanged). Re-deriving needs mock reruns, not data reading; not
done tonight. `bc-runs` / `bc-build` (echo paper) and `fe-baseline` were not re-checked in this sweep.

## Verification
| step | result |
|---|---|
| ran the checks | ST-1 SM8650 D / C / T recomputed with `bench.nd_stress analyse` on the pushed raw (12, 285, 0 garbage; text 11 / 12, 42; C and T 0); M9-S113 odd-call positions; M9-S116 T5 garbage rows (18, all "@@" and non-finite); M9-S87 and M9-S108 logs; LiteRT recount (`bench/nd_hazard/v2/litert_time.py`) |
| self-tests | the suites behind the new numbers pass: `test_nd_litert_s117` 5, `test_nd_s118` 3, `test_nd_flipfit` 3, `test_nd_s116` 7, `test_nd_s122` 4 |
| independent re-derivation | LiteRT odd calls by a second script equal the scorer; M9-S116 observed rates by all-pairs (0.092 / 0.057 / 0.342 / 0.066) vs per-prompt scorer (0.091 / 0.056 / 0.326 / 0.066), difference explained (per-prompt averaging, 4 prompts without a clean reference) |
| mutation check | none new in this report (each module's mutation checks are in its own report) |

## What I could not verify
- Agent-paper numbers (mock reruns), the echo and FaultExplainer branches.
- Why LiteRT returns empty replies with chat markers; why GSM8K garbage swings at constant temperature; why ST-1 v79 garbage
  shows no persistence.
- Anything hot on the Apple or Intel NPUs (runs pending).
