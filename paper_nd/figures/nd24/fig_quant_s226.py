"""Figure data for the quantization-vs-race subsection (M9-S226, SM8650 / 8 Gen 3, pinned llama.cpp 99b95488c).

Reads the registered run's rows (results/nd/m9_s226_sm8650/<model>__<format>/{N1,D}.jsonl) with bench.nd_s226's own
answer / modal / wilson functions and writes quant_s226.dat (one row per model, percent of 80 prompts, Wilson 95 %).
Three measures per model and level (text = reply string, top = the agent's top-ranked diagnosis):
  quant   Q4_0 vs the reference format, both at one HVX thread (race-free): the registered Q
  thread  default (4 HVX threads) answers repeat across its two reps but differ from the one-thread answer
  rerun   the two default reps differ from each other (run-to-run change of the default)
thread + rerun = the registered race share R (a prompt is in at most one of the two).
    env -u PYTHONPATH .venv/bin/python paper_nd/figures/nd24/fig_quant_s226.py
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
from bench.nd_s226 import by_prompt, load, modal, wilson  # noqa: E402

RUN = ROOT / "results/nd/m9_s226_sm8650"
# y position (1 = bottom), model key, reference format (registered: F16, Q8_0 where F16 is missing)
MODELS = [(5, "llama3b", "Q8_0"), (4, "qwen3", "Q8_0"), (3, "llama1b", "F16"), (2, "gemma1b", "F16"), (1, "qwen05", "F16")]


PINNED = ROOT / "results/nd/m9_s230_sm8650"   # M9-S230 part B: Llama quant pairs re-run with the template date pinned
PINNED_MODELS = ("llama1b", "llama3b")        # registered: part B read "differs" (llama1b text), so both Llama quant shares
                                              # come from the date-pinned rows
RACE_PINNED = ROOT / "results/nd/m9_s231_sm8650"  # M9-S231: Llama race arms with the date pinned; read "differs" for llama1b. Its 3B arms could
RACE_PINNED_MODELS = ("llama1b",)                 # not run (SM8650 gone): 3B thread / rerun stay M9-S226's (M9-S231b amendment, paper decision)


def counts(model: str, ref: str, lv: str) -> dict:
    q4 = (RACE_PINNED if model in RACE_PINNED_MODELS else RUN) / f"{model}__Q4_0"
    n1, dd = by_prompt(load(q4 / "N1.jsonl"), lv), by_prompt(load(q4 / "D.jsonl"), lv)
    rn1 = by_prompt(load(RUN / f"{model}__{ref}" / "N1.jsonl"), lv)
    ps = sorted(set(n1) & set(dd) & set(rn1))
    assert model not in RACE_PINNED_MODELS or len(set(n1) & set(dd)) == len(ps), (model, lv)
    rerun = sum(len(set(dd[p])) > 1 for p in ps)
    thread = sum(len(set(dd[p])) == 1 and dd[p][0] != modal(n1[p]) for p in ps)
    quant = sum(modal(n1[p]) != modal(rn1[p]) for p in ps)
    if model in PINNED_MODELS:
        pa = by_prompt(load(PINNED / f"B_{model}__Q4_0" / "N1.jsonl"), lv)
        pb = by_prompt(load(PINNED / f"B_{model}__{ref}" / "N1.jsonl"), lv)
        pp = sorted(set(pa) & set(pb))
        assert len(pp) == len(ps), (model, lv, len(pp), len(ps))
        quant = sum(modal(pa[p]) != modal(pb[p]) for p in pp)
    return {"n": len(ps), "quant": quant, "thread": thread, "rerun": rerun}


def cols(name: str, k: int, n: int) -> list[str]:
    lo, hi = wilson(k, n)
    s = 100 * k / n
    return [f"{name}={s:.2f}", f"{name}_p={100 * hi - s:.2f}", f"{name}_m={s - 100 * lo:.2f}", f"{name}_k={k}"]


def main() -> None:
    lines, header = [], None
    for y, m, ref in MODELS:
        row = [f"y={y}", f"model={m}", f"ref={ref}"]
        for lv in ("text", "top"):
            c = counts(m, ref, lv)
            assert c["n"] == 80, (m, lv, c)
            for meas in ("quant", "thread", "rerun"):
                row += cols(f"{lv}_{meas}", c[meas], c["n"])
            row += cols(f"{lv}_race", c["thread"] + c["rerun"], c["n"])   # the registered R
            print(m, lv, c)
        keys = [x.split("=", 1)[0] for x in row]
        header = header or keys
        lines.append(" ".join(x.split("=", 1)[1] for x in row))
    out = Path(__file__).with_name("quant_s226.dat")
    out.write_text(" ".join(header) + "\n" + "\n".join(lines) + "\n")
    print("wrote", out)


if __name__ == "__main__":
    main()
