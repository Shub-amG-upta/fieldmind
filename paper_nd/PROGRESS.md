# The nondeterminism paper: where we are (2026-11-12)

**Paper:** *Same Prompt, Different Answer: Run-to-Run Nondeterminism of LLMs on a Mobile NPU, and How Far It Reaches an
Agent's Decisions.*

- **Venue:** ACM MobiSys 2027.
- **Abstract registration:** 27 November 2026. **Full paper:** 4 December 2026, 12 pages.
- **Branch:** `nd-paper`. Detailed reports for each module are in `reports/nd/`, and every run is listed in
  `reports/nd/INDEX.md`.

All plant data is synthetic. The agent runs on the laptop; only the model calls run on the board. No energy is measured.

---

## 1. The paper in one paragraph

We expected a language model at temperature 0 to give exactly the same answer every time it sees the same prompt. **On
the Snapdragon NPU it does not.** The paper measures three things:

1. **How often** the answer changes.
2. **Why** it changes.
3. **How far** a changed answer travels inside our multi-agent boiler agent: does it change the diagnosis an engineer
   sees?

It then gives practical advice for anyone benchmarking LLMs on phone NPUs.

## 2. The main findings, in plain words

1. **On the NPU, the same prompt gives different answers.** Llama 3.2 3B: about 18% of repeat pairs differ, and 47 of
   100 prompts gave more than one answer.
2. **It depends on the model.** Qwen3-1.7B varies (11%). gemma-3-1b and Qwen2.5-0.5B never varied on the NPU.
3. **Restarting the server makes no difference.** The variation happens call by call, not once per start.
4. **The cause is tiny arithmetic noise.** The NPU's numbers wobble by about 0.01 (in log-probability units, "nats")
   on almost every word. That only matters when two words are almost tied, which is where answers split
   (median gap 0.024).
5. **A second, rarer NPU problem:** about 1 call in 100 comes out badly wrong. Sometimes the agent then says "no case
   fits" for no reason.
6. **Long answers vary more than short ones:**
   - multiple-choice letters (MMLU) changed on only 0.4% of pairs;
   - long maths working (GSM8K) on 12%, and the final answer on 3.5%. Accuracy moved between 69% and 73% on identical
     runs.
7. **The CPU never varies within a board boot. But after a reboot it can give a different, equally fixed, set of answers**
   (25 of 100 prompts changed). A third boot came back to the first boot's answers. The CPU's numbers shift by about 0.004
   between boots, enough to flip near-ties.
