# Open requests from Shubham's side (2026-11-15, 14:45)

Two things are waiting on a person. Nothing else on Shubham's side is blocked.

| # | who | what | blocks |
|---|---|---|---|
| 1 | ~~Gagan~~ | ~~AirDrop the fixed #6a package~~ **DONE 14:47**: tarball sha256 ok, 26 files equal to G's checksums; M9-S6c2 runs after M9-S31 | – |
| 2 | **Shubham** (Gagan: OK the spend) | OpenAI credit, limit and API key | A5 (GPT-4o on FaultExplainer) |

---

## 1. Gagan: AirDrop the fixed #6a package

**File:** `~/nd-m3-build/pin-6afix-63ec5dac9-pkg.tar.gz` on Gagan's Mac (Gagan's TASKS entry, 08:05).
- sha256 `95ee5545c197aa88a5c0a4535d8aa39d48eabba4dacce60daf845daff4436153`
- 48,847,007 bytes

**Send it to Shubham's Mac by AirDrop.** It lands in `~/Downloads`. Not the older `pin-6a-55dac3750-pkg.tar.gz`, which
Shubham already has (it crashes at the first perf case).

**Nothing else is needed.** The driver `results/nd/run_6c2_sm8650.sh` is already running and waiting for the file. When
the file arrives, it:
1. checks the tarball's sha256 against the value above;
2. refuses any path outside `llama.cpp/`;
3. unpacks into a new folder;
4. checks all 26 files against `results/nd/m9_opaudit2/6afix_package_files.sha256`;
5. pushes to a new board folder, `/data/local/tmp/llm/nd_m3/pin-6afix`, and checks board against laptop.

It then waits for M9-S31 (running since 14:34, about 3 h) to finish and runs M9-S6c2.

**Time on the board:** at most 16 group runs × 45 min. M9-30 took about 3.5 h on the SM8750.

---

## 2. GPT-4o on FaultExplainer (A5): OpenAI credit and key

The rules are fixed in `reports/ext_faultexplainer_prereg.md` (A5, on `fe-baseline`): model `gpt-4o-2024-08-06`, pinned;
FaultExplainer's own call settings.

**Gagan:** item 5 of `STATUS_AND_PLAN_2026-11-15.md` §10 asks for an OK on this spend. Shubham pays; the account limit
is $10.

### Cost (estimate, not measured)

| | calls | prompt tokens per call | answer tokens per call |
|---|---|---|---|
| stage 1: 9 published cases × 2 forms × 4 orderings | 72 | about 2,640–2,700 | median 520–790, max 1,400 |
| stage 2: 90 new cases × 2 forms, original order | 180 | same | same |

- **The token counts come from the A4 Mac runs** of the same prompts (Llama 3B and Qwen 7B tokenizers). GPT-4o's
  tokenizer and answer length will differ.
- **Price assumed:** `gpt-4o-2024-08-06` at $2.50 per million prompt tokens and $10 per million answer tokens. Check
  the OpenAI pricing page before paying.
- **Total:** about 0.67 M prompt tokens (about $1.7) plus about 0.13–0.35 M answer tokens (about $1.3–3.5). So about
  **$3–5**, under the $10 limit.
- **Stops cleanly:** the calls have no answer cap (FaultExplainer's setting). If the limit is reached, OpenAI refuses
  with 429, the run stops without writing a row, and it resumes later.

### Shubham: set up the account (about 10 min, browser)

On `platform.openai.com`, signed in:
1. **Settings → Billing → Add to credit balance:** $10. Turn auto-recharge **off**.
2. **Settings → Limits** (or Project → Limits): set the budget to **$10**.
3. **API keys → Create new secret key:** owned by you, in the default project; name it `fe-audit`. Copy the key once.
   **Do not paste it into chat or into any file.**

### Shubham: run it (your own terminal)

The key goes in by `read -s`, so it never appears on screen or in a file:

```zsh
cd /private/tmp/claude-501/-Users-shubhamgupta-Desktop-field-mind/97cb8bf9-7f09-49c1-b117-2c36e173b976/scratchpad/feb
read -s "OPENAI_API_KEY?OpenAI key: "; export OPENAI_API_KEY
P() { env -u PYTHONPATH .venv/bin/python bench/ext_faultexplainer.py "$@"; }

# a. one check call (about 1 cent); it should print "1 new rows" or similar, with no error
P run reports/data/ext_faultexplainer_requests.json --openai --url openai --model gpt-4o-2024-08-06 \
  --label fe_gpt4o_openai --forms eval,eval_noleak --out results/ext/fe_gpt4o_stage1.jsonl --max-calls 1

# b. stage 1: the 9 published cases, all 4 orderings (resumes after the check call; 72 calls in total)
P run reports/data/ext_faultexplainer_requests.json --openai --url openai --model gpt-4o-2024-08-06 \
  --label fe_gpt4o_openai --forms eval,eval_noleak --out results/ext/fe_gpt4o_stage1.jsonl --max-calls 72

# c. stage 2, the primary test: the 90 new cases, original order (180 calls)
P run reports/data/ext_faultexplainer_runs2_11.json --openai --url openai --model gpt-4o-2024-08-06 \
  --label fe_gpt4o_openai --forms eval,eval_noleak --only original --out results/ext/fe_gpt4o_stage2.jsonl --max-calls 180

unset OPENAI_API_KEY
```

- **After step a,** tell Claude. It checks the row before steps b and c: status ok, the served model is the
  2024-08-06 snapshot, and picks are parsed.
- **Stage 2 takes about 30–60 min** (estimate). If it stops on a 429, run the same line again; it resumes.
- **After stage 2,** tell Claude. The rows are scored by A5's rule, the result is recorded in the pre-registration, and
  it is pushed to `fe-baseline`.
- **Afterwards,** delete the key on the OpenAI page. The budget limit stays as a backstop.

---

## Not a request, for reference
- **H5 on the SM8750:** `HANDOFF_H5_NPU.md` on `fe-baseline`. Optional. Run it only if the SM8750 is idle and Gagan
  agrees.
- **M9-S31** (the SM8650 twin of M9-31) is running on the SM8650 (claimed and fixed 14:33). It needs nothing from
  anyone.
