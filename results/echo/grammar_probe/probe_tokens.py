"""Diagnostic (not a test): for a few TEP one-word prompts, the first-token alternatives with and without the yes/no
grammar, to see whether the reply and p(yes) measure the same thing."""
import json, sys
sys.path.insert(0, '.')
from bench import reading_test as R
from fieldmind.runtime.llm_backend import LlamaServerBackend
url, label = sys.argv[1], sys.argv[2]
doc = json.load(open('reports/data/reading_requests_tep.json'))
be = LlamaServerBackend(url=url, lane='laptop', model_file=label, temperature=0.0, seed=0, timeout_s=300.0, cache_prompt=False)
n = 0
for req in doc['requests'][:6]:
    for line in sorted(R.case_texts(req['prompt']))[:2]:
        p = R.per_case_prompt(req['prompt'], line)
        g = be.generate(p, role='diagnostician', max_tokens=2, grammar=R.YES_NO_GBNF, top_logprobs=20)
        f = be.generate(p, role='diagnostician', max_tokens=2, top_logprobs=20)
        t = g.token_probs[0]
        alts = sorted([(a, round(v, 2)) for a, v in [(t.get('token'), t.get('logprob'))] + list(t.get('top') or [])
                       if (a or '').strip().lower() in ('yes', 'no')], key=lambda x: -x[1])
        print(f"{label} id {req['id']} line {line}: grammar reply {g.text!r} | free reply {f.text!r} | p_yes {R.yes_prob(g.token_probs):.3f} | yes/no alts {alts[:6]}")
        n += 1
