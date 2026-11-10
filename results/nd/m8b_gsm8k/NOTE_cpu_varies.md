# GSM8K: the CPU lane varies too (recorded 2026-11-10 21:30, not yet in a report)

`Llama-3.2-3B-Instruct_cpu_s1.jsonl` (pinned build, standard CPU lane `--device none -ngl 0 -t 6`, 500 / 500 ok):
- 88 / 1,000 pairs with different text, 22 / 100 questions with more than one reply (counted directly from the raw
  file with a set per id);
- 12 / 1,000 pairs with a different final number;
- accuracy per repeat 0.69–0.71.

Example, question 5: the replies part at character 79 ("we need to first calculate" vs "we need to calculate").

Every earlier CPU run (m1, m1b system requests with a grammar, m8 MMLU one letter with a grammar) had 0 differing pairs.
GSM8K is the first CPU run with no grammar and long replies (cap 256). Which of these is the cause is NOT tested.
Candidates: no grammar; reply length; multithreaded CPU arithmetic (`-t 6`) on longer sequences. The claim "the CPU lane is
deterministic" holds only for the grammar-constrained, short-reply settings measured so far.
NPU on the same 100 questions: 125 and 120 / 1,000 (s1, s2).
