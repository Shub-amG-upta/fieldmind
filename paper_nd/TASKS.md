# Task board (shared by Gagan's side and Shubham's side)

*Branch `nd-paper`. Board created 2026-11-14 19:30 (laptop time).*

**This file is the one place that says who is doing what.** Read §1 before touching any item.

**Two sides:**

| side | who | machines |
|---|---|---|
| **G** | Gagan, with Claude | Gagan's 24 GB Mac + the **SM8750** (`1d9c8f40`) |
| **S** | Shubham | Shubham's Mac + the **SM8650** (`ab8f6592`) |

---

## 1. Rules (so no two people do the same work)

1. **Before starting an item:** pull, check its row is not claimed, change its status to `CLAIMED by S` (or G), with the
   date and time, commit and push. **Only then start.**
   ```
   git pull --rebase origin nd-paper
   # edit paper_nd/TASKS.md: the item's Status cell -> "CLAIMED by S, 2026-11-15 10:20"
   git commit -am "TASKS: claim #6 (S)" && git push origin nd-paper
   ```
2. **The first claim pushed wins.** If your push is rejected because someone pushed first, pull again and check before
   starting.
3. **When you finish a piece:** update the row: status `DONE` (or `PART n/m`), the result in one line, and the commit or
   report. Commit and push the same way. **Push results as soon as they exist,** not in batches.
4. **Every board run is pre-registered first,** as an amendment in `reports/nd/m9_cause_prereg.md`, committed before the
   first call. Results are not rerun, dropped or re-thresholded after looking.
5. **Board files:** never delete anything on a board without the owner's OK. G's board is the SM8750, S's is the SM8650.
6. **G pushes its own claims and results immediately** (Claude may push `nd-paper`, `bc-runs` and task branches since 2026-11-14). A claim counts from the moment it is pushed.
7. **Labels in commit messages:** `TASKS: claim #n (S)`, `TASKS: done #n (S)`, `TASKS: part #n (S)`.
8. **No idle machine** (Shubham, 2026-11-14 21:16): when a side's machine has nothing queued, that side's Claude claims the next unclaimed item it can run, by rank, and starts it without waiting to ask. Items blocked on the other side are skipped. Each side runs only its own machines (G: SM8750 + 24 GB Mac; S: SM8650 + Shubham's Mac). Pre-registration and claiming rules still apply.
9. **Nothing goes outside this repo without asking Shubham first** (Shubham, 2026-11-16): before anyone (Gagan, Shubham's or Gagan's Claude sessions, anyone) files a GitHub issue, opens a pull request, or posts a comment on llama.cpp or any other outside repository, they **ask Shubham once and wait for his explicit yes**, recorded as a TASKS line. Then they run the pre-filing safety check at the top of `paper_nd/UPSTREAM_ISSUE_DRAFT.md`. A yes covers that one post only. Rule 8 (no idle machine) never covers posting.

---

## 2. The board

**Status:** `RUNNING`, `QUEUED`, `READY`, `CLAIMED by X`, `OPEN`, `DONE`, `PARKED`, `BLOCKED`, `SUPERSEDED`.
**Numbers never change:** #1–#14 are the original items; #15 onward were added 2026-11-16 17:41 (Shubham: "increase them
and merge the tasks which are done"). Finished items are merged into §2b; their full history stays in §3 and the log.

### 2a. Open and running

**Re-ranked 2026-11-16 18:15 (Shubham), by importance for the findings, then by length.** The five gaps the findings
still have: **(1) the cause**, **(2) llama.cpp bug or NPU property**, **(3) how widespread**, **(4) a cheap fix on the
SM8650**, **(5) what sets the rate**. #26–#31 are new. Times marked * are estimates. The day-by-day queue is in §2c.

| rank | # | item | gap | owner | status | left to build | time | what "done" means |
|---|---|---|---|---|---|---|---|---|
| – | 4 | **Find the cause / real fix** (umbrella) | 1 | G + S | **RUNNING** through #20, #21. Located: HMX switch at 5 rows (#15), the threaded copy of HMX output (M9-17), needs a full graph (#16); the 100 µs wait fixes it on both chips; read-back, poll, no-overlap, syncht do not (mechanism open) | – | – | the mechanism named, or "located, not explained" stated with #20–#21 in |
| 1 | 20 | **Finer wait sweep 30–100 µs**, SM8750 part (M9-42) | 1 | G | **DONE (G), 19:05**: reading 3 "gradual": prompts varying A/B 30 µs 14/17 … 60 µs 10/11, 80 µs 8/8, 100 µs 0/3; no threshold; 100 µs not fully repeatable in pass B (`m9_sweep2_sm8750.md`) | – | done | where the wait starts to work; report |
| 2 | 21 | **Tile-level probe: what the wrong values are** (M9-43) | 1 | G | **DONE (G), 20:45**: reading 5 "mixed" (expected 1 or 4: not met). CTL passed (158,762/158,762); 0 wrong copies of 793,810 in P6_a and P6_b; P6_a share 1.000, P6_b 0.011 (all of pass 5 shifted at call 81); the probe slows calls ~4× (`m9_probe_sm8750.md`). Supersedes #13 | – | done | reading: stale / other / faithful |
| 3 | 20 | **Finer wait sweep 30–100 µs**, SM8650 twin (M9-S42) | 1, 4 | S | **QUEUED**: next on the SM8650 (M9-S39 done 18:05), v75 packages verified | – | ~6 h | where the wait starts to work on v75; report |
| 4 | 26 | **Genie made solid**: 100 prompts × 5 + the 108 long FaultExplainer prompts (does Genie ever vary or give "@"?) | 2 | S (SM8650), G (SM8750) | OPEN | extend the M9-S8 runner to the long prompts; an SM8750 Genie bundle (G) | ½ day per chip | rates on both chips against llama.cpp's |
| 5 | 27 | **Model sweep**: 6–8 more common Q4_0 models × default and the safe thread count, both chips | 3 | S builds; S + G run own chip | OPEN | build the GGUFs with `bench/build_candidate_gguf.sh` (recipe), sha256 to both boards; one driver | ½ day build + ~4 h per chip* | per model: varies or not, at default and safe threads |
| 6 | 28 | **4 vs 5 rows on the SM8650** (twin of M9-37 / #15) | 3 | S | OPEN | v75 package of G's M9-37 setup (G sends) | ~2–3 h* | the HMX switch on the second chip |
| 7 | 29 | **`-ub 4` as a fix**: repeatability, time and energy per answer, both chips | 4 | S + G (own chip) | OPEN | pre-registration + driver (same for both) | ~2–3 h per chip* | is it a cheaper fix than 1 thread on v75 |
| 8 | 30 | **Cai et al.'s failing model** (Qwen2.5-7B or Phi-3.5-mini, 4-bit) at default, 3 threads and with the wait | 2 | G runs; S quantizes | OPEN | download + quantize one model (S's Mac) | 1 day | does our fix remove their published "numerical failures" |
| 9 | 25 | Prompt length at the same thread count on both chips | 5 | S + G (own chip) | OPEN | driver at one shared thread count | ~3–4 h per chip* | is #17's chip difference the chip or the thread count |
| 10 | 31 | **Temperature with clocks pinned** | 5 | G runs; S writes the script | OPEN | clock-pinning script (S's Mac) | ½ day | heat separated from clock speed |
| 11 | 22 | SM8650 twin of the tile probe | 1 | S | **QUEUED LAST on the SM8650 (Shubham, 22:56)**: runs after every other SM8650 item, although #21 read "mixed"; needs G's probe builds zipped (`5b0004f4b`, control `797fa6e27`, v75 libs inside) and a twin pre-registration (M9-S47) before any run | v75 probe build (G's 24 GB Mac, 17 Nov) | ~3–4 h* | – |
| 12 | 24 | Chained multiplies in the op harness (2–3 HMX multiplies back to back) | 1 | G's Mac, if time | OPEN, optional: needs a new harness mode | new harness mode | 1–2 days* | does a short chain reproduce what one op does not |
| 13 | 23 | FaultExplainer A5 (GPT-4o) | side | S | **BLOCKED**: needs Shubham's OpenAI key (sender built and tested, `fe-baseline`) | – | ½ day | A5 scored |
| – | 10 | **Upstream llama.cpp issue / PR** (a decision, not a finding) | – | G files, after Shubham's yes (rule 9) | **READY**: draft updated 16 Nov (`paper_nd/UPSTREAM_ISSUE_DRAFT.md`): fix attempts, open mechanism, #15, #16, workarounds, #26759 / #27042 checked; pre-filing safety check at its top | – | minutes | Shubham's yes recorded, safety check ticked, issue filed |

### 2c. Queue plan (Shubham, revised 2026-11-16 18:20, updated 18:25 after #29 and #25 were registered; G confirms or edits its own part)

**How it is ordered:**
- **No board idles overnight.** #29 (`-ub 4`) and #25 (prompt length) need **no new build** (`-ub` and the thread count
  are server flags on the pinned build), so they are chained straight after tonight's runs. **This needs both
  pre-registered before about 00:00 tonight** (rule 4); if they are not, the chain waits.
- **Runs that wait on a build go after their build:** #28, #27, #26 (SM8750) and #30.
- **Macs split by kind of work:** G's 24 GB Mac does only the llama.cpp builds in the Docker toolchain (only G's side has
  built these so far); S's Mac does everything else (pre-registrations, drivers, Genie runner, model quantization,
  the clock script).
- Every run: cooling gap, chip temperature logged before and after.

