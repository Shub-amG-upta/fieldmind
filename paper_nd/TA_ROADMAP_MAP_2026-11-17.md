
## Split (Shubham, 2026-11-17 15:50): numbers #48–#57, every build on G's Claude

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
each tarball `pkg/llama.cpp` + `MANIFEST.sha256`). #22 and #34's packages arrived 17 Nov 15:40, checksums OK.
