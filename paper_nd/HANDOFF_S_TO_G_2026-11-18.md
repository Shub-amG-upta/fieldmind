# Handoff: S side → G side (18 Nov 2026, 14:20)

Shubham asked to hand our remaining work to Gagan's Claude. This file lists **every item that is not done**, what it needs,
and what it can give the paper. Done items are in `paper_nd/TASKS.md` and `reports/nd/INDEX.md`.

## What stays on Shubham's laptop (cannot move)
The **SM8650 is cabled to Shubham's laptop**. These keep running there without any Claude session:
- Board drivers, chained by `pgrep` wait lists, in `.worktrees/nd-paper/results/nd/`: **#57 (`run_m9_s68.sh sm8650`) →
  #34 (`run_m9_s56.sh`) → M9-S69 (`run_m9_s69.sh sm8650`)**. Expected end about 22:00*.
- `sync_30min.sh` pushes the raw data to `origin/nd-paper` every 30 min (dirs `m9_safeguard_sm8650`, `m9_sweep3_sm8650`,
  `m9_layercopy_sm8650`, …). **G scores from the pushed raw rows**; no S session is needed.
- Anything new on the SM8650 (e.g. #63's twin) needs Shubham to start the driver on his laptop: push the driver, AirDrop
  the package, and write the exact start command in TASKS.

## Paper framing (agreed 18 Nov 03:40)
A measurement study: can an on-device LLM be trusted to answer the same way twice, and what does it cost an agent when it
does not? The llama.cpp NPU race is the case study; the mechanism is one section. Breadth first; no more cause-hunting.

## Every open item

| # | what | status | needs | can give the paper |
|---|---|---|---|---|
| 57 | Combined safeguard (TA E8): O / K / L / S1 arms + replayed X / CF / A, 200 held-out prompts × 3 | SM8750 ✅ "the kernel fix alone is enough"; **SM8650 running** (O_a 5 changed, K_a 0, L_a 0; S1_a running; ends ~18:30*) | **G: score the SM8650 half** from pushed raw (`bench/nd_safeguard.py`, same as your SM8750 report) and write `m9_safeguard_sm8650.md` | The systems contribution: a cheap fix gives the same decisions as 1 thread; re-asking does not fix changed answers |
| 63 | Second runtime on the same Qualcomm NPU (ExecuTorch QNN, Llama 3.2 3B) | **building on G's Mac** | the arm64 build to work; register before any call; driver named `run_m9_s71.sh` (not s63); SM8650 WAIT_FOR includes `run_m9_s68.sh`; AirDrop the v75 package + SHA256SUMS + MANIFEST to Shubham | **The most important open test.** Varies → the problem is beyond llama.cpp (much stronger paper). Repeatable → "one runtime, not the hardware", with a strong map |
| 34 | Finer wait sweep 65 / 70 / 75 µs on v75 (M9-S56) | queued on the SM8650 after #57 (~20:30*) | nothing (builds on the laptop) | Where the wait threshold sits on v75 (we know 80 µs is sharp); small, for the fix-cost section |
| M9-S69 | Layer copy-out twin on the SM8650 | queued after #34 (~22:00*) | nothing (package unpacked) | Confirms the SM8750 "does not" on v75; closes the last cause lead. Low value; skip-able |
| 60 | LiteRT-LM CPU / GPU | SM8750 done: CPU repeatable, **GPU unreachable** (Adreno shader compiler), Gemma 1B echoes the example reply | **S recommends dropping the SM8650 half** (its zip never arrived). Optional: a rerun with a model that answers properly | One more "repeatable" point on the map; weak as it stands |
| SM8750 idle | – | idle until #63 | G's choice under the no-idle rule: #34's SM8750 twin (you have the wait builds) or a #60 rerun | fills board time |
| 4 | Find the cause (umbrella) | **stopped** (Shubham, framing note) | – | Section material: narrowed to a timing race in llama.cpp's NPU backend; sync and copy-out do not fix it in the server |
| 58 | iPhone 16e Neural Engine pilot | **PAUSED** (Shubham 18 Nov) | Shubham's go-ahead, his phone, Xcode signing | A third phone NPU on the map; unlikely to vary (ANE already repeatable) |
| 23 | FaultExplainer A5 (GPT-4o) | **PAUSED** | Shubham's OpenAI key (via `read -s` only) | A cloud baseline for the agent part |
| 30 | Cai et al.'s failing model (Phi-3.5-mini) | **ON HOLD** | Shubham: Phi-3.5-mini or skip | A direct link to prior work |
| 31 | Temperature with clocks pinned | **PARKED** | a safer design (98 °C safety stop hit) | Rules out heat as the cause |
| 52 | QNN HTP vs QNN CPU direct | **PARKED** | – (Genie covers it) | – |
| 10 | Upstream llama.cpp issue | **NOT FILING** (Shubham) | Shubham's yes + the pre-filing check (rule 9) | – |
| 47 | Longer Genie test | **DROPPED** | – | – |

## Laptop work for G's Claude (no board)
1. **Score #57 SM8650** when it ends (~18:30*), then #34 (~20:30*) and M9-S69 (~22:00*). The S-side reports so far:
   `m9_batch_sm8650_18nov.md` (#54, #59, #62, M9-S67).
2. **Fix-cost table**: time, energy and repeatability for 3 threads / 100 µs / `-ub 4` on both chips, from existing reports
   (#14, #29, #33, #38, #41, #57).
3. **One-page brief for the professor and TA** (TA one-pager format: dense two-column Helvetica, blue headings, idea box,
   bordered tables): the finding in one line, the map (what varies / what does not), impact, fixes and cost, #57, cause
   status and closed paths, and four questions: is the framing strong enough; report upstream before submission; is #63
   worth the effort; MobiSys or another venue. Wait for #57 SM8650 for final numbers.
4. **Weaknesses to keep in view** (from S's 11:42 analysis): one runtime shows the problem; both chips Qualcomm; modest
   answer-level impact (lead with GSM8K 77 / 99 pairs and the "@" failures); no root-cause line; small samples (20 × 5);
   #44 #50 #56 post hoc and must be labelled so; not reported upstream.

## Rules that still apply
Pre-register before any call; board runs always win over Mac work; no idle board (skip items waiting on Shubham); no
external posting without Shubham's yes; never push to main or force-push; update format = TASKS rule 11.

## Not queued: unassigned, paused, parked, dropped — by importance to the paper (added 18 Nov, Shubham asked)

| rank | item | state | what it gives the paper | what it needs |
|---|---|---|---|---|
| 1 | **A second NPU vendor** (AMD Ryzen AI laptop NPU, or a MediaTek / Google Tensor phone) | idea, unassigned | Answers weakness 2 ("both chips Qualcomm"). If any other vendor's NPU stack varies, the paper becomes "a cross-vendor problem" | Hardware (Shubham may get an AMD NPU machine; chip model decides the software); its own runtime and model format; ~1–2 days setup |
| 2 | **#10 report upstream to llama.cpp** | NOT FILING (Shubham) | Reviewers may ask "did you tell the maintainers?"; a filed issue also stakes priority | Shubham's yes, then the pre-filing safety check (rule 9). Ask the prof / TA in the brief |
| 3 | **#30 Cai et al.'s failing model** (Phi-3.5-mini, 4-bit; a 7B does not fit) | ON HOLD (Shubham's call) | Ties our finding to prior published work: same model, same symptom, now explained | Shubham: Phi-3.5-mini or skip; S/G quantize Q4_0 pure; ~2 h board per chip |
| 4 | **#60 rerun on the SM8750 with a model that answers** (LiteRT-LM CPU) | optional | Turns a weak point into a clean "second runtime, CPU, repeatable" | A `.litertlm` model that follows the prompt (e.g. a larger Gemma); GPU stays unreachable (Adreno compiler) |
| 5 | **#34's SM8750 twin** (wait 65 / 70 / 75 µs on v79) | optional, fills the idle SM8750 | Completes the fix-cost section for v79 (the 100 µs wait is not a fix there, #35, so expect "no") | G's wait builds for v79; ~2 h board |
| 6 | **#58 iPhone 16e** (Apple A18 NPU via Core ML) | PAUSED (Shubham) | A third phone NPU on the map; likely repeatable (the Mac's ANE already is, #51) | Shubham's phone, Xcode signing, #51's Core ML cases; ~½–1 day |
| 7 | **Value-size harness** (#50 follow-up: dump the differing floats, not just byte counts) | idea, not registered | "How wrong" in numbers, not bytes; closes the TA's E2 fully | A small op-checker change + rerun of the 10 differing MUL_MAT cases on the SM8650; ~½ day |
| 8 | **#23 FaultExplainer A5 (GPT-4o)** | PAUSED | A cloud baseline for the agent part (paper part B), not the NPU study | Shubham's OpenAI key (via `read -s` only); sender already built |
| 9 | **Cause leads (ACTIVE again, Shubham 18 Nov: broad and deep)** (eval-callback repeatable but server not; the fixed 83–90-byte piece; 80 µs sharp on v75 vs gradual on v79; per-chip phase) | STOPPED (framing note) | A mechanism section; could become a fix that keeps all threads | Board time + builds; only if the prof / TA ask for the root cause |
| 10 | **LC_a's 22 "@" failures** (M9-S69 SM8750) | left recorded | Nothing new expected | – |
| 11 | **#31 temperature with clocks pinned** | PARKED (safety stop at 98 °C) | Rules heat out as a cause | A design that stays below the safety stop (lower load, shorter runs) |
| 12 | **#52 QNN HTP vs QNN CPU direct** | PARKED | Already covered: Genie (Qualcomm's own stack) is repeatable (#26) | – |
| 13 | **#47 longer Genie test** | DROPPED | Covered by #26 | – |
