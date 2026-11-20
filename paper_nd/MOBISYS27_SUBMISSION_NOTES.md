# MobiSys 2027 — submission notes (for drafting the NPU paper)

Written 21 Nov 2026. Source: official CFP, https://www.sigmobile.org/mobisys/2027/call_for_papers/
Re-check the CFP before submitting; rules below are as read on 21 Nov.

## Dates (AoE, no extensions)
| step | date |
|---|---|
| Abstract registration (real title + 100+ word abstract, placeholders desk-rejected) | **27 Nov 2026** |
| Full paper | **4 Dec 2026** |
| Early rejection (end of round 1) | 26 Jan 2027 |
| Rebuttal (500 words) | 8–12 Feb 2027 |
| Final decision | 6 Mar 2027 |
| Camera-ready | 14 Apr 2027 |
| Conference, Ho Chi Minh City | 21–25 Jun 2027 |

## Rules
- **Single-blind.** Names, affiliations and contact info go ON the paper.
- **12 pages** main content incl. figures; references and appendix unlimited (reviewers need not read the appendix). Over 12 = not reviewed.
- Format: `\documentclass[sigconf,10pt]{acmart}`, PDF, US letter. Submit on https://mobisys27.hotcrp.com/
- **Author list frozen at 4 Dec.** Decide: Shubham, Gagan, Prof. Shukla, Aarav (ran ST-1i)?
- **LLM-generated text must be clearly identified in the paper.** Editing/proofreading own text is exempt. Discuss with the advisor how to handle Claude-drafted passages (rewrite or disclose).
- No hidden text aimed at LLM reviewers.
- No dual submission anywhere while under review.
- Mark conflicts of interest on HotCRP ourselves.
- One author presents **in person**, registers at the **non-student rate**. Possible open-access fee $500–750 if not at an ACM Open institution. Ask the advisor about funding.
- Review: round 1 → early reject; round 2 → rebuttal (factual corrections / answering reviewer questions only); accepted papers are **conditional**, a shepherd may demand extra experiments.
- CFP stresses "working and reproducible implementations and rigorous practical evaluation".
- Emerging Ideas track exists ("[Emerging Ideas]" title prefix); we plan the **main track**.

## arXiv
- Free. First post in a category may need an endorsement (advisor or a co-author with arXiv history in cs.DC / cs.PF / cs.LG).
- Allowed by MobiSys, not prior publication. Encouraged: **different system/method name** in the preprint than in the submission; **don't publicize** it while under review.
- Posting needs explicit yes from Shubham, Gagan and the advisor (TASKS rule 9). Benefit: dated priority vs Cai et al.

## How to write it (advisor's advice + our take)
Advisor: the idea is unusual, and reviewers often judge from the idea and a few figures.
1. **First two pages carry the paper.** Title states the finding; abstract has the key number; Figure 1 readable in 10 seconds (same prompt: NPU default answers vary vs the fix gives one answer; other runtimes alongside).
2. **Explicit contribution list** in the introduction.
3. **A sharp "how we differ from Cai et al." paragraph**: they report NPU accuracy cost (PPL > 1000 for Phi-3.5 / Qwen2.5-7B, +10–42 % vs CPU) with no repeats or thread variation; we find the race, show its cause, and fix it.
4. **Keep the depth as insurance** for the close-reading expert reviewer, the rebuttal and the shepherd: repeat runs, several chips, other runtimes as controls, Intel NPU (ST-1i, 0 / 1,800 varying) as a negative control, pre-registration.

## Open before 4 Dec
- SM8650 Phi-3.5 perplexity cell (M9-S108): decides whether perplexity is a headline.
- Author list, AI-text handling, attendance/funding: decide with the advisor.
