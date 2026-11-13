# Status: what is done, what is running, what is left (2026-11-13, 02:10)

> **Update 2026-11-13 12:00:**
> - **Board:** QIDK unplugged by the human. Shubham's S3 is paused at cell 2 (resume: `cd ~/projects/fieldmind-bc &&
>   nohup caffeinate -dimsu zsh results/run_s3_sm8750.sh &`). M9-7 B (gemma and Qwen2.5 on v79) is paused before any call.
> - **Done since 02:10:**
>   - F3 (invalid: NPU "@" degeneration);
>   - Qwen3, 100-prompt and temperature tests;
>   - m10, m1c and m6 reports;
>   - M9-7 A (v79 operation checker).
> - **Paper:** every section is drafted (`paper_nd/00_abstract.md`, `01`–`08`), with figures 1–3 in `paper_nd/figures/`.
>   Next: an advisor read, citations, and checking every number against its report.

Two lines of work share the boards:
- **our nondeterminism paper** (branch `nd-paper`, this repo);
- **Shubham's handoff runs** (branch `bc-runs`, worktree `~/projects/fieldmind-bc`).

All plant data is synthetic. **No energy numbers exist:** the SM8750's battery readings come from a "Debug_Board"
emulation and do not follow load (details below).

Full plan and findings: `paper_nd/PROGRESS.md`. Every run: `reports/nd/INDEX.md`.

---

## 1. Done

### Nondeterminism paper (`nd-paper`)
| what | result | report |
|---|---|---|
| m1, m1b, m2, m3, m4, m5, m8, m8b (SM8650, 9–12 Nov) | NPU answers vary (Llama 18%, Qwen3 11% of pairs); not grammar, 8-bit or heat; long prompts vary more; the upstream fix doesn't help; CPU fixed per boot | `reports/nd/` |
| **m9 on the SM8650** (12 Nov evening) | one NPU thread makes repeated calls bit-identical (2.1× slower); mostly HMX attention on this chip | `reports/nd/m9_cause.md` |
| **m9 on the SM8750** (12 Nov night) | one thread **and two threads** make calls bit-identical (2.1× and **1.26×**); on this chip it lives in the HMX matrix multiply, not attention | `reports/nd/m9_cause_sm8750.md` |
| **m6 analysis** (agent decisions, 18 new episodes) | replies differ on 87 of 3,559 ticks; the top cause on 7; right vs wrong 0; belief-only immune | `reports/nd/m6_decisions.md` |
| related-work check, including llama.cpp issues | prior kernel-level report llama.cpp #26759 (HMX attention, v75) must be cited | `paper_nd/outline.md` |

### SM8750 board setup (12–13 Nov)
- **Pushed and checked by sha256:**
  - the pinned llama.cpp (99b95488c, with the v79 library);
  - Llama 3B, Qwen3, gemma-1b, Qwen2.5;
  - the SM8650 backup: bev-decider, Laya, LiteRT files, prompts (21 of 21 files match its manifest);
  - the old logs, into `logs_sm8650_backup/`.
- **Deleted on the human's instruction:** the previous user's model folders `models/gemma` (gemma-4 E2B) and
  `models/qwen` (Qwen3.5-2B). Their other files (Genie, QAIRT, whisper) are untouched.

### Shubham's handoff (`bc-runs`)
| item | result | where |
|---|---|---|
| echo replay (11–12 Nov, Mac) | outcome 4: bigger models leave line 1 but are not better | `reports/echo_replay.md` (sched-study) |
| echo causes E5–E8 (12 Nov, Mac, 8 models) | data complete, **not scored** | `results/echo/` |
| **agreements** S2, S3, F3 | recorded as agreed by Gagan, 13 Nov 00:35 ("just agree"); Shubham not consulted | `HANDOFF_MAC_RUNS.md`, `reports/sched_fix.md`, `reports/ext_faultexplainer_prereg.md` |
| **S1** reading-speed check (SM8750) | NPU with the paper's flags: prefill 457.5 tok/s, decode 18.3 (alone); 436.2 / 17.2 with the CPU lane busy | `results/sched_s1_sm8750/` |
| **S2** part D, 6 calibrated_finish cells (SM8750) | Cranfield **passes** (keeps up at 3 s against fixed's 4 s, same accuracy); boiler **not decidable as written** (5 s not in the arm list); no calls went to the CPU lane | `reports/sched_fix.md` (results section) |

---

## 2. Running now (SM8750)
| what | progress | expected end |
|---|---|---|
| **F3** FaultExplainer F1: our 3B on the NPU, 108 calls, about 70 s each | 10 / 108 at 02:08 | about 04:00 |

## 3. Queued: starts automatically, in this order
| what | arms | expected |
|---|---|---|
| **M9-2** Qwen3 on the SM8750 (20 prompts) | baseline, 1 thread, 2 threads, baseline, MM_SELECT=1, `-fa off` | about 04:10 → 05:40 |
| **M9-3** Llama on all 100 prompts | baseline, 2 threads, 1 thread, baseline | about 05:40 → 08:30 |

Nothing in M9 starts after 13 Nov 14:00 (amendment M9-4). Drivers: `results/nd/run_m9_after_s2f3.sh`, then
`run_m9_overnight.sh`.

---

## 4. Left to run (needs a slot or a decision)
| what | board | time | status |
|---|---|---|---|
| **S3**: more episodes, 3 repeats (Shubham item 7) | SM8750 | 2–3 nights | agreed; **not queued**. Could start after M9-3 (about 08:30) if the board is free |
| S2 boiler at 5 s (one cell) | SM8750 | about 20 min | would settle the boiler part of the part D rule; not in the agreed arm list |
| S2 cell 3 rerun cool | SM8750 | about 15 min | optional; cell 3 started at 54.9 °C |
| 2 threads on the SM8650 | **SM8650** (by arrangement) | about 30 min | tests whether the cheap fix holds on v75 |
| X2, P3 (Shubham) | SM8750 | – | wait until the echo results are scored |
| P2 energy (Shubham) | – | – | needs an external power meter |
| Qwen3 repeat tests (m1) and the m4 probe on the SM8750 | SM8750 | about 3 h | the plan's item #2 |
| GPU (Adreno 830) and Qualcomm Genie comparison | SM8750 | hours to 2 days | the plan's item #3; Genie files from the earlier user are on the board |
| a llama.cpp patch that fixes the HMX thread order (the cheap fix and the mechanism) | build on the Mac, test on the board | 1–2 days | the plan's item #1 |

## 5. Left to do on the laptop
| what | for |
|---|---|
| reports for M9-2 and M9-3, when done | paper |
| F3 scoring (`bench/ext_faultexplainer.py`) and a short F3 report | Shubham |
| scoring the echo-causes results (E5–E8): the rules are still DRAFT | Shubham |
| ~~benchmark-reliability numbers~~ **done 13 Nov** (`reports/nd/m10_bench_reliability.md`) | paper, the plan's item #4 |
| missing reports: ~~phone (m1c)~~ **done 13 Nov** (`reports/nd/m1c_phone.md`); ~~reboot section of m1~~ already in `reports/nd/m1_repeat.md`; re-checked 13 Nov from the raw files (s6 = s1 on 100/100 requests; s6 differs from s4 on the same 25 as s1) | paper |
| **writing**: abstract draft by 24 Nov, registration 27 Nov, paper 4 Dec | paper |

## 6. Housekeeping
- **Push both branches.** The network blocks GitHub's port 22, so use port 443:
  ```
  cd ~/projects/fieldmind && git push --progress ssh://git@ssh.github.com:443/Gagan-453/field-mind.git nd-paper
  cd ~/projects/fieldmind-bc && git push --progress ssh://git@ssh.github.com:443/Gagan-453/field-mind.git bc-runs
  ```
  Tell Shubham before pushing `bc-runs`.
- Keep the Mac on its charger during board runs.
- **Energy:** the SM8750 has no usable on-board power reading.
  - Under full NPU and CPU load, `current_now` stayed at idle levels.
  - `power_now` = 0, and the charge counter is fixed.
  - An external meter on the board's power input, logged on the laptop, would work with `bench/energy.py`.