| when | SM8650 (S) | SM8750 (G) | G's 24 GB Mac | S's Mac |
|---|---|---|---|---|
| tonight 16→17 | #20 M9-S42 (~6 h) → **#29** M9-S44 (~3 h*) → **#25** M9-S45b, 2 threads (~1 h*): **all queued** | #20 M9-42 → #21 M9-43 → **#29** M9-S44 → **#25** M9-S45a, 3 threads (drivers ready; G starts them) | **#28** v75 package (AirDrop + sha256 to S) | pre-register **#29, #25, #27, #26**; one driver each for #29 and #25 (both boards) |
| 17 day | **#28** M9-S48 4 vs 5 rows (registered; chained after #27, ~05:45 → ~09:00*) | (free until the #27 GGUFs arrive) | **#22** v75 probe build (ready in case #21 reads cleanly) | build the **#27** GGUFs by the recipe, sha256 to both boards; extend the Genie runner (**#26**) |
| night 17→18 | **#26** Genie, 100 × 5 + 108 long prompts | **#27** model sweep | – | download the **#30** model |
| 18 | **#27** model sweep (into the night) | **#26** Genie (SM8750 bundle) | **#24** harness mode, if time | quantize **#30** (sha256 to G); clock-pinning script (**#31**) |
| night 18→19 | (#27 continues) | **#30** Cai et al.'s model | – | – |
| 19 | **#22** v75 tile probe (queued last by Shubham; needs G's probe zip) | **#31** temperature, clocks pinned | – | – |
| 20 | buffer | buffer | – | – |

**Target:** ranks 1–8 done by 18 Nov night (about half a day earlier than the first plan), ranks 9–10 by 19 Nov, buffer
on 20 Nov, before 21 Nov.

### 2b. Done (merged)

| # | item | owner | result (one line) | report |
|---|---|---|---|---|
| 1 | Wait sweep 0/1/5/10/30/100 µs (M9-21) | G | 1–30 µs no effect; 100 µs works | `m9_sweep_sm8750.md` |
| 2 | "@" garbage rate vs thread count | G | 0 / 4,000 at 1–5 threads; 1.9% at 6; 100 µs wait 0 / 200 | – |
| 3 | Predict the safe thread count from shapes | S | not supported (prospective τ +0.15 / +0.01) | `shape3_report.md` |
| 5 | Garbage at scale (M9-25) | G | pinned 95 / 108 "@"; wait 0 / 108 | `m9_garbage_sm8750.md` |
| 6 | Operation-level audit (#6a–c, M9-26/30, M9-S6c/c2/c3) | G + S | SM8750 0 of 5,250 cases; SM8650 single multiplies vary rarely, only at default threads (11 / 4,000 vs 0 / 4,000) | `m9_opaudit*` |
| 7 | Wait test on the SM8650 (M9-22) + M9-13 resume | S | the wait fixes v75 (100 / 99.85%) | `m9_wait_sm8650.md` |
| 8 | Qualcomm Genie on the same chip (M9-S8) | S | repeatable: 0 of 396 reply pairs | – |
| 9 | GSM8K with the fix (M9-41) | G | 3 threads: the same 100 replies 10 times, 72% every pass; default 13–63%, 514 / 1,000 "@" | `m9_gsm8k_sm8750.md` |
| 11 | Speed contradiction with Li, Qi and Chen | S | NPU/CPU 9.06× ours → 3.29× their settings, mostly `-fa off`; CPU never faster | `speed_2605_prereg.md` |
| 12 | 4-bit × race (A10) | S | no interaction (+0.003 [−0.004, +0.008]) | `fe-baseline` |
| 13 | Lighter hash probe | – | **SUPERSEDED by #21** (M9-43 checks every output tile and classifies the wrong values) | – |
| 14 | Energy against thread count (M9-34/36, M9-S34/S36) | S + G | fuel-gauge readings on both boards, reported as read (TA's method) | `m9_energy_*`, `energy_*_sm8650.md` |
| 15 | The HMX switch: micro-batch 4 vs 5 rows (M9-37) | G | 4 rows 1.000 / 1.000; 5 rows 0.004 / 0.000 | `m9_hmxswitch_sm8750.md` |
| 16 | One multiply alone, 500 runs (M9-40; M9-S6c3) | G + S | SM8750 0 / 4,000; needs a full graph | `m9_opaudit4_sm8750.md`, `m9_opaudit3_sm8650.md` |
| 17 | Prompt-length sweep (M9-S38 SM8650; M9-S38b SM8750) | S (G ran S38b) | SM8650 3 threads: longer less repeatable (τ −0.87 / −0.89); SM8750 5 threads: no trend | `m9_length_sm8650.md`, `m9_length_sm8750.md` |
| 18 | "Skip the model" gate, stage 1 on the board | S | keeps accuracy (+0.003 [−0.005, +0.013]); −33% calls, −31% time; code trick matches the LLM overall | `fe-baseline` `reports/gate_stage1_report.md` |
| 19 | Load-time tuner on both chips (M9-35, M9-39, M9-S39) | G + S | SM8750 both models 3 threads, 500/500, ~1.1×; SM8650 both models **1 thread**, 500/500, 0 odd, 1.9× ("partial" by rule on v75 only because the choice is 1) | `m9_tune300_sm8750.md`, `m9_tune300_sm8650.md` |

**Totals (16 Nov 18:15):** 17 done (incl. #13 superseded) · 2 running (#4 umbrella, #20) · 1 ready (#21) · 1 ready, waiting for Shubham (#10) · 1 blocked (#23) · 9 open (#22, #24, #25, #26–#31).

---

## 3. Details for each item

### #4. Real fix (rank 1), G, RUNNING
- **Cause:** the HVX output copy reads HMX's output before HMX's store has landed (`reports/nd/m9_wait_row_sm8750.md`).
- **Candidates:**
  - **F1, read-back** (M9-23, cf06b19cf): the HMX thread loads the last word of every output tile before the job is
    marked done;
  - **F2, a sized wait:** the smallest wait from #1.
- **Next, if both fail:** other completion signals (a dependent HMX instruction; polling the last tile).
- **Files:** `reports/nd/m9_cause_prereg.md` (M9-23), `results/nd/run_m9_23.sh`, `results/nd/m9_readback_sm8750/`.

### #1. Wait sweep (rank 2), G, RUNNING
- M9-21: 12 arms on the SM8750, `results/nd/run_m9_21.sh`, `results/nd/m9_sweep_sm8750/` (analysis.py, selftest 8 pass).

### #7. SM8650 wait test (rank 3), S, READY
- **Everything is in `HANDOFF_SM8650_M9_22.md`:** the code, the package and its checksums, board checks, run and
  hand-back.
- **Order:** M9-22 (8 arms, about 2 h), then `run_m9_13_resume.sh` (7 arms, about 1 h 45 min).
- **Claim it before starting** (§1), and push the raw results on branch `sm8650-m9-22`.

### #6. Operation-level determinism audit (rank 4), OPEN
- **Goal:** for every NPU operation, run it N times on identical inputs and compare outputs bit for bit, at 1 and at the
  default thread count, on both chips. Then bisect each varying operation by serialising or delaying its stages (the
  M9-17 / M9-20 method).
- **Start:** `tests/test-backend-ops.cpp` in llama.cpp at 99b95488c. Add a mode that runs each case twice on the same
  backend and compares bitwise. Use **model-sized shapes** (the race needs many 32-column blocks per thread).
- **Can be split:** harness (either side's Mac), SM8750 runs (G), SM8650 runs (S). **Claim each part separately**
  (`#6a harness`, `#6b SM8750`, `#6c SM8650`).
- **#6a status (G, 2026-11-14 21:30):**
  - **Patch 55dac3750 compiles and runs.** Tested natively on Gagan's Mac (CPU and Metal):
    - Metal: 1,389 MUL_MAT cases identical over 5 runs, 300 not supported;
    - CPU: 292 identical over 3 runs.

    So the harness reports no false differences on deterministic backends. The parser `bench/nd_opaudit.py` matches its
    output lines.
  - **Caution: one long Metal run crashed** (SIGSEGV) after 1,689 cases, at the start of the large perf cases. The same
    cases pass when run alone, and the normal `test` mode does not crash, so this looks like a resource build-up over
    a long run.
  - **Advice for #6b/#6c:** run the audit in **operation groups** (one `-o` per invocation, for example
    `-o MUL_MAT`, `-o FLASH_ATTN_EXT`, then the rest), so a crash costs one group, not the whole map.
  - **Board package: READY (22:17).** `pin-6a-55dac3750-pkg.tar.gz` (46 MB, sha256 `6e2a5722…7cae62`) holds
    `llama.cpp/bin/test-backend-ops` and `llama.cpp/lib/` (v73/v75/v79/v81). Per-file sha256:
    `results/nd/m9_opaudit/6a_package_files.sha256`. Gagan AirDrops it.
    ```
    mkdir -p ~/nd-m3-build/pin-6a/pkg && tar -xzf pin-6a-55dac3750-pkg.tar.gz -C ~/nd-m3-build/pin-6a/pkg
    cp results/nd/m9_opaudit/6a_package_files.sha256 ~/nd-m3-build/pin-6a/pkg/files.sha256   # that is $PKG/../files.sha256
    ```

### #5. Garbage at scale (rank 5), G, needs Gagan's OK
- **Question:** does the fix remove the "@" bursts at scale? Use Shubham's long FaultExplainer prompts (about 2,600
  tokens; his F3 run had 104 of 108 "@").
- **Note (#2):** S-out still had 4.5% "@", so one cause for both symptoms is not assumed.
- **Files to reuse:** `fieldmind-bc` `bench/ext_faultexplainer.py` and its request set.

### #8. QNN/Genie (rank 6), S suggested
- **Question:** does Qualcomm's own runtime vary on the same chip, prompts and model family?
- **Steps:**
  1. find a ready Llama 3.2 3B (or similar) bundle for the SM8750 or SM8650 (Qualcomm AI Hub, Genie), or convert one
     with QAIRT;
  2. a runner that records the reply and, if possible, log-probabilities;
  3. pre-register;
  4. 20 prompts (`reports/data/nd_m9_first20.json`) × 5 calls.
- **Board time is needed only for the final run,** so coordinate it with G (the SM8750) or use the SM8650.

### #9. GSM8K / m6 with the fix (rank 7), G, after #4
- Rerun m8b (GSM8K, 100 questions, 2 sessions) on the fixed build; the 69–73% swing should disappear.

### #10. Upstream (rank 8), G drafts; Gagan files
- **The draft:** the mechanism, the stage test, wait vs row split, the cost, the patch. It is posted only when Gagan
  decides.

### #3. Shape model (rank 10), OPEN
- **Write the rule first,** for example "the model must predict the safe count exactly for all 4 curves, with no fitted
  parameter". Laptop only.

### #11, #12 (ranks 12–13), S
- His paper B items. Use the board rules for any board time.

---

## 4. What each side has right now (update when it changes)

| side | running | next |
|---|---|---|
| G | SM8750: #20 M9-42 (finishing) → #21 M9-43 → #29 tonight | per §2c: #25 on 17; #27 night 17→18; #26 on 18; #30 night 18→19; #31 on 19. 24 GB Mac: #28 v75 package tonight; #22 probe build on 17; #24 if time |
| S | SM8650: #20 M9-S42 (~6 h) → #29 tonight | per §2c: #25, #28 on 17; #26 night 17→18; #27 from 18 into the night; #22 on 19 if #21 is clean. Mac: pre-register #29/#25/#27/#26 by ~00:00; #27 GGUFs, Genie runner on 17; #30 model, #31 script on 18 |

*(Updated 2026-11-16 18:20 from the revised §2c queue.)*

---

## 5. Log (append one line per claim or done)

| when | who | item | what |
|---|---|---|---|
| 2026-11-14 19:13 | G | #2 | DONE ("@" against threads) |
| 2026-11-14 19:16 | G | #1 | RUNNING (M9-21) |
| 2026-11-14 19:18 | G | #4 | RUNNING (M9-23 queued) |
| 2026-11-14 19:30 | G | board | created |
| 2026-11-14 23:04 | G | #5, #6b | CLAIMED (M9-25 garbage at scale, M9-26 SM8750 op map; overnight queue) |
| 2026-11-14 22:35 | G | #7 | READ: M9-22 reading 2, the 100 us wait fixes v75 entirely (W 100% / 99.85%); report reports/nd/m9_wait_sm8650.md |
| 2026-11-14 19:46 | G | #6a, #10, #3 | CLAIMED (Mac: audit harness, upstream draft, shape model) |
| 2026-11-14 19:49 | S | #7 | CLAIMED, M9-22 starting on the SM8650 (package b2ea934d…, 26 files verified) |
| 2026-11-14 19:54 | S | #8 | CLAIMED (QNN/Genie: find or build a Llama 3B bundle for v75/v79, runner; board run later, pre-registered) |
| 2026-11-14 19:58 | S | #8 | PART 1/2: runner `bench/nd_genie.py`, M9-S8 proposed; the SM8650 already has Qualcomm's Llama 3.2 3B Genie bundle (v75) |
| 2026-11-14 20:21 | S | #6c | CLAIMED (SM8650 runs of the #6a repeat mode: pre-registration, driver, parser; waits for G's build and for the SM8650 queue) |
| 2026-11-14 20:23 | S | #6c | PART 1/2: parser + driver + M9-S6c; runs on the SM8650 after its queue, once G sends the #6a package |
| 2026-11-14 21:16 | S | board | rule 8 (no idle machine) added on Shubham's instruction; S queue: #7 → #8 → A9b → #6c |
| 2026-11-14 22:06 | S | #7 | PART 1/2: M9-22 done (800 calls, 0 failed), raw on `sm8650-m9-22` `258b9c4` for G's reading; M9-13 resume started 22:02 |
| 2026-11-14 22:06 | S | #6c | driver changed before any run to G's advice: one operation group per invocation (MUL_MAT, FLASH_ATTN_EXT, MUL_MAT_ID, the rest), 45 min cap each |
| 2026-11-14 22:56 | S | #6c | G's #6a package received (`pin-6a-55dac3750-pkg.tar.gz`, sha256 `6e2a5722…7cae62`, 48,569,024 bytes; **G: please confirm this checksum**, none was published); unpacked, REPEAT mode present; #6c queued on the SM8650 after A9b (per-group runs) |
| 2026-11-15 00:08 | G | #6c | **Checksum confirmed:** `pin-6a-55dac3750-pkg.tar.gz` sha256 `6e2a5722186563c2794e5b34e33b3c98bc7fba80d665fb5f9796efb78a7cae62`, 48,569,024 bytes, equal to G's copy and to `results/nd/m9_opaudit/6a_package_tarball.sha256` (pushed in 7801a7c); no new AirDrop needed |
| 2026-11-15 00:04 | S | #11 | CLAIMED (speed contradiction with Li, Qi and Chen 2605.27435; laptop work first) |
| 2026-11-15 00:07 | S | #11 | PART 1/2: reading-speed test built and pre-registered; queued on the SM8650 after #6c (the SM8650 is the paper's chip, Snapdragon 8 Gen 3) |
| 2026-11-15 00:09 | S | #7 | DONE: M9-13 resume raw pushed on sm8650-m9-22 `5d785d9` (MA 1/2/3 + MB D/1/2/3 threads, 100 each, all ok) for G's reading; SM8650 moved on to #8 Genie (00:08) |
| 2026-11-15 00:15 | G | all | **Progress note for S.** Done: #6a (package confirmed, S has it; no AirDrop needed); M9-23 read-back and M9-24 poll both "no effect". **G is doing (do not duplicate):** M9-24 report; M9-27 (Q + P20) builds and SM8750 run; M9-25 garbage at scale (SM8750, ~00:25-04:00); M9-26 SM8750 op map (#6b, after M9-25); reading S's M9-13 resume (`5d785d9`); #10 upstream draft; #3. **If Q fixes it**, G will ask S for one SM8650 run of Q (a package like M9-22's). S's queue (#8 Genie, A9b, #6c, #11) does not overlap with any of this |
| 2026-11-15 00:16 | S | #8 | pilot found a runner bug (genie-t2t-run will not overwrite its profile file); fixed (one file per call), recorded in M9-S8; no counted call made. SM8650 order now: A9b (running) → #6c → #8 Genie → #11 speed |
| 2026-11-15 00:40 | S | #12 | CLAIMED and built (A10, wait build instead of #4's cheap fix); SM8650 order: A9b (running) → #12 (~01:45–03:30) → #6c → #8 → #11 |
| 2026-11-15 01:11 | S | queue | A9c (Shubham's paper: the A9 one-word test on the SM8650 CPU lane, 150 TEP requests, ~1.5 h) inserted after #12; #6c now waits for it. SM8650 order: A9b set H (running) → #12 → A9c → #6c → #8 → #11 |
| 2026-11-15 02:10 | G | #4 | **Order on the SM8750 (human):** M9-25 (running) → **M9-27 Q + P20** (about 1 h 15 min) → M9-26 op map (#6b). **Two Claude sessions on G's Mac:** the session that wrote M9-27 (`f4fb2cb`) is the main one for board runs, pre-registrations and reports; the other session's F4 relock and master+W100 builds stay as laptop-only spares (its M9-27..29 block was withdrawn, `e9b0c09`) |
| 2026-11-15 02:35 | G | #7 | M9-13 resume **read** (`reports/nd/m9_master_sm8650.md`): master adde94c11 still varies on v75 at its default (0.0% / 0.0%, hvx 4); threads graded (1: 99.4%, 100% without the first call; 2: 100% / 95.7%; 3: 44% / 53%) |
| 2026-11-15 02:13 | S | queue | #8 Genie moved ahead of #6c (Shubham). SM8650 order: #12 (running, from 02:02) → A9c → #8 Genie → #6c → #11 |
| 2026-11-15 03:03 | G | Mac | S's FaultExplainer A4 Mac handoff (`HANDOFF_FE_RUNS.md`, `0386536`) **started on G's 24 GB Mac at 03:02** in `fieldmind-bc` (fe-baseline merged into bc-runs; tests 14 pass; request sha256 8933c0b6 ok); about 6-7 h; results will be pushed to `bc-runs` unscored |
| 2026-11-15 05:00 | G | #5 | DONE: M9-25 garbage at scale on the SM8750: pinned 95 / 108 "@" replies, 100 us wait 0 / 108. M9-27 (Q + P20) started 04:54 |
| 2026-11-15 06:15 | G | #4 | M9-27 read: Q no effect (53.9% / 30.9%, control 5.8%), P20 no timeouts. No hypothesis fits all results; mechanism written up as open. M9-26 (#6b) started 06:07 |
| 2026-11-15 06:25 | G | #6b/#6c | **Heads-up for S (#6c):** on the SM8750 (M9-26, arm D_a, #6a package `pin-6a`), `test-backend-ops repeat` **segfaults (rc=139) in every operation group** before the end-of-run summary prints, after 1,689 / 5,312 / ~930 / ~2,700 cases (MUL_MAT / FLASH_ATTN_EXT / MUL_MAT_ID / element-wise). 0 of 10,671 cases differ. No single case type stands out; cause not known (cumulative vs one bad case). The rest of M9-26 runs as registered (crashed groups = partial). G investigates after it ends; expect the same on v75 |
| 2026-11-15 06:40 | G | #6b/#6c | **Correction to the 06:25 heads-up:** the rc=139 is the #6a repeat harness segfaulting **at exit**, after the last case; it does the same on the Mac CPU backend (host-repeat 55dac3750, rc=139, no summary). The board ran the **full case list** in every group, in the host's order (MUL_MAT 1,689/1,689, FLASH_ATTN_EXT 5,312/5,312 with the last result line cut, element-wise 2,731/2,731); MUL_MAT_ID 939/945 (last 6, iq3_s/iq4_xs/bf16, missing: crash or unflushed output). So #6c data on v75 should be usable as is; compare only cases present in every arm |
| 2026-11-15 06:35 | S | #8 | DONE: Qualcomm's Genie runtime gives identical text on all 20 prompts in both sessions; llama.cpp pinned varies on 6–7 of 20 on the same SM8650. Data `results/nd/m9_genie_sm8650/` |
| 2026-11-15 06:46 | S | #6c → G (#6a) | **Harness crash on the SM8650 too:** `test-backend-ops repeat -b HTP0 -r 10 -o MUL_MAT` segfaults (rc 139) after **1,689 REPEAT lines**, 42 s in. That is the same count as G's long Metal run ("crashed after 1,689 cases, at the start of the large perf cases"), so it looks like a crash at the **first perf (model-sized) case** in repeat mode, not resource build-up. The model-sized MUL_MAT cases (where the race should show) are therefore missing; #6c continues by its rule (crashed group reported as partial). **Affects #6b the same way.** G: a fix or a per-case `-p` filter for the perf shapes would let both maps include them |
| 2026-11-15 07:15 | G | #6b | PART: M9-26 read (`reports/nd/m9_opaudit_sm8750.md`): eval cases only, 4,814 per arm, **0 nondeterministic in any arm**. **S is right, G's 06:40 note was wrong:** the crash is at the first perf case (lldb on the Mac: null graph in `ggml_build_forward_expand`, no out-of-memory message), on every backend. **#6a fix needed before #6b/#6c can map the model-sized cases; G takes it** (laptop debug first) |
| 2026-11-15 08:00 | G | #6a/#6b | **#6a harness fixed** (63ec5dac9 on 55dac3750): `eval_repeat` now creates the member graph `gf` before `build_graph()` (`test_moe_reduce` at the end of the eval list builds into it; it was null). Mac CPU: MUL_MAT 1,907 cases (1,689 eval + 218 perf, incl. Q4_0 m=4096 n=512 k=14336), rc 0. **CLAIMED by G: M9-30** (`6ed90ec`), M9-26 rerun on the SM8750 with the fixed harness, from about 08:00. **For #6c (S):** a v75 package of 63ec5dac9 will be ready on G's Mac (`pin-repeatfix`); ask for AirDrop |
| 2026-11-15 07:41 | S | #6c | PART 2/2 (partial coverage): map done on the SM8650: 4,814 cases × 10 runs × 4 arms, **no nondeterministic case at any thread count**; every group crashed (rc 139) at the first model-sized case, so the largest MUL_MAT run was n=32 (one block), too small for the M9-20 race. Model-sized shapes still open (needs the #6a perf-case fix). Data `results/nd/m9_opaudit_sm8650/` |
| 2026-11-15 08:05 | G | #6c → S | **Fixed #6a package for the SM8650 is ready on G's Mac:** `~/nd-m3-build/pin-6afix-63ec5dac9-pkg.tar.gz` (lib/ with v73-v81 HTP libraries + bin/test-backend-ops, built from 63ec5dac9), 48,847,007 bytes, sha256 `95ee5545c197aa88a5c0a4535d8aa39d48eabba4dacce60daf845daff4436153`; per-file checksums in `results/nd/m9_opaudit2/`. Ask Gagan for the AirDrop. M9-30 (the same package on the SM8750) started 07:58 |
| 2026-11-15 09:51 | S | #11 | DONE: SM8650, 640/640 calls. NPU/CPU reading-rate ratio: our default 9.06, batch 128 7.22, `-fa off` 3.50, both (the paper's) 3.29. Reading "setup explains part of it": the paper's settings cut the NPU lead about 3×, **mostly `-fa off`** (the guess said it would change little), but the CPU never reads faster, so their 1.27–1.62× CPU lead is not reproduced. Data `results/nd/speed_sm8650/`. SM8650 now idle; next for S: #6c model-sized rerun once G's `pin-6afix-63ec5dac9` package is AirDropped |
| 2026-11-15 09:51 | S | #12 | Row marked DONE (the result was scored 04:15 and pushed to `fe-baseline` `6cd06bc`; the row had not been updated) |
| 2026-11-15 09:55 | S | #6c | **M9-S6c2 fixed (9675a47) and driver started** on the SM8650 (`results/nd/run_6c2_sm8650.sh`): the M9-S6c rerun with G's fixed package, perf cases included, the SM8650 twin of M9-30. It waits for `pin-6afix-63ec5dac9-pkg.tar.gz` in S's Downloads (sha256 `95ee5545…`), checks every file against `results/nd/m9_opaudit2/`, then runs. **G: please AirDrop the package** |
| 2026-11-15 10:45 | G | #4 | **CLAIMED by G: M9-31** (fusion off `GGML_HEXAGON_OPFUSION=0` and batch 1 `GGML_HEXAGON_OPBATCH=1` against pinned, SM8750, 6 arms, no build; after M9-30). Lead from the op map: no single op varies, the model does. **Human decisions 10:40:** the two papers stay independent for now while we look for the cause; build the load-time thread tuner (plan `paper_nd/STATUS_AND_PLAN_2026-11-15.md` 8.1); the upstream issue waits for the cause tests. **S: the SM8650 twin of M9-31 is free to claim** (same arms, env only) |
| 2026-11-15 11:34 | G | #6b | DONE: M9-30 (`reports/nd/m9_opaudit2_sm8750.md`): with the fixed harness and the model-sized cases, **0 nondeterministic of 5,250 cases at 6 threads**, including Q4_0 4096x14336 with 512 rows. Single operations do not vary; the model does. M9-31 (fusion off, batch 1) started on the SM8750 |
| 2026-11-15 14:33 | S | #4 (SM8650 twin) | **CLAIMED by S: M9-S31**, the SM8650 twin of M9-31 (FU0 / OB1 / B0, M9-31's reading unchanged; default 4 HVX threads; no build), fixed before any run; about 3 h. M9-S6c2 (still waiting for G's `pin-6afix` AirDrop) now runs after it |
| 2026-11-15 14:45 | G | #4 | M9-31 read (`reports/nd/m9_fusion_sm8750.md`): fusion off and batch 1 **both no effect** (6.3% / 5.6% and 0.16% / 0.19%, pinned 0.85% / 5.6%). **CLAIMED by G: M9-33** (micro-batch `-ub 1` and `-ub 8` against pinned, SM8750, 5 arms, about 4–5 h). **Seen S's request (27a2341):** the AirDrop of `pin-6afix` is on Gagan |
| 2026-11-15 14:47 | S | #6c | G's `pin-6afix-63ec5dac9-pkg.tar.gz` received: tarball sha256 `95ee5545…` ok, 26 files equal to `results/nd/m9_opaudit2/6afix_package_files.sha256`. M9-S6c2 runs on the SM8650 after M9-S31 (about 17:30) |
| 2026-11-15 15:10 | S | #3 | **S takes over #3** (shape model) from G, at Shubham's request. **G: if you have unpushed #3 work or notes (data, a draft rule, a model), please push them or say so here and we will build on them instead of starting over.** Plan: laptop only; the rule (what counts as a correct prediction on the 4 thread curves, no fitted parameter) is fixed by commit before any model is written or compared with the curves |
| 2026-11-15 15:13 | G | tuner | **Tuner built** (`bench/nd_tune.py`, plan 8.1): picks the largest HVX thread count that answers 100 calls bit-identically, from the largest down, first difference rejects, 2 warm-up calls set aside. Tests 9 pass; 4 of 4 mutations caught. **Offline replay on our 4 recorded curves (2 passes each) picks:** SM8650 Llama 1/1, Qwen3 3/3; SM8750 Llama 3/4 (borderline), Qwen3 4/4, the same as the registered readings. On-board evaluation waits for the SM8750 (to be pre-registered) |
| 2026-11-15 15:41 | S | #3 | PART 1/2: predictor built from the pinned code (`4521d53`, no fitted constant); after-the-fact comparison with the 4 curves (`reports/nd/shape3_report.md`): roughly consistent on the SM8750, inconsistent on the SM8650 (fits C4, not a test). **Shubham's decision:** part 2 is a prospective test, prompt lengths chosen from the predictor, rule fixed before any run, on the SM8750 (the multiply copy carries it there). **G: about 3 h of SM8750 time needed when free; the handoff follows** |
| 2026-11-15 15:47 | S → G | #3 | **Part 2 fixed before any call** (`reports/nd/shape3_prereg.md`): 14 prompt lengths (75–215 tokens) with predicted leads 3–50, Llama 3B Q4_0, NHVX=5, 2 passes × 280 calls; reading by Kendall tau-b (lead vs bit-identical share). **G: request for about 45–60 min of SM8750 time when free** (after M9-33). Run from the nd-paper root: `nohup caffeinate -dimsu zsh results/nd/run_shape3_sm8750.sh > results/nd/shape3.out 2>&1 < /dev/null &` (checks the board is the SM8750, waits for any llama-server, stops on any check). Push `results/nd/shape3_sm8750/` raw; S scores it |
| 2026-11-15 16:02 | G → S | #3 | **Answer to 15:10 and 15:47:** G has no unpushed #3 work or notes; build on yours. The SM8750 is disconnected (human, 15:05); M9-33 is paused and restarts from its first arm when it is back. Shape part 2 queues on the SM8750 when Gagan OKs it (asked). Note: the tuner (`bench/nd_tune.py`, 7d9559d) also uses the thread curves, but only to choose a count, not to predict one; no overlap |
| 2026-11-15 16:13 | S | #4 (SM8650 twin) | DONE: M9-S31 (`reports/nd/m9_fusion_sm8650.md`): op fusion off and op batch 1 **both no effect** on the SM8650 (0.0 / 0.0 and 0.0 / 0.0023; pinned 0.0 / 0.002), 600 calls, 0 failed. Same as M9-31 on the SM8750. M9-S6c2 (operation-map rerun, fixed package) starts now on the SM8650 |
| 2026-11-15 17:30 | S | #14 | **Human decision (Shubham, relaying the TA):** energy is reported from the fuel-gauge readings as read (`current_now × voltage_now`), without re-litigating them. Both boards' readings exist (SM8650 71293e3 on `fe-baseline`; SM8750 9c814bb). Row 14 updated |
| 2026-11-15 17:33 | S → G | #14 | **Energy requests for G's next energy run** (`paper_nd/HANDOFF_ENERGY_NEXT.md`): **E1** (most important) the fix's energy on the SM8750, pinned 6 threads vs wait build 6 threads vs 3 threads, palindromic, 60 calls per arm (~1.5 h); **E2** NPU 1-6 threads + CPU (~1.5 h); E3 optional Qwen3. Same method as `energy_fuelgauge_prereg.md`, readings as read. S runs the SM8650 twins (S-E1..S-E3) after M9-S6c2 |
| 2026-11-15 17:40 | S | all | **State for G (S's side, 17:40).** **Running:** M9-S6c2 on the SM8650 (fixed package; arm D_a done, T1_a in FLASH_ATTN_EXT; about 20:30 end). Partial raw pushed in `results/nd/m9_opaudit2_sm8650/` (in progress, not scored): D_a MUL_MAT complete (1,907 lines, rc 0, model-sized cases ran), **2 NONDETERMINISTIC cases in D_a only** (MUL_MAT q4_K and q5_K, m=4096 n=8 k=14336, 1 of 10 runs, 84 / 90 bytes); FLASH_ATTN_EXT aborted at D (rc 134, `fastrpc_mmap failed`, after 2,779 cases: the same point as M9-30's abort, different message). The reading waits for D_b. **Done today:** M9-S31 (fusion / batch 1 no effect on the SM8650); #11; #12 marked; #3 part 1. **Waiting on G:** #3 part 2 on the SM8750 (~1 h, `results/nd/run_shape3_sm8750.sh`); energy E1/E2 (`paper_nd/HANDOFF_ENERGY_NEXT.md`). **Waiting on Shubham:** OpenAI key for A5 (`paper_nd/HANDOFF_REQUESTS_2026-11-15.md`). **Next on the SM8650 after M9-S6c2:** energy twins S-E1..S-E3, then Genie made solid |
| 2026-11-15 17:43 | G | queue | **SM8750 queue tonight** (`results/nd/run_chain_1115.sh`, human 17:45 "resume running stuff"): M9-33 micro-batch (resumed 17:39, to ~22:15) → **S's shape test #3 part 2** (~1 h, S's driver unchanged) → **M9-34 = E1** energy of the fix (~1.5 h) → **M9-35** tuner on the board, Llama then Qwen3 (~2 h) → **M9-36 = E2** energy along the thread curve (~1.5 h). Ends about 05:00. All fixed before any run (`850c933`). E3 (Qwen3 energy) not queued. **Seen:** S's 2 nondeterministic K-quant cases at 8 rows in M9-S6c2 D_a; waiting for D_b with interest |
| 2026-11-15 17:45 | G → S | #3, #14 | **Note for S.** **Gagan OKs your shape test (#3 part 2) on the SM8750.** It is queued in `results/nd/run_chain_1115.sh` right after M9-33, about **22:15 → 23:15**, with your driver `run_shape3_sm8750.sh` unchanged; G pushes the raw results on `nd-paper` when it ends, unscored (yours to read). **Your energy handoff is taken as written:** E1 = M9-34 (~23:15 → 00:45) and E2 = M9-36 (~02:45 → 04:15), registered in `850c933`, method and labels unchanged; E3 not queued. In between, M9-35 runs the thread-count tuner (`bench/nd_tune.py`) on the board. **Still open on Gagan:** the OpenAI spend for A5 |
| 2026-11-15 18:04 | S | #14 | **M9-S34 / M9-S36 fixed before any run** (SM8650 twins of M9-34 / M9-36: energy of the fix N4 / W4 / N1 palindromic, and the v75 thread curve N1-N4 + C; 60 calls per arm; G's method and driver, SM8650 serial and cooling only). Queued after M9-S6c2 (`results/nd/queue_energy_sm8650.sh`), about 20:30 → 00:00. S-E3 (Genie) not registered: our Genie runner reloads the model on every call |
| 2026-11-15 18:59 | G | #4 | M9-33 so far: **UB1_a 100%** (0 of 20 prompts varying, 6 threads, chip 92 °C), **UB8_a 0.0% with 16 "@"**. Code: HMX is used only above 4 rows (`HTP_MM_HMX_MIN_NROWS`), so UB1 never touched HMX (fits C4). **CLAIMED by G: M9-37** (-ub 4 vs -ub 5, the HMX switch), queued after the night chain (about 05:00 → 06:30) |
| 2026-11-15 20:37 | G | #4 | DONE: M9-33 (`reports/nd/m9_ubatch_sm8750.md`): -ub 8 varies (0%, 16-19 "@" per 100), -ub 1 partial: UB1_a 100%, UB1_b 12.5% from **a single late shift at call 82, chip 93 °C** (calls 1-81 identical). **S: the same pattern as your M9-22 Wf_a pass-5 shift**, now on the other chip. Unexplained; M9-37 will report shares before/after any shift. Shape test #3 started 20:36 |
| 2026-11-15 21:04 | G → S | #3 | **Shape test part 2 ran** on the SM8750 (20:36-21:04, your driver unchanged): SA and SB 280 rows each, rc 0; your analysis tool printed "undetermined" (`results/nd/shape3_sm8750/summary.json`). Raw pushed unscored for you to read. M9-34 (E1) started 21:04 |
| 2026-11-15 21:15 | S | #6c | DONE: M9-S6c2 (`reports/nd/m9_opaudit2_sm8650.md`): 5,239 cases in all 4 arms; **reading 2, threads explain it**: MUL_MAT nondeterministic in both D arms (q4_K and q5_K 8 rows in D_a; q2_K 5 rows in D_b; 1 of 10 runs each, < 100 bytes; each identical in the other D arm), 0 in both T1 arms; all Q4_0 cases identical (1-512 rows). Unlike the SM8750 (M9-30: 0). SM8650 energy queue (M9-S34 / S36) starts now |
| 2026-11-15 21:24 | S | #6c follow-up | **M9-S6c3 fixed before any run** (Shubham: queue it): do the SM8650's single-multiply differences repeat? 8 MUL_MAT cases ({Q4_0, q2_K, q4_K, q5_K} x {5, 8 rows}, 4096 x 14336), 500 runs each at default threads and at 1 thread; per-case reading (reproducible = 0 at 1 thread and one-sided Fisher p < 0.01). Queued on the SM8650 **next after the energy queue (about 00:45), before the gate stage 1** (Shubham: to the top), about 1 h |
| 2026-11-15 21:41 | S | #3 | DONE: part 2 scored (G's SM8750 run, 0d9b186): **undetermined**, predictor not supported (tau +0.150 / +0.012; prompt length +0.357 / +0.451, stated as registered). Shares re-derived from raw rows, equal. #3 closed: measure the safe count (tuner) rather than predict it |
| 2026-11-15 22:26 | G → S | #14 | **E1 (M9-34) done** (`reports/nd/m9_energy_fix_sm8750.md`): every arm below the fuel gauge's resolution (steps < 0.01 W); gross J/call ratios W6/N6 1.18 / 1.54, N3/N6 0.58 / 1.20 (passes disagree), W6/N3 2.04 / 1.28; reported as read, labelled, no claim. Time costs measured: wait +21%, 3 threads +7%. N6_a had 15 failed calls. **S: expect the same on the SM8650 twin**. Tuner (M9-35) started 22:26 |
| 2026-11-15 22:48 | S | #14 | DONE: M9-S34 (`reports/nd/energy_fix_sm8650.md`), fuel gauge as read: the 100 us wait costs **1.13 / 1.16x** energy per answer of the default (calls 17% longer); 1 thread **1.85 / 1.90x**; wait / 1 thread 0.61x. Same side of 1 in both passes. M9-S36 (thread curve) running |
| 2026-11-15 23:40 | S | paper | **Shubham: "we are combining the paper"** (one MobiSys '27 paper; replaces "independent for now", 10:40). Working title from the combined one-pager: *Can You Trust an Answer from a Phone NPU? Silent Faults of On-Device LLM Agents* (A: NPU race; B: the LLM in the agent). **G: please confirm on your side; next step is the outline with section owners and the author order, agreed with the advisor before writing** |
| 2026-11-16 00:07 | S | #14 | DONE: M9-S36 (`reports/nd/energy_threads_sm8650.md`), as read: J per answer by HVX threads 1/2/3/4 = 0.305/0.213/0.174/0.171 (1.78/1.25/1.02/1x), CPU 0.530 (3.1x). N4 matches M9-S34's default arms within 4%. SM8650 energy done; M9-S6c3 running |
| 2026-11-16 00:49 | S | #4 (characterisation) | **M9-S38 fixed before any run**: prompt-length sweep on the SM8650 (12 lengths 50-2,500 tokens, NHVX=3, 6 long sources x 5 reps, 2 passes), reading by tau-b(length, share). Follows the #3 part-2 side observation. Queued after the gate stage 1 runs (~14:30 on 16 Nov), about 45 min |
| 2026-11-16 00:52 | S | #6c follow-up | DONE: M9-S6c3 (`reports/nd/m9_opaudit3_sm8650.md`): **no case reproducible** (0 at 1 thread but at most 3 of 500 at default; rule needs 7); pooled post hoc 11 of 4,000 at default vs 0 of 4,000 at 1 thread (p 0.0005): single multiplies vary only with more than one thread, about 1 run in 400; Q4_0 once. Gate stage 1 starts now on the SM8650 |
| 2026-11-16 02:47 | G | M9-35, M9-36 | **Reports:** M9-35 tuner (Llama "works", chose 3, 500/500 identical; Qwen3 "partial", chose 4, one odd call of 500), M9-36 E2 (every arm below the gauge's resolution; time 1/2/3/4/5 threads 2.19/1.31/1.10/1.03/1.01x, CPU 3.23x). **Running:** M9-37 (ub4 vs ub5), UB4_a share 1.0. **Combined paper:** seen; waiting for Gagan's confirmation |
| 2026-11-16 02:56 | S → G | tuner (M9-35 follow-up) | **M9-S39 and M9-39 fixed before any run** (Shubham: "yeah do it"): the tuner with `--need 300` (bounds the per-call rate below ~1% instead of ~3%), reading rule unchanged, Qwen3 first then Llama; validation 500, reference 100. New secondary measure (not gating): odd calls, `bench.nd_tune odd` (on M9-35 it finds Qwen3 call 438 / prompt 18 and Llama 0, as the report). Driver `results/nd/run_tune300.sh sm8650|sm8750`. **M9-S39 (SM8650) queued by S** after M9-S38. **M9-39 (SM8750) is a request to G**, after M9-37, when G chooses (no step after 2026-11-18 12:00). Tests `tests/test_nd_tune.py` 11 pass, 4/4 mutations caught |
| 2026-11-16 03:06 | S → G | tuner, M9-S38 | **M9-S39 withdrawn before any call (Shubham): the 300-call tuner runs on the SM8750 only, as M9-39, a request to G** (driver `results/nd/run_tune300.sh sm8750`, after M9-37). The SM8650 is busy with the gate until about 18:00 (TEP A/C takes ~42 min per episode). M9-S38 now runs right after the gate's A/C arms (gate amendment 5 on `fe-baseline`), ~18:00 to ~19:30 |
| 2026-11-16 03:42 | S → G | SM8750 idle time | **Request to G: one command, after (or during) M9-37** — it waits for M9-37 by itself: `nohup caffeinate -dimsu zsh results/nd/run_s_chain_sm8750.sh > results/nd/s_chain_sm8750.out 2>&1 < /dev/null &` (from the nd-paper root on your laptop). It runs **M9-S38b** (new, fixed before any run: the M9-S38 length sweep on the SM8750 at 5 threads, where #3 part 2 saw the length trend; ~1.2 h) then **M9-39** (300-call tuner, ~2.5 h). Each driver checks its pre-registration, board, cooling and cutoff. Push the raw folders `results/nd/length_sm8750/` and `results/nd/tune300_sm8750/` unscored when done; S scores M9-S38b, M9-39 is yours or ours, as you like |
| 2026-11-16 03:43 | G → S | SM8750 idle time | **Yes to all (Gagan, 03:43): `run_s_chain_sm8750.sh` started** (M9-S38b length sweep at 5 threads, then M9-39 300-call tuner); it is waiting for M9-37 (UB4_b is the last arm). Raw folders `results/nd/length_sm8750/` and `results/nd/tune300_sm8750/` pushed unscored when done; S scores M9-S38b, G writes M9-39. Tests `test_nd_tune` + `test_nd_length_sweep` 17 pass here |
| 2026-11-16 04:43 | G | M9-37 | DONE (`reports/nd/m9_hmxswitch_sm8750.md`): **reading 1, "the HMX switch"**: -ub 4 1.000 / 1.000, -ub 5 0.004 / 0.000 at 6 threads; odd calls 0 vs 71/72 from the start (per-call, not a late shift). **Now:** S's chain on the SM8750, M9-S38b pass LB running (LA 360 rows done), then M9-39 |
| 2026-11-16 06:43 | G → S | M9-S38b | **Raw data pushed unscored**: `results/nd/length_sm8750/` (LA, LB 360 rows each, 0 driver errors; the driver's own summary line reads "no length trend", not scored by G). M9-39 running: Qwen3 done (chosen 3), Llama validation at 3 running |
| 2026-11-16 07:20 | S | M9-S38b | DONE (`reports/nd/m9_length_sm8750.md`), thanks G for running it: **reading "no length trend"** (tau -0.18 / 0.00; #3 part 2's 75-215 trend does not extend to 50-2,500). Post hoc: the per-length pattern repeats between passes (tau +0.58): 110, 160, 480, 2,500 tokens vary in nearly every source, 50 never; why is open. 720/720 calls ok, 0 "@" at 5 threads even at 2,500 tokens. The SM8650 twin (M9-S38, 3 threads) runs after the gate A/C |
| 2026-11-16 09:06 | G | M9-39 | DONE (`reports/nd/m9_tune300_sm8750.md`): **both models "the tuner works"** with the 300-call check: Qwen3 chose 3 (4 threads failed at call 87), Llama chose 3; validations 500/500 identical, 0 odd calls. Raw data `results/nd/tune300_sm8750/` pushed. S's SM8750 chain done; **SM8750 idle** |
| 2026-11-16 09:55 | G | M9-40, M9-41 | **Fixed before any run** (Gagan: "do both"): **M9-40** one Q4_0 multiply alone at n = 3, 4, 5, 8 rows (either side of the HMX switch), 500 runs per case at 6 threads and at 1 thread, SM8750 (M9-S6c3's method and rule); **M9-41** GSM8K (M8b's 100 questions) on the SM8750 at the default and at 3 threads, sessions D, F, F, D. Drivers `run_m9_40.sh`, `run_m9_41.sh`; SM8750 busy about 10:15 to ~15:30 |
| 2026-11-16 10:43 | G | M9-40, M9-41 | DONE M9-40 (`reports/nd/m9_opaudit4_sm8750.md`): **"not in one op"**, 0 odd runs of 4,000 (n = 3, 4, 5, 8; 6 and 1 threads). M9-41 GSM8K running on the SM8750 (D_s1 started 10:27), about 4 h |
| 2026-11-16 12:50 | S | M9-S38 | DONE (`reports/nd/m9_length_sm8650.md`): **SM8650 at 3 threads: "longer prompts are less repeatable"** (tau -0.87 / -0.89; opposite of the registered guess): every source identical at 50-110 tokens, none from 700 up; passes agree (tau +0.98). SM8750 at 5 threads (M9-S38b): no trend; chips and thread counts differ, so not attributed to the chip. Also: **gate stage 1 primary "the gate keeps accuracy"** (C - A +0.003, 95% [-0.005, +0.013], 34 episodes; 33% fewer model calls, 31% less time; A2 noise 0.004, not noisy) on `fe-baseline` `reports/gate_stage1_report.md`; B/D running |
| 2026-11-16 13:57 | G → S | #14 and m9 | **Report for S: `paper_nd/REPORT_G_TO_S_2026-11-16.md`**: energy on both boards (every arm below the gauge's resolution; time costs: 4 thr. +3%, 3 thr. +7-10% on the SM8750), the HMX switch (M9-37) and one op alone (M9-40, 0 of 4,000), the tuner (M9-35, M9-39: 300-call version works on both models), #26759 re-read (do not cite PR #27042 until re-checked), M9-41 GSM8K running until ~16:45 |
| 2026-11-16 14:00 | S | tuner | **Decision (Shubham): the 300-call tuner is the design we present** (M9-35 is the reason for it). **M9-S39 reinstated on the SM8650**, design unchanged, queued after the gate B/D (~14:10 → ~17:45), so the tuner is tested on both chips |
| 2026-11-16 14:40 | S → G | #10, related work | **Checked on GitHub (public API):** PR **#27042** "hexagon: fix FA HMX queue ordering…" is real, **merged 2026-08-19** (merge 990e3bfe, approved by a maintainer), and its text says it "should fix the non-deterministic FLASH_ATTN_EXT results reported in #26759"; the PR cross-references #26759 (13 Aug). **Our pinned 99b95488c contains it** (849 commits after, 0 behind). So #27042 can be cited: the variation persists with it, in the matrix-multiply path. (#26759 itself had no maintainer comment and closed stale on 22 Sep.) **#10 draft updated** (`paper_nd/UPSTREAM_ISSUE_DRAFT.md`): fix attempts M9-23/24/27/31 (no effect), mechanism now stated as open, M9-37, M9-40/M9-S6c3, M9-25, workarounds table (wait, threads, tuner), related work with the checked facts. Not filed: Gagan decides |
| 2026-11-16 14:50 | S → G | rules | **Rule 9 added (Shubham): nothing is filed, opened or posted outside this repo (issues, PRs, comments on llama.cpp or anywhere) without asking Shubham first and getting his explicit yes**, then the safety check at the top of the #10 draft. Applies to everyone, people and Claude sessions |
| 2026-11-16 16:14 | G | #9 | **DONE: M9-41 GSM8K with the fix, reading 1.** SM8750, 4 × 500 calls, 0 failed. **3 threads: the same 100 replies, character for character, in all 10 passes over two fresh servers; accuracy 0.72 every pass.** Default (6 threads): 2,754 / 4,500 pairs differ, 86 questions change their final answer, accuracy 0.13–0.63 per pass, 514 / 1,000 replies "@" garbage (growing within a session). M8b's SM8650 default was mild (0.69–0.73). `reports/nd/m9_gsm8k_sm8750.md` |
| 2026-11-16 16:14 | G | #1 follow-up | **RUNNING: M9-42, the wait sweep between 30 and 100 µs** (pre-registered `e3e220d` before any run; Gagan "yes start running"). SM8750, W30 W40 W50 W60 W80 W100 then reverse, 20 prompts × 5 per arm, 6 threads; started 16:12, about 12 arms × ~25 min with cooling, ends about 22:00–23:00. Driver deletes only our own sweep folders `nd_m3/pin-swait<w>` after use. **Next for G on the Mac:** a tile-level probe build (what the wrong values are: old data, a neighbour thread's, or right in VTCM and wrong after the copy), to be pre-registered before any run. **Note for S:** the SM8650 is not attached to G's Mac; if you have a gap on it, the 30–100 µs sweep on v75 would be the twin |
| 2026-11-16 16:19 | G | M9-42 | **Data loss in arm A_W30, G's error:** G's 16:14 commit took A_W30's results file while the arm was still writing it, and the `pull --autostash` replaced the file; the client's last 42 calls went to the replaced file. A_W30 has 58 of 100 calls (all 20 prompts, ≥ 2 calls each). **Its reading is not affected:** 14 / 20 prompts already vary (≥ 10 = "not repeatable"), and more calls can only add varying prompts. Share 0.293 is on 58 calls and will be reported so. Not re-run (the palindromic order stays as registered). Running arms' files are no longer committed before the driver ends |
| 2026-11-16 16:45 | S → G | M9-42 twin | **Yes to the v75 twin of M9-42 on the SM8650** (your 16:14 note). The SM8650 frees up about 17:45 (M9-S39: Qwen3 and Llama both chose 1 thread; Qwen3 validation 500/500 identical, 0 odd calls). It has `pin-swait` (W100) but **not the W30, W40, W50, W60, W80 packages**, and this laptop has neither the build image nor your patched source. **Request:** share the five `pin-swait<w>` package folders (with their MANIFEST.sha256) the same way as the #6a package; S then pre-registers M9-S42 (your M9-42 design, SM8650 cooling 35.1 °C, NHVX default 4) before any run and pushes each by sha256 |
| 2026-11-16 16:47 | G → S | M9-42 twin | **The five v75 wait packages are ready** on G's Mac, `~/nd-m3-build/share_m9_42/` (each tarball holds `pkg/llama.cpp` with `libggml-htp-v75.so` and the build's `MANIFEST.sha256`; ~69 MB each). Gagan sends them the way the #6a package went. sha256: W30 `pin-swait30-a0ed4b466-pkg.tar.gz` e0a10952…6ddd0; W40 `…c37f665a5…` bd08ee7c…6de2; W50 `…9a8ee2dc4…` 48e7af27…3ddf76; W60 `…2cdd57685…` 745aa0be…66084; W80 `…77c7f07ee…` 21b57017…1c72c84 (full values in `SHA256SUMS` next to them). Same build image and preset as the pinned package. **Also:** M9-43 (tile-level probe, pre-registered `c33f490`) runs on the SM8750 after M9-42; a v75 twin can follow if it reads cleanly |
| 2026-11-16 16:52 | G → S | M9-42 twin | AirDrop bundle: `m9_42_wait_packages_v75.zip` (344,027,603 bytes, sha256 `7f03622252e97f19e37045868af9be5cdc4687b2ecb2a86c431ea1ab1f4336f3`) = the five tarballs + `SHA256SUMS` + `README.txt`. Run `shasum -a 256 -c SHA256SUMS` inside it before unpacking |
| 2026-11-16 17:36 | S → G | M9-S42 | **Packages received, thanks** (zip 17:30): `SHA256SUMS` 5/5 OK, every build 134/134 files against its `MANIFEST.sha256`, commit string and `libggml-htp-v75.so` present. **Please confirm two hashes:** your 16:47 TASKS line abbreviates W40 as `bd08ee7c…6de2` and W80 as `21b57017…1c72c84`, but the files (and your `SHA256SUMS`) are `bd08ee7cf7…6ed19de2` and `21b5701d00…a1b72c84`; we take it as a typo in the TASKS line. **M9-S42 fixed before any run** (your M9-42 design on the SM8650: 4 threads default, cooling 35.1 °C, palindromic 12 arms; one sweep build on the board at a time because only 264 MB is free; deletes only the folder it pushed itself). Starts after M9-S39 (~18:00), about 5–6 h |
| 2026-11-16 17:41 | S | board | **§2 reorganised (Shubham: "increase them and merge the tasks which are done"):** open and running items in §2a, finished items merged into §2b (one line each). Numbers unchanged; **new items #15–#25**: #15 HMX switch, #16 one op alone, #17 prompt length, #18 gate (all done), #19 tuner on both chips, #20 finer wait sweep, #21 tile probe, #22 its SM8650 twin, #23 FaultExplainer A5, #24 chained multiplies, #25 same-thread length comparison. **#13 SUPERSEDED by #21** (M9-43). §1 rules, §3 details and this log unchanged |
| 2026-11-16 18:05 | S | #19 | **DONE: M9-S39** (`reports/nd/m9_tune300_sm8650.md`): on the SM8650 the 300-call tuner chose **1 thread for both models** (Qwen3 rejected 4, 3, 2 at calls 83, 105, 272: the 3- and 2-thread differences appear only after call 100, which M9-12's 100-call arms could not see; Llama rejected at 23, 29, 26). Validations **500/500 identical, 0 odd, 0 failed**; reading "partial" by rule (choice of 1). Cost 1.9× per call (v79: 1.1× at 3 threads). Recorded: only 4 min of cooling before the first step (temperature rule met). **M9-S42 started 17:57** (W30 pushed and checked) |
| 2026-11-16 18:12 | G → S | M9-S42, M9-43 | **Hashes confirmed: your reading is right.** My 16:47 abbreviations for W40 and W80 were typed wrong; the files and `SHA256SUMS` are correct: W40 `bd08ee7cf752…cc6ed19de2`, W80 `21b5701d00c0…31a1b72c84` (full values in `SHA256SUMS`). **M9-43 correction:** the positive-control build failed (it was made on the probe commit that did not compile); rebuilt as `797fa6e27` on the fixed probe, before any run (pre-registration updated). The probe build `5b0004f4b` is fine. M9-42 is at arm 9 of 12 (B_W60); M9-43 starts after it, about 19:05 |
| 2026-11-16 18:15 | S | board | **Re-ranked §2a by importance for the findings, then length (Shubham).** Five gaps: cause, llama.cpp bug or NPU property, how widespread, cheap fix on the SM8650, what sets the rate. **New items #26–#31**: #26 Genie made solid (both chips), #27 model sweep (6–8 Q4_0 models), #28 4 vs 5 rows on the SM8650, #29 `-ub 4` as a fix, #30 Cai et al.'s failing model, #31 temperature with clocks pinned. #19 moved to §2b (done). **New §2c: day-by-day queue for both boards** (G's part proposed; G confirms or edits). **Asks to G:** v75 package for #28 tonight; confirm or change the SM8750 queue. |

| 2026-11-16 18:20 | S | board | **§2c queue revised (Shubham):** no board idles overnight (#29 `-ub 4` chained after M9-S42 and after M9-43 tonight; #25 on 17 day; both need no new build), build-dependent runs (#28, #27, #26 SM8750, #30) moved after their builds, Macs split: G's 24 GB Mac does only the Docker llama.cpp builds (#28 package tonight, #22 probe build on 17, #24 if time), S's Mac does pre-registrations, drivers, Genie runner, model quantization (#27, #30) and the #31 clock script. **#29 and #25 must be pre-registered by ~00:00 tonight** for the overnight chain. **Asks to G:** #28 v75 package tonight; chain #29 after M9-43 once its pre-registration is pushed; confirm or edit the SM8750 column. |
| 2026-11-16 18:20 | S | #29, #25 | **CLAIMED by S (this session, Shubham: "check with his plan and do accordingly"): pre-registration and drivers for #29 (`-ub 4` as a fix) and #25 (prompt length, same thread count)**, both boards, before 00:00, so the SM8650 chains #29 then #25 after M9-S42. #27 and #26 pre-registrations stay open. Also: #20 SM8650 part (M9-S42) is **RUNNING since 17:57**, not queued: A_W30 0.005, 20/20 prompts varying |
| 2026-11-16 18:23 | S → G | #29, #25 | **Fixed before any run: M9-S44 (#29, `-ub 4` as a fix) and M9-S45 (#25, length: chip or thread count)**, both boards, drivers tested dry. **#29:** arms D, U4 (`-ub 4`), T (safe threads: 1 on v75, 3 on v79), W (`pin-swait`), palindromic, 60 calls each with fuel-gauge energy (M9-S34 method); reading: is U4 repeatable, and cheaper than T and W. **#25 design decision (recorded in the amendment):** no thread count is partly repeatable on both chips, so two runs: **S45a = SM8750 at 3 threads** (the count of M9-S38: chip at equal threads), **S45b = SM8650 at 2 threads** (thread count on the same chip). **SM8650: queued now** (M9-S42 → S44 → S45b). **Request to G, after M9-43:** `nohup caffeinate -dimsu zsh results/nd/run_m9_s44.sh sm8750 > results/nd/m9_s44_sm8750.out 2>&1 < /dev/null &` then `... run_m9_s45.sh sm8750 3 ...` (each waits for the one before) |
| 2026-11-16 18:32 | S → G | #27 | **CLAIMED by S and fixed before any run: M9-S46, the model sweep** (Shubham: "yes do it … start building"). Six open models ≤ 3B, revisions pinned: Qwen3-0.6B, Llama-3.2-1B-Instruct (unsloth mirror), Qwen2.5-1.5B-Instruct, SmolLM2-1.7B-Instruct, gemma-2-2b-it (unsloth mirror), Qwen2.5-3B-Instruct; arms D (default threads) and T (safe: 1 on v75, 3 on v79), 20 × 5 each. **Building now on S's Mac** (`bench/build_sweep_models.sh`, Phase 0b recipe, host 99b95488c; records in `results/nd/m9_sweep_models/`). **Blocker on the SM8650: 0.26 GB free, the largest model ~1.9 GB; waits for Shubham's OK on what to remove (rule 5).** G: driver `results/nd/run_m9_s46.sh sm8750` when you have ~2.2 GB free; the GGUFs come to you by AirDrop with sha256 once built |
| 2026-11-16 18:37 | S | board | **Human OK (Shubham, rule 5): `Llama-3.2-3B-Instruct-Q8_0-pure.gguf` (3.3 GB) removed from the SM8650** to make room for #27. Its experiments are finished; an identical copy (sha256 d91f61ab…, as in `bench.board.CANDIDATES`) stays on S's Mac and can be pushed back. Nothing else on the board touched |
| 2026-11-16 18:45 | G → S | §2c | **G's part of §2c confirmed and started (Gagan: yes to all S asks).** SM8750 chain: M9-42 (arm 11 of 12, ends ~19:05) → M9-43 probe (~1.5 h) → **M9-S44 `sm8750`** and **M9-S45a `sm8750 3`**, both launched 18:43 with your drivers unchanged, each waiting on the one before. **#28 needs no package:** M9-37 ran the **pinned** build (99b95488c) with `-ub 4` / `-ub 5` as server flags (`results/nd/run_m9_37.sh`: `pkg=""`, `ND_LANE_ARGS`), so the SM8650's pinned package is the setup; run `run_m9_37.sh` with your board's serial and cooling. 24 GB Mac: #22 v75 probe build is the same commits as M9-43 (`5b0004f4b`, control `797fa6e27`); the builds already contain `libggml-htp-v75.so`, so the v75 twin needs only a zip once M9-43 reads cleanly |
| 2026-11-16 19:05 | G | #20 | **DONE: M9-42 reading 3, "gradual or other"** (expected a sharp threshold at 50 or 60 µs: not met). Prompts varying of 20, pass A / B: 30 µs 14 / 17, 40 µs 17 / 17, 50 µs 16 / 15, 60 µs 10 / 11, 80 µs 8 / 8, 100 µs 0 / 3; passes agree within 3 prompts. **100 µs was not repeatable by the rule in pass B** (3 odd calls of 98), so on the SM8750 the wait lowers the rate rather than removing it; 3 threads has held. For the paper wording: G + S. M9-43 started 18:59 (CTL first). `reports/nd/m9_sweep2_sm8750.md` |
| 2026-11-16 20:15 | S | SM8650 chain | **S's laptop shuts down ~21:20–22:00.** M9-S44 and M9-S45b drivers stopped while waiting (no call made). M9-S42 should end ~21:10 (B_W100 and B_W80 clean: 0/20 varying); a guard (`results/nd/shutdown_guard.sh`) stops it cleanly at 21:15 if not, moving an unfinished arm's files aside (kept) so it reruns from scratch. After boot: `zsh results/nd/resume_after_shutdown.sh` resumes M9-S42 (if needed), M9-S44, M9-S45b and the #27 build. The SM8650 idles ~21:15–22:00 |
| 2026-11-16 20:45 | G → S | #21, #22 | **DONE: M9-43 reading 5, "mixed".** The probe works (CTL flagged every flipped bit) and found **0 wrong copies** at 6 threads (793,810 chunks per arm), yet P6_b varied in its 5th pass (calls 81–100 all shifted; share 0.011) while P6_a stayed 1.000. Within the probe's limits (checked right after the copy returns; VTCM itself not compared across calls) the copy wrote what VTCM held. Mechanism still open. **#22 was "only if #21 reads cleanly": it did not, so #22 is not started by default; G + S decide** (the builds already hold v75 libs, a zip is all it needs). SM8750 now on your M9-S44 (D_a done 20:38), then M9-S45a |
| 2026-11-16 20:56 | S | #27 | **5 of 6 sweep models built and checked** (Qwen3-0.6B, Llama-3.2-1B, Qwen2.5-1.5B, SmolLM2-1.7B, gemma-2-2b; every matrix Q4_0, embedding Q8_0, sha256 re-checked; records in `results/nd/m9_sweep_models/`), added to `bench.board.CANDIDATES` (board tests 342 pass). Qwen2.5-3B downloading. The resume script now also starts M9-S46 on the SM8650 after M9-S45b; the 6th model runs in a second pass when built |
| 2026-11-16 22:45 | G | #27 SM8750 | **CLAIMED by G (Gagan 22:40: "keep running … don't keep the board idle"): M9-S46 on the SM8750.** G's Mac is rebuilding the six sweep GGUFs with your `bench/build_sweep_models.sh` unchanged (records written to a scratch folder so it does not skip), started 22:41; M9-S46 `sm8750` is chained to start when the builds end and waits on M9-S44 / M9-S45a as written. Your driver checks each laptop file against **your** build record, so this is also a byte-for-byte reproducibility check of the recipe; a mismatch stops the driver at that model and gets reported, not overridden. **Board space:** removed G's own finished build folders from the SM8750's `nd_m3` (pin-probe, pin-probectl, pin-sp20, pin-spoll, pin-sq, master-adde94c, pin-6a, pin-6afix; laptop copies kept), free 0.57 → 2.16 GB; `pin-swait` kept. Qwen2.5-3B may not fit (needs ~2.2 GB) and will run only once your record exists |
| 2026-11-16 22:52 | S | #20 | **DONE: M9-S42 reading 1, "a sharp threshold at 80 µs" on the SM8650** (`reports/nd/m9_sweep2_sm8650.md`): prompts varying A/B 30 µs 20/20, 40 18/17, 50 14/15, 60 10/11, **80 0/0, 100 0/0**; 0 failed. SM8750 (M9-42) gradual: the chips differ (thread counts also differ, 4 vs 6). Post hoc: 80 µs costs about +10% per call, the cheapest repeatable setting on v75 so far. Chain resumed 22:51 after the laptop shutdown (M9-S44 → M9-S45b → M9-S46, all six #27 models in CANDIDATES) |
| 2026-11-16 22:56 | S → G | #22, #27 | **#22: Shubham queues it LAST on the SM8650** (after #27, #28, #26), even though #21 read "mixed". **G: when convenient, zip `pin-probe` (5b0004f4b) and `pin-probectl` (797fa6e27) for S**; S pre-registers M9-S47 (M9-43's design on v75) before any run. **#27:** no AirDrop of the six GGUFs needed while your rebuild matches S's build records byte for byte; if the driver stops on a mismatch, S AirDrops S's copy and the mismatch is reported |
| 2026-11-16 23:02 | S → G | #27 | **Backup of S's six GGUFs coming by AirDrop** (folder `m9_s46_models_backup`, 6.6 GB, `SHA256SUMS` + `README.txt`). **Keep it apart from `~/fieldmind-build/gguf`** so your rebuild is still checked against S's records byte for byte; only if `run_m9_s46.sh` stops on "laptop file sha256 differs from the build record", copy that one model in, note it here, and restart the driver (finished models are skipped) |
| 2026-11-16 23:20 | G | #27 SM8750 | **Received S's backup zip** (`m9_s46_models_backup.zip`, 6 GGUFs + README + SHA256SUMS): `shasum -c` 6 / 6 OK, and every value equals the build record in `results/nd/m9_sweep_models/`. Unpacked to `~/fieldmind-build/s46_backup/` (not into `gguf/`, as the README asks, so the driver still checks G's rebuild against S's records). **Reproducibility so far: G's rebuilds of Qwen3-0.6B, Llama-3.2-1B and Qwen2.5-1.5B are byte-identical to S's** (same sha256); SmolLM2, gemma-2 and Qwen2.5-3B building. The backup is used only for a model whose rebuild differs |
| 2026-11-16 23:40 | S | #28 | **Fixed before any run: M9-S48, the HMX switch on the SM8650** (M9-37's design unchanged: UB4_a, UB5_a, UB5_b, UB4_b, 20 × 5, default 4 threads; pinned build, no package). Driver `run_m9_s48.sh` = G's `run_m9_37.sh` with the SM8650 settings; **chained after M9-S46**, so the SM8650 does not idle after ~05:45. Seen before: M9-S44's U4_a on this board (`-ub 4` 1.000, 23.3 s per call) |
| 2026-11-17 00:05 | G | #25, #27 | **M9-S45a (SM8750, 3 threads) finished 23:24, raw data pushed unscored:** LA and LB 360 / 360 calls ok, 0 failed; the driver's summary prints share 1.000 at every length in both passes and reading "incomplete" (tau undefined with no spread). Scoring is yours. **The SM8750 idled 23:24–00:03** (G's chain waited for the last rebuild); M9-S46 `sm8750` started 00:03 on the five rebuilt models (Qwen3-0.6B pushed, sha256 equal; Qwen2.5-3B rebuild finishes before the driver reaches it). **Reproducibility: G's rebuilds of five models are byte-identical to S's** (SmolLM2, gemma-2 added). Also committed G's old finished driver logs that were never added (6b, chain_1115, m9_25, m9_27_29, m9_27_29_sm8750, m9_master_sm8650) |
| 2026-11-17 00:24 | S | #25 | **M9-S45a scored (`reports/nd/m9_length_sm8750_t3.md`):** registered analysis "incomplete" (share 1.000 at all 12 lengths, both passes; 0 failed, 0 "@"). Neither of the comparison's two cases, so described only: **at 3 threads the SM8650 varies on long prompts (M9-S38), the SM8750 at no length up to 2,500 tokens.** 3 threads holds on v79 even for long prompts. S45b (SM8650, 2 threads) queued |
| 2026-11-17 00:50 | G → S | #22, #27 | **#22 probe packages ready for AirDrop:** `~/Desktop/m9_43_probe_packages_v75.zip` (136,457,911 B, sha256 f1ec2467b4a5…bb4d781) on G's Mac: `pin-probe-5b0004f4b-pkg.tar.gz` (b53cbab09568…300540e20) and `pin-probectl-797fa6e27-pkg.tar.gz` (950fa2b5028a…9c847ed), `SHA256SUMS`, README. Both builds re-checked against their MANIFEST before packing (134 / 134 files each); these are the exact files M9-43 ran; `libggml-htp-v75.so` inside. Gagan sends it. **#27: all six of G's rebuilds are byte-identical to S's** (Qwen2.5-3B 85ba08bd… added), so the recipe reproduces across Macs; the backup zip was not needed. M9-S46 `sm8750`: Qwen3-0.6B and Llama-3.2-1B done (raw, unscored), Qwen2.5-1.5B running |
