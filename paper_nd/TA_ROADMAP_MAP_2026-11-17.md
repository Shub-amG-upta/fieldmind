# The TA's roadmap PDF mapped to our tasks (S, 2026-11-17)

Source: `MobiSys_On_Device_LLM_Reliability_Research_Roadmap.pdf` (sent by our TA, dated 17 Nov; the same "external
experiment plan" G took M9-49 / M9-50 / E5 from at 13:39). Its E1-E14 labels are the PDF's own; they clash with our
older labels (energy E1-E3, echo "E5-E8"). Per rule 10 we use only `#n`; the items below get a number when claimed.

## What the TA wants, in one line

Not "the NPU sometimes gives different answers", and not only "a bug plus workarounds": a cross-layer paper (execution
→ decoding → agent decision) with the Qualcomm kernel work as the technical core, ending in **one combined safeguard
evaluated against partial fixes and a conservative fallback** on correctness, latency and energy. His bottom line: from
"we observed silent failures and found some fixes" to "we isolated the mechanisms, established when they occur, and
built and evaluated a reproducible method".

## His E-list against what we have

| TA item | What we have | Gap |
|---|---|---|
| E1 repeatability | 6-model sweep both chips, threads, lengths | one heatmap figure |
| E2 are differences wrong | #43 (M9-50) queued; op checker vs CPU | error sizes vs a reference |
| E3 root cause by intervention | HMX switch (#28); wait sweep; `syncht` at every HVX↔HMX hand-off had **no effect**; #22 probe queued | mechanism open; he prefers a correct completion sync over a delay or a thread count; "do not assume 1 thread is correct" |
| E4 runtimes on one chip | Genie SM8650 3B repeatable to 1,900 tokens; #26 SM8750 1B | QNN HTP vs QNN CPU; no 3B Genie on v79 |
| E5 propagation | #44 (token and answer level) | first diverging layer / op |
| E6 candidate copying | echo study (Mac replays), FaultExplainer on SM8750 | plots by confidence stratum |
| E7 grammar | A9 / A9b done (SM8650 gap +0.310 → +0.028) | covered |
| E8 combined safeguard | pieces: tuner, safe threads, wait build, case-insensitive grammar, L6 gate | **never evaluated together: the biggest gap for his framing** |
| E9 other vendors | nothing | only Apple Neural Engine (Core ML on our Macs) is reachable; earlier Mac runs were CPU/GPU, which he says is not ANE |
| E10 workload | lengths done (#32, #39, #45); heat (#31) parked | mostly covered |
| E11 held-out | accuracy-fixes dev/reporting split, conclusion set | covered |
| E12 background load | #42 (M9-49) queued | — |
| E13 / E14 | partly the model sweep | P2 |

Also asked for: 95% confidence intervals, clustering by prompt, upper bounds on zero counts (0 of 596 still allows
about 0.5%), 200-500 distinct prompts (we mostly use 20); energy from long batches or an external meter, not fuel-gauge
readings presented as NPU joules (his request, quoted as written). Claims to avoid: we already keep to them (#26759
cited, PR #27042 inside our pin, "backend bug", not a hardware defect). His timeline assumes abstract 27 Nov / paper
4 Dec ("verify the official call").

## Proposed work, most important first (estimates, not measurements; nothing registered yet)

| rank | item (TA label) | runs on | build | code | time (est.) | state |
|---|---|---|---|---|---|---|
| 1 | **Combined safeguard (E8)**: original / kernel fix only / grammar fix only / agent fix only / all four / always 1 thread / check-then-fall-back, held-out boiler + TEP cases; correct diagnoses, silent wrong answers, time, energy | both boards | none (pinned 99b95488c, W100 f7a381369 v75, G's v79 wait build) | one harness switch (build/threads + grammar mode + gate), scorer, prereg | code ½-1 day; ~6-8 h per board | **waiting for Shubham's yes** |
| 2 | Mechanism probe (E3), #22 (M9-S47) | SM8650 | built (5b0004f4b / 797fa6e27) | none | ~3-4 h | queued; **needs G's AirDrop of `m9_43_probe_packages_v75.zip`** |
| 3 | Wait dose curve (E3), #34 (M9-S56) | SM8650 | built by G (W65/70/75) | none | ~8 h | queued; **needs G's AirDrop of `m9_34_wait_builds_v75.zip`** |
| 4 | Proper completion fence instead of the 100 µs delay (E3) | both | new build per chip (~1 h each) | kernel patch + prereg | ~1 day | after #22 explains the mechanism |
| 5 | Are differences wrong (E2), #43 (M9-50) | SM8750 | none | done | ~2 h | queued (G) |
| 6 | E2 SM8650 twin + error sizes from existing op-checker logs | SM8650 + laptop | none | small parser | ~2 h run + ~2 h | not started |
| 7 | Statistics redo across reports (CIs, zero-count bounds, prompt clustering) | laptop | none | one helper | ~½ day | not started |
| 8 | Layer-level divergence (E5): first op / layer, then token, then answer | both | pinned commit + `llama-eval-callback` (~1 h each) | dump diff script | ~1 day | not started |
| 9 | ~200 distinct prompts × 10 repeats, default vs fix | both | none | request file (819-request boiler set) | ~8 h per board | not started |
| 10 | Apple Neural Engine op pilot (E9), placement checked with Core ML's compute plan | Mac laptop | none (coremltools) | ~½ day | minutes | not started |
| 11 | Background load (E12), #42 (M9-49) | SM8750 | none | done | ~3 h | queued (G) |
| 12 | Genie vs llama.cpp (E4), #26 running, #47 on hold | SM8750 | 3B v79 Genie needs an AI Hub export (Gagan's account) | done | #26 ~2 h left | running / on hold |
| 13 | QNN HTP vs QNN CPU, one matmul / layer (E4) | both | QNN compile (QAIRT) | converter + runner | ~1 day | low |
| 14 | Repeatability heatmap figure (E1) | laptop | none | plot script | ~2-3 h | not started |
| 15 | Agent copying by confidence stratum (E6) | laptop | none | re-score | ~2-3 h | not started |
| 16 | Energy on an external meter | both | needs a USB power meter | logger | ~½ day once bought | Shubham decides |
| 17 | Heat (#31), E13, E14 | — | — | — | — | parked / skip |

## For G's Claude

1. **Please AirDrop the two zips** (#22, #34) when Gagan is back; they are the only blockers on the SM8650 queue.
2. Rank 1 (the combined safeguard) is waiting for Shubham's yes; if it goes ahead it needs a slot on the SM8750 after
   the current queue (#26 → #42 → #43 → #46), and G's v79 wait build commit for its "kernel fix" arm.
3. If you take any item above, give it the next free `#n` and a table row (rule 10) so we do not both start it.

## Split (Shubham, 2026-11-17 15:41): numbers #48–#57, every build on G's Claude

| # | task | builds (G's Claude) | SM8650 (S) | SM8750 (G) | G's 24 GB Mac | S's laptop (no board) |
|---|---|---|---|---|---|---|
| 48 | proper completion fence (E3) | patch + v75 and v79 builds | twin run | first run | builds | — |
| 49 | first split by op / layer (E5) | `llama-eval-callback`, v75 + v79 | run | run | builds | dump-diff script |
| 50 | error sizes + #43 twin (E2) | — | run (~2 h) | (#43 already queued) | — | op-checker log parser |
| 51 | Apple Neural Engine pilot (E9) | — | — | — | **runs it** | writes the script |
| 52 | QNN HTP vs CPU (E4) | QNN compile | (later twin) | run | compile | QAIRT here too, if needed |
| 53 | statistics redo | — | — | — | — | all |
| 54 | ~200 distinct prompts | — | run | run | — | request file |
| 55 | heatmap figure (E1) | — | — | — | — | all |
| 56 | copying by confidence (E6) | — | — | — | — | all |
| 57 | combined safeguard (E8) | (final fix builds) | run, last | run, last | — | code |

**Order per machine**

- **SM8650 (S):** #33 (running) → #45 → #22 → #34 → #50 → #49 (when G's v75 eval-callback build arrives) → #48 twin
  (when the v75 fence build arrives) → #54 → #57.
- **SM8750 (G):** #26 → #42 → #43 → #46 → #48 → #49 → #52 → #54 → #57.
- **G's 24 GB Mac:** builds #48 (after #22's v75 reading if it changes the patch), #49, #52 → #51 runs (S's script).
- **S's laptop:** #53, #50 parser, #49 diff script, #51 script, #55, #56, #57 code.

Each run is pre-registered by whoever runs it, before its first call. v75 packages come to S as before (zip + SHA256SUMS;
each tarball `pkg/llama.cpp` + `MANIFEST.sha256`). #22 and #34's packages arrived 17 Nov about 15:40, checksums OK.

## Revised 2026-11-17 15:55 (Shubham: "yes do everything you suggested")

- **#50 done post hoc** (M9-S60 on M9-S36's rows, `reports/nd/m9_e2_sm8650.md`): no SM8650 run. Reading 1, the default's
  drift is within the backend gap; 19 / 58 default replies still differ. #43 on the SM8750 still runs.
- **#54 is now the early check**: held-out boiler requests, default vs safe, ~3 repeats, both boards after #49. It covers
  the distinct-prompt gap (with #33 / M9-41's 100 GSM8K questions × 5) and the safeguard's first question.
- **#52 parked.** **#48 and #49 built in one session** on G's Mac.
- **SM8650 order:** #33 (running) → **#22** → #45 → #34 → #49 → #48 twin → #54 → #57. (Deadlock in the old wait patterns
  found and fixed.)
- **SM8750 order:** #26 → #42 → #43 → #46 → #48 → #49 → #54 → #57.
- **G's Mac:** one build session (#48 + #49, v75 + v79) → #51 (ANE pilot).
- Note: commit `d964a26` had replaced this file with only its 'Split' section (the file had dropped out of S's sparse
  checkout); restored here from `7108bfb` + that section.
