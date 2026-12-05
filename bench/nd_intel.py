"""ST-1 on an Intel Core Ultra 7 (Meteor Lake) laptop with an RTX 3050 (Amendment ST-1i, reports/nd/m9_cause_prereg.md).

Does a second maker's NPU give the same answer to the same long prompt over a long session? Same 12 prompts as ST-1
(reports/data/nd_stress_ids.json, saved token ids, so the template date is fixed by construction), same greedy calls,
same scorer (bench.nd_stress analyse). Runs on the laptop itself, Windows or Linux; no adb, no board.

    python -m bench.nd_intel run-ov  --model-dir <ov_model_dir> --device NPU --session OV_NPU --reps 25 --out X.jsonl
    python -m bench.nd_intel run-llama --url http://127.0.0.1:8090 --session CUDA --reps 25 --out X.jsonl
    python -m bench.nd_stress analyse X.jsonl

OpenVINO arms send the token ids as TokenizedInputs (no tokenizer, no template), greedy, 16 new tokens; the fingerprint is
the generated token ids. llama.cpp arms reuse bench.nd_shape_run.call unchanged (temperature 0, seed 0, no prompt cache,
16 tokens, top-20 log-probabilities), as on the board.
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from bench import nd_stress as S  # noqa: E402

N_NEW = 16             # as ST-1 (bench.nd_shape_run.body n_predict)
MAX_PROMPT_LEN = 2560  # DESIGN: NPU static prompt shape must hold the 2,500-token prompts; next multiple of 256


def laptop_temps() -> dict:
    """GPU temperature from nvidia-smi when present; CPU temperature is not readable without admin tools on Windows,
    so it is logged as null rather than guessed."""
    out = {"cpu_max_c": None, "npu_max_c": None, "gpu_c": None}
    if shutil.which("nvidia-smi"):
        try:
            r = subprocess.run(["nvidia-smi", "--query-gpu=temperature.gpu", "--format=csv,noheader,nounits"],
                               capture_output=True, text=True, timeout=10)
            out["gpu_c"] = float(r.stdout.strip().splitlines()[0])
        except Exception:
            pass
    try:
        import psutil  # optional; Linux exposes coretemp
        t = psutil.sensors_temperatures() if hasattr(psutil, "sensors_temperatures") else {}
        vals = [x.current for v in t.values() for x in v if x.current]
        if vals:
            out["cpu_max_c"] = max(vals)
    except Exception:
        pass
    return out


def ov_caller(pipe, ov, n_new=N_NEW):
    """A caller(url, ids) for bench.nd_stress.run around an openvino_genai.LLMPipeline."""
    import openvino_genai as og
    cfg = og.GenerationConfig()
    cfg.max_new_tokens = n_new
    cfg.min_new_tokens = n_new   # fixed answer length, as llama.cpp's n_predict without an early stop counts
    cfg.do_sample = False

    def call(_url, ids):
        t0 = time.perf_counter()
        try:
            inp = og.TokenizedInputs(ov.Tensor([ids]), ov.Tensor([[1] * len(ids)]))
            res = pipe.generate(inp, cfg)
            toks = [int(t) for t in res.tokens[0]]
            sc = list(getattr(res, "scores", []) or [])   # ST-1i2: the answer's summed log-probability (EncodedResults)
            score = float(sc[0]) if sc else None
        except Exception as e:
            return {"status": "error", "error": str(e)[:300], "tokens": [], "runtime": "openvino",
                    "latency_ms": (time.perf_counter() - t0) * 1000}
        return {"status": "ok", "runtime": "openvino", "gen_ids": toks, "reply": json.dumps(toks), "tokens": [],
                "score": score, "score_hex": score.hex() if score is not None else None,
                "prompt_n": len(ids), "latency_ms": (time.perf_counter() - t0) * 1000}
    return call


def score_level(rows: list[dict], skip: int = 2) -> dict:
    """ST-1i2: repeatability at the probability level. Fingerprint = (generated ids, exact bits of the answer's score).
    Counts, after `skip` calls: calls differing from the prompt's most common fingerprint, prompts with more than one,
    and calls whose ids equal the most common ids but whose score bits differ (probability-only changes)."""
    import collections
    by = collections.defaultdict(list)
    for r in rows[skip:]:
        if r.get("status") == "ok" and r.get("gen_ids") is not None and r.get("score_hex") is not None:
            by[r["id"]].append((tuple(r["gen_ids"]), r["score_hex"]))
    odd = prob_only = 0
    for v in by.values():
        mode = collections.Counter(v).most_common(1)[0][0]
        odd += sum(x != mode for x in v)
        prob_only += sum(x[0] == mode[0] and x[1] != mode[1] for x in v)
    return {"calls": sum(len(v) for v in by.values()), "prompts": len(by), "odd_score_level": odd,
            "prompts_varying_score_level": sum(len(set(v)) > 1 for v in by.values()), "score_only_changes": prob_only,
            "calls_without_score": sum(1 for r in rows[skip:] if r.get("status") == "ok" and r.get("score_hex") is None)}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name in ("run-ov", "run-llama"):
        p = sub.add_parser(name)
        p.add_argument("--prompts", default="reports/data/nd_stress_ids.json")
        p.add_argument("--session", required=True)
        p.add_argument("--reps", type=int, required=True)
        p.add_argument("--out", required=True)
        p.add_argument("--temp-every", type=int, default=12)
        p.add_argument("--lengths", default=None, help="ST-2i: keep only these prompt lengths, e.g. 1400")
        p.add_argument("--n-new", type=int, default=N_NEW, help="ST-2i A2: 200")
        if name == "run-ov":
            p.add_argument("--model-dir", required=True)
            p.add_argument("--device", required=True, choices=["NPU", "GPU", "CPU"])
        else:
            p.add_argument("--url", required=True)
    a = ap.parse_args(argv)
    doc = json.load(open(a.prompts))
    if a.lengths:
        keep = {int(x) for x in a.lengths.split(",")}
        doc = {**doc, "requests": [r for r in doc["requests"] if int(r["length"]) in keep]}
    if a.cmd == "run-ov":
        import openvino as ov
        import openvino_genai as og
        props = {"MAX_PROMPT_LEN": MAX_PROMPT_LEN, "MIN_RESPONSE_LEN": a.n_new} if a.device == "NPU" else {}
        pipe = og.LLMPipeline(a.model_dir, a.device, **props)
        caller, lane = ov_caller(pipe, ov, a.n_new), "ov_" + a.device.lower()
        url = a.model_dir
    else:
        if a.n_new != N_NEW:
            raise SystemExit("--n-new applies to OpenVINO arms only")
        caller, lane, url = S.R.call, "llama", a.url
    counts = S.run(doc, url, a.session, a.reps, a.out, lane, a.temp_every, caller=caller, temp=laptop_temps)
    print(json.dumps(counts))
    return 0


if __name__ == "__main__":
    sys.exit(main())