8. **The CPU and NPU disagree with each other,** even for models that are stable on both (5 to 12 of 300 MMLU questions).
9. **The upstream llama.cpp fix (#30067) does not remove the NPU variation.** No change for Llama; Qwen3 halved, but not
   to zero.
10. **The agent absorbs most of it.** In saved runs, a changed model answer changed the published top cause on only 6 of
    1,380 ticks, right vs wrong on 4 of 809, and the plant state never. The belief-only rule never changed at all.
11. **On a second device (an iQOO phone, older NPU v73), llama.cpp's NPU gives nonsense for every model** while reporting
    that everything runs on the NPU. We traced it to multi-token matrix multiply and attention (section 4). **This bug is
    already reported upstream** (llama.cpp #29473, #31645; see `paper_nd/outline.md`, related-work check), so we cite it
    rather than claim it.
12. **What drives the NPU jitter: the prompt.** Short prompts nearly remove it: 62% of word probabilities come out exactly
    identical, against 0.25% for the agent's long prompts, and only 32 of 1,000 answer pairs differ, against 345.
    - Padding the same short questions to full length brings much of it back (180 pairs), so length matters, and the
      content matters too.
    - Turning the grammar off, using an 8-bit model, or a hot chip did not change the jitter.
    - The grammar changes how often the jitter flips an answer (195 vs 345 pairs), not the jitter itself.

## 3. Every run on the QIDK board

Board: QIDK, Snapdragon 8 Gen 3 (SM8650), NPU Hexagon v75, llama.cpp b11371 (commit 99b95488c) unless stated. "Pairs"
means two answers to the same prompt.

| when (laptop time) | module | what we ran | result | folder |
|---|---|---|---|---|
| before 9 Nov | m0, m5 | no new run: re-read the saved multi-agent board runs | same prompts gave different NPU answers (595 / 4,060 pairs); a changed answer reached the published top cause on 6 / 1,380 ticks | `results/nd/m5_decisions/` |
| 9 Nov | m1 | Llama 3B, 100 real agent prompts × 5 repeats × 2 server starts, NPU and CPU | NPU 800 / 4,500 pairs differ (17.8%); CPU 0 | `results/nd/m1_repeat/` |
| 9–10 Nov night | m1b (A1) | the same test on Qwen3-1.7B, gemma-3-1b, Qwen2.5-0.5B | Qwen3 NPU 10.7%; gemma and Qwen2.5 0%; CPU 0 for all | `results/nd/m1b_models/` |
| 10–11 Nov | m8 | MMLU, 300 public multiple-choice questions, 4 models × NPU/CPU × 2 starts | only Llama on the NPU changes a letter (51 / 13,500, 4 questions); Qwen3 answers "A" to everything (unusable) | `results/nd/m8_public/` |
| 10–11 Nov | m8b | GSM8K, 100 maths questions, Llama, NPU and CPU × 2 starts | NPU 11.8% text, 3.5% final answer; CPU: one 8-minute burst in one session, otherwise identical | `results/nd/m8b_gsm8k/` |
| 10 Nov | m4 | asked the server for word probabilities, Llama NPU, 3 llama.cpp builds | jitter about 0.01 on 99.8% of words; splits at near-ties; about 1% badly wrong calls | `results/nd/m4_probs/` |
| 10–11 Nov | m3 | built llama.cpp before and after the upstream fix (Docker on the Mac), ran both on the board | Llama: 18.4% / 19.5% / 18.7% (no effect); Qwen3: 11.3% → 5.3% (halved) | `results/nd/m3_builds/` |
| 11 Nov | m1 + m4 | extra CPU sessions, then **rebooted the board** and repeated | CPU answers fixed within a boot, different across boots; boot 3 = boot 1 | `results/nd/m1_repeat/`, `m4_probs/` |
| 11–12 Nov night | m2 | one change at a time, with word probabilities: grammar off, short prompts, short prompts padded to full length, 8-bit model, cool vs hot chip, baseline twice | short prompts nearly remove the jitter; grammar, 8-bit and heat don't move it; padding brings much of it back | `results/nd/m2_settings/` |

Not part of this paper:
- **Shubham's scheduling study** ran on the board (10–11 Nov night, on `sched-study`).
- **Shubham's echo test** ran on the Mac (11–12 Nov night): the 3B model copies the first option at every precision; bigger
  models stop copying but are not more often right. Report `reports/echo_replay.md` on `sched-study`.

**Model files added to the board:**
- the 8-bit Llama 3B (`Llama-3.2-3B-Instruct-Q8_0-pure.gguf`, sha256 `d91f61ab…`), for m2;
- the three llama.cpp builds in `/data/local/tmp/llm/nd_m3/`.

The board now has about 0.9 GB free.

**Problems we hit:**
- The Mac slept twice. On battery, `caffeinate` cannot stop it; runs now use `caffeinate -dimsu` with the charger in.
- The board's USB link dropped twice (cause unknown).
- The CPU lane reaches 95 °C, which once-per-pass temperature readings miss.
- In m2 the "cool chip" condition was not cool for long: the chip went from 39.5 °C to 64 °C within one pass of 50 calls.

Each incident is written up in its folder's README.

## 4. The llama.cpp bug on the phone (second device)

- **The phone:** iQOO I2405, Snapdragon 8s Gen 4 (SM8735), NPU Hexagon **v73**, one generation older than the board's v75.
- **What we saw:**
  - llama.cpp loads all layers onto the NPU and reports no error;
  - every answer is nonsense, for all 4 models;
  - Llama gave the same answer to every prompt;
  - the model itself rates its own output as nearly impossible: log-probability −7 to −18, where normal is about 0;
  - the answer format still looks valid, only because our grammar forces valid JSON.
- **Every llama.cpp version tested fails:** the pinned build, the fix build, and today's upstream (built with the newer
  v0.8 toolchain).
- **The phone's CPU answers correctly** (7 of 10 replies identical to the board's).

**How we found the cause.** We ran llama.cpp's own checker (`test-backend-ops`), which runs each operation on the NPU and
on the CPU and compares them.
- **Matrix multiply** returns infinite values whenever it processes **more than one word at once**. Single-word matrix
  multiplies all pass.
- **Attention** fails the same way.
- A model reads your prompt many words at a time, but writes its answer one word at a time. So the prompt gets turned into
  garbage, and the answer is written from garbage.

**Proof:** we forced the phone to read the prompt one word at a time (`-ub 1`) with fast attention off (`-fa off`). The
phone's NPU then answered normally, matching the board 7 times out of 10.

**Already known upstream (found 2026-11-12):**
- llama.cpp issue #29473 reports the same failure on another v73 chip (SM7750): matrix multiply returns infinite values for
  n ≥ 5, attention fails, and `-fa off` with a different matmul path fixes it.
