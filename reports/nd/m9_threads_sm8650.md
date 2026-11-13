# nd module 9, amendment M9-11 / HVX thread-count sweep on the SM8650 (v75): report

## Status
DONE. Amendment M9-11 (`reports/nd/m9_cause_prereg.md`, committed `57fb3d5` before any of these runs).
- **When:** 2026-11-13, 17:34–19:45 laptop time.
- **Board:** QIDK SM8650 `ab8f6592`, just rebooted (uptime 12 s at the check).
- **Driver checks before any call:** SoC SM8650, `--version` commit 99b95488c, `libggml-htp-v75.so` present. The model
  sha256 was checked by `bench.board start`.

Synthetic plant data; only model calls run on the board; no energy figures. Data: `results/nd/m9_threads_sm8650/`
(per arm: JSONL, analysis, lane log, start and temperature files; `m9.log`; `result.json`).

## Results
Llama 3.2 3B Q4_0, NPU lane, 20 agent prompts × 5 calls per arm. Every lane log confirms the thread count
(`hwinfo: threads N, hvx N`). 800 calls in all, all `ok`.

| N (HVX threads) | arm | bit-identical positions | prompts with varying probabilities (raw recount) | reply pairs differing | median call | chip °C before → after |
|---|---|---|---|---|---|---|
| 1 | TA1 / TB1 | **100% / 100%** | 0 / 0 of 20 | 0 / 0 of 200 | 6.04 / 6.06 s | 33.3→58.5 / 32.5→58.1 |
| 2 | TA2 / TB2 | **85.8% / 83.8%** | 3 / 3 | 4 / 0 | 3.71 / 3.73 s | 33.3→66.7 / 32.8→67.8 |
| 3 | TA3 / TB3 | **45.7% / 32.9%** | 13 / 14 | 8 / 12 | 3.12 / 3.13 s | 32.5→67.4 / 32.5→67.8 |
| 4 (default) | TA4 / TB4 | **0.0% / 0.0%** | 20 / 20 | 38 / 48 | 2.89 / 2.85 s | 32.9→69.0 / 33.6→68.6 |

- **Order:** pass A ran 3, 1, 4, 2; pass B ran 2, 4, 1, 3.
- **Cooling:** every arm started at 32.5–33.6 °C.
- **For reference, the earlier boot (m9, not pooled):** default 0.21% and 0.0%; 1 thread 100%.

## Pre-registered reading
`analysis.py --nmax 4`: all 8 arms valid, none excluded. **Reading: threshold at k = 1.**
- N = 1 is ≥ 0.99 in both passes.
- Every N > 1 is < 0.95 in both passes.

**Reported beside it (descriptive, not a second reading):** Kendall tau-b between N and the bit-identical share is −0.96
over all 8 arms, and **−1.0 within each pass**. Above the threshold, the share falls at every added thread in both passes
(about 85% → 33–46% → 0%). The rule checks "threshold" before "graded", so it does not label this graded. Both facts are
true of these data.

**Expected (stated before):** N = 1 at 100%. **Held.** No prediction was made for N = 2 or 3.

## What it means, in plain words
1. **On the SM8650 only 1 thread gives repeatable answers.** At 2 threads, 3 of 20 prompts already vary.
2. **Variation grows steadily with the number of threads:** about 15% of positions not identical at 2 threads, 55–67% at
   3, and all at 4. Both passes, run in opposite orders, give the same ordering.
3. **The fix costs speed:** 1 thread is 2.1× slower than the default; 2 threads 1.3×.
4. **Against the SM8750 (M9-8, pass A only, pass B pending):** there, 1–3 threads were 100%, 4 was 96.0%, 5 was 66.9% and
   6 was 0.5%. **Both chips show the same shape, repeatable up to a chip-specific count and then degrading with each added
   thread, but at different counts.** Advice that works on both chips today is "1 thread". The earlier "2 threads fixes it"
   holds on the SM8750 only.

## Verification
| step | result |
|---|---|
| ran it | 8 arms, 800 calls, all `ok`; lane logs confirm N for every arm |
| self-tests | `analysis.py --selftest`: 9 checks pass (17:30, after the `--nmax` change) |
| independent re-derivation | "prompts with varying probabilities" recounted from the raw rows (distinct chosen-token log-probability sequences per prompt). 0/0, 3/3, 13/14, 20/20 are ordered like the analyser's shares, and 100% ⇔ 0 varying prompts. tau-b by our function equals the sign-product route (checked at 15:45, rel. diff 0) |
| mutation check | at 17:30: ignoring `--nmax` (range fixed at 1–6) makes the nmax-4 self-test fail |

## Direction checks
| claim | expected | measured | |
|---|---|---|---|
| fewer threads → more bit-identical positions | s(1) ≥ s(2) ≥ s(3) ≥ s(4) in each pass | A 1.000 ≥ 0.858 ≥ 0.457 ≥ 0.000; B 1.000 ≥ 0.838 ≥ 0.329 ≥ 0.000 | OK |
| fewer threads → slower calls | latency falls with N | 6.0 → 3.7 → 3.1 → 2.9 s | OK |

## Disagreements recorded, not resolved
- **The two chips' thresholds differ:** k = 1 here; on the SM8750, pass A suggests about 3. The reason is not known. On
  v75 the main site is fused attention; on v79 it is the matrix multiply (M9, M9-1). The kernel reading
  (`paper_nd/NOVELTY_REVIEW.md` §6b) has not explained either.
- **Pass A vs pass B at N = 3:** 45.7% against 32.9%. That is inside the spread the default setting showed between arms on
  the SM8750 (0.2–11.9%), and the ordering is unchanged. It is reported as is.

## Blocked / needs a decision
None for this run.
- **Pending:** the SM8750 pass B (M9-8) needs that board back from Shubham.

## What I could not verify
- **Other models:** only Llama 3B was tested. The same curve for Qwen3 on the SM8650 is not measured.
- **Laptop load:** latency was timed on a laptop that was also running Shubham's 4-bit comparison (M9-10). Board-side
  bit-identity is unaffected; the latency values carry that caveat.
