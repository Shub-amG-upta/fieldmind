# Number audit of the paper drafts (2026-11-13)

**Scope:** every number with at least 2 digits in `paper_nd/00_abstract.md` to `08_limits.md`.

**First pass (automatic):** each number was searched for in `reports/nd/*.md`, `paper_nd/figures/CAPTIONS.md` and the
figure CSVs.
- **Result:** every number appears there, except:
  - section numbers;
  - arXiv IDs (they are in `paper_nd/outline.md`, the related-work list);
  - the two setup figures below.
- **Limit:** this checks only that each number exists in a report, not that it supports the sentence it is in. A
  sentence-level read is still needed before submission.

**Setup figures traced by hand:**
| number | where | source | check |
|---|---|---|---|
| HTP0 buffer 1,911.90 MiB | 03_setup | `reports/phase0b_board_setup.md`; m9 lane logs | present |
| prompts 526–865 tokens (median 725), replies 22–46 (median 31), 406 calls | 03_setup | `results/benchmarks/bevideas_A1` | **re-derived on 2026-11-13 from the run files: 406 diagnostician NPU calls, prompt 526 / 725 / 865, reply 22 / 31 / 46. Equal.** |

**Still to do before final:**
- a sentence-level read of every number against its report;
- the citations marked TODO in `references.bib`.