- A maintainer confirmed that **some lower-end v73 chips lack FP16 support in the NPU's matrix unit (HMX)**. That is the
  likely cause, rather than the "DMA64 disabled" guess made earlier.
- A fix is proposed (PR #29740) but not merged.
- Issue #31645 has a commenter with the same chip as our phone (SM8735).

**Why it matters for the paper:** it is the clearest example of a *silent wrong answer*. The runtime says the NPU is
working while the output is meaningless. That is a stronger warning than run-to-run variation, and it backs the advice
to check NPU answers against the CPU. It also suggests the board's rare "badly wrong" calls may be a milder form of the
same bug (same −14 signature), which we have not tested.

## 5. How each piece fits the paper

| paper section | question | what we have | status |
|---|---|---|---|
| 4 How often | how often do answers change? | m1, m1b, m8, m8b: 4 models, NPU vs CPU, agent prompts and two public benchmarks, restart and reboot | **done**; section 4 draft needs the newer results |
| 4 / 5 (second device) | does it hold on another chip? | the phone (v73): llama.cpp's NPU path is broken, found and worked around (`-ub 1 -fa off`) | **done for the diagnosis**; a repeat test with the workaround is open |
| 5 Why | what causes it? | m4 (near-ties, 0.01 jitter, rare broken calls); m3 (the fix doesn't remove it); m2 (prompt length and content drive it; grammar, 8-bit and heat do not); CPU per-boot; phone diagnosis (multi-token path) | **done enough to write**; the exact operation on v75 is open |
| 6 How far | does it change decisions? | m5 on saved runs: 6 / 1,380 ticks, belief-only immune | **partly done**: only uncontrolled saved runs so far |
| 7 Advice | what should others do? | repeat runs and report the spread; compare within one boot; check NPU answers against the CPU; short prompts and grammar-constrained answers vary least; run `test-backend-ops` on a new device first | **ready to write** |
| 8 Limits | | one board, one phone, synthetic plant data, laptop-side agent, no energy | known |

## 6. What is left

**Must do, before 25 November (abstract):**
1. **Write the abstract.** About 150 words; the findings are ready.
2. **Update section 4** (How often) with MMLU on all models, GSM8K, and the reboot result, and draft section 5 (Why) from
   m2, m3, m4 and the phone.

**Must do, before 4 December (paper):**

3. **Write sections 1, 5, 6, 7 and 8,** and two figures:
   - Figure 1: the near-tie gaps where answers split, against the typical gap;
   - Figure 2: how far a changed answer travels in the agent.
4. **A controlled "how far" run (m6).** Run the full agent on the NPU several times on new dev episodes, so section 6
   rests on a controlled test, not only on old saved runs. This needs board time (several hours).
5. **Write the missing reports:** GSM8K (`reports/nd/m8b_gsm8k.md`, only notes so far), the phone
   (`reports/nd/m1c_phone.md`, README so far), and the reboot result in the m1 report. (m2 is done:
   `reports/nd/m2_settings.md`.)
6. **Re-check related work** for any new paper on this topic.

**Optional, if time allows:**

7. ~~Which NPU setting causes the jitter (m2)~~ **done 2026-11-12** (`reports/nd/m2_settings.md`): prompt length and content
   drive it (short prompts: 62% bit-identical); the grammar, 8-bit weights and heat do not.
8. **The phone:** separate `-ub 1` from `-fa off`; run the repeat test with the workaround; draft a llama.cpp bug report
   (posting it is your decision).
9. **A properly cool m2 arm:** pause between calls so the chip stays cool. The overnight "cool vs hot" test was weak.
10. **`test-backend-ops` on the board's v75 NPU,** to see whether its multi-token results are slightly off, which would be
    the jitter's source.
11. **A third device,** or a newer NPU (v79 or v81).

**Housekeeping:**
- push the newest `nd-paper` commits (`git push origin nd-paper`), and `sched-study` once Shubham is told;
- delete the phone's scratch files (`/data/local/tmp/nd_a4/`, about 5 GB) when done.

## 7. Where things are

| what | where |
|---|---|
| reports per module | `reports/nd/m0 … m8_public.md`, including `m2_settings.md` and its pre-registration |
| run index | `reports/nd/INDEX.md` |
| raw data, with a README per run | `results/nd/<module>/` |
| tools | `bench/nd_repeat.py`, `nd_probs.py`, `nd_public.py`, `nd_gsm8k.py`, `nd_decisions.py`, `nd_queue.sh`, `nd_build_m3.sh` |
| paper drafts | `paper_nd/` (outline, background, setup, section 4, and this file) |
| explainer for teammates | `paper_nd/README.md` |
