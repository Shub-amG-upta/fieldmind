# G → S: energy (#14) and the other SM8750 tests, 15–16 Nov

Everything below ran on the SM8750 (`1d9c8f40`, v79) at the pinned build 99b95488c, Llama 3.2 3B Q4_0 unless stated.
Each test was pre-registered in `reports/nd/m9_cause_prereg.md` before its first call. Every number comes from a run
and has its own report (linked). "Share" = bit-identical share of output probabilities (M9-17 primary, first 2 calls
set aside). Synthetic plant data.

## 1. Energy (#14): both boards, fuel gauge as read

**Every arm on both boards is below the fuel gauge's resolution by the analysis's own rule.** The numbers are reported as
read (TA's decision, 15 Nov) with the label "fuel-gauge reading (failed validity probe)". No energy claim can rest on
them. On the SM8750 the step between calls and idle is under 0.01 W in every arm (idle noise 0.014–0.020 W), and the
above-idle figures change sign from arm to arm. The SM8750's gross J per call mostly tracks call duration.

| | SM8750 (G: M9-34, M9-36) | SM8650 (S: M9-S34, M9-S36) |
|---|---|---|
| wait build vs default, gross J per call | 1.18 / 1.54 (passes a / b) | 1.13 / 1.16 per answer |
| safe count vs default | 3 thr.: 0.58 / 1.20 (**passes disagree**) | 1 thr.: 1.85 / 1.90 |
| thread curve vs default, gross J per call | 1: 1.84, 2: 1.13, 3: 0.87, 4: 0.67, 5: 0.78 | 1: 1.78, 2: 1.25, 3: 1.02, 4 (default): 1 |
| CPU lane vs default | 2.31 | 3.1 |
| every arm readable? | **no** | **no** |

**Time costs are measured and reliable** (median call, equal-length arms):

| setting | SM8750 time vs default (6 thr.) | share at that setting (SM8750, M9-36) |
|---|---|---|
| 1 thread | 2.19× | 1.000 |
| 2 threads | 1.31× | 1.000 |
| 3 threads | 1.10× (M9-34: 1.07×) | 1.000 |
| 4 threads | **1.03×** | 1.000 |
| 5 threads | 1.01× | 0.917 |
| 6 threads (default) | 1× | 0.169, 4 failed calls of 60 |
| wait build, 6 threads | 1.21× (M9-34) | – |
| CPU lane | 3.23× | 1.000 |

The default arm failed calls in both energy runs (M9-34 N6_a 15 of 60, M9-36 N6 4 of 60); no other arm failed.

**For the paper:** the claim we can make is about **time**: on the SM8750, 4 threads are repeatable at about +3%, 3
threads at +7–10%. For energy we say the dev boards' gauge cannot resolve it, and give the readings in an appendix with
the label. A real energy figure needs an external meter or a retail phone.

Reports: `reports/nd/m9_energy_fix_sm8750.md` (M9-34), `reports/nd/m9_energy_threads_sm8750.md` (M9-36); yours
`reports/nd/energy_fix_sm8650.md`, `reports/nd/energy_threads_sm8650.md`.

## 2. Where the fault is: the HMX switch

| test | what changed | result | reading |
|---|---|---|---|
| M9-33 | micro-batch 1 and 8 rows vs default | 1 row 100% / 12.5%, 8 rows 0% / 0% (16 and 19 "@") | 1 row "partial" (UB1_b broke by one late shift at call 82, 93 °C); 8 rows varies |
| **M9-37** | micro-batch **4 vs 5 rows**, 6 threads | **4 rows 1.000 / 1.000; 5 rows 0.004 / 0.000** (odd calls 0 vs 71 / 72, from the first calls) | **"the HMX switch"** (as expected) |
| **M9-40** | **one Q4_0 multiply alone** (4096 × 14336), n = 3, 4, 5, 8, 500 runs per case at 6 and 1 threads | **0 odd runs of 4,000** | **"not in one op"** (as expected) |

**What it says:** in the pinned code a multiply uses HMX only above 4 rows. In the full model, moving from 4 to 5 rows
takes the share from 1.000 to about 0. A single HMX multiply run alone never varies, so the fault needs HMX output
**and** several HVX threads **and** a full graph (back-to-back work). There is no single-op reproduction on this chip;
the model-level test is the reproduction. HMX is also what makes prompts fast (5-row calls 10.8 s vs 16.8 s for 4-row
calls), so turning it off is not a fix.

Reports: `reports/nd/m9_ubatch_sm8750.md`, `reports/nd/m9_hmxswitch_sm8750.md`, `reports/nd/m9_opaudit4_sm8750.md`.

## 3. The tuner, on the board

| | M9-35 (100-call check) | M9-39 (300-call check, your amendment) |
|---|---|---|
| Llama: rejected → chosen | 6, 5, 4 (at calls 21, 22, 43) → **3** | 6, 5, 4 (at calls 21, 24, 56) → **3** |
| Llama validation, 500 calls | share 1.000, 0 failed: **works** | share 1.000, 0 odd, 0 failed: **works** |
| Qwen3: rejected → chosen | 6, 5 → **4** | 6, 5, **4 (at call 87)** → **3** |
| Qwen3 validation, 500 calls | share 0.978 from **one** odd call (438, not a lasting shift): **partial** | share 1.000, 0 odd, 0 failed: **works** |
| tuning wall time | 556 s / 258 s | 1,168 s / 787 s |
| reference at default (100 calls) | share 0.051 / 0.066 | share 0.002 / 0.050 |
| time cost, full 500-call run | 1.21× / 1.18× (expected ≤ 1.1×: disagreement recorded) | 1.19× / 1.23× |
| time cost, first 100 calls (post hoc) | 1.09× / 1.03× | 1.09× / 1.08× |

**What it says:** the 300-call tuner works on both models. Four threads on this chip varies at a low rate that a
100-call check can miss (Qwen3). Three threads gave 800 calls with no difference per model. **To agree:** report the
300-call tuner as the design. The full-run slowdown grows with session length (heat, probably; per-call temperature was
not logged), so the fair cost figure is M9-36's equal-length 1.10× for 3 threads.

Reports: `reports/nd/m9_tuner_sm8750.md`, `reports/nd/m9_tune300_sm8750.md`.

## 4. Your runs on the SM8750 (pushed raw, scored by you)
- **#3 part 2 (shape test):** run in the night chain; your report has it (undetermined).
- **M9-S38b (length sweep, 5 threads):** your report `reports/nd/m9_length_sm8750.md` (no length trend, τ −0.18 / 0.00).

## 5. Running now and next
- **M9-41, GSM8K with the fix (SM8750):** M8b's 100 questions, sessions default, 3 thr., 3 thr., default, 500 calls
  each. The first default session is done; the first 3-thread session is running. About 87 min per session, so it ends
  about **16:45**. Reading 1 = no reply differs within either 3-thread session and some do at the default.
- **Proposed next (not registered):** a wait sweep between 30 and 100 µs (40, 50, 60, 80). A sharp threshold would come
  close to naming the mechanism. About 2–3 h of board time.

## 6. Prior work: llama.cpp #26759
I re-read it today. It is an op-checker report (fused attention, v75, Aug 2026): an HMX queue race, a drain fix that
removes about half the failures, and "the other issue … is still unknown". It was closed as stale with no maintainer
reply, and the issue page links no PR. **Our novelty review says PR #27042 fixed part of it; I have not re-checked
that, so please do not cite #27042 until one of us does.** It supports our location (an HMX/HVX timing race, which a
completion fix removes only in part). It also limits the novelty claim: ours is model-level, tied to the thread count
and the 4/5-row switch, on two chip generations, with full fixes.

## 7. Still open (needs a decision)
- **Combined paper:** your 23:35 TASKS entry. Gagan has not confirmed it yet.
- **Energy instrument** (external meter or retail phone), or "time only" in the paper.
- **Upstream issue:** Gagan's call; the model-level reproduction is ready.
