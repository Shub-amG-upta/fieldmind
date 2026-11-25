"""ST-1a (reports/nd/m9_cause_prereg.md, Amendment ST-1a): a full LLM on the Apple Neural Engine, ANEMLL's Llama 3.2 1B.

Host-side runner for G's Mac. Runs ANEMLL's Core ML parts (embeddings, FFN with its KV-cache state, LM head split into 8
logit chunks) the way ANEMLL's own chat.py does (prefill in batches of 64, then one `infer` step per generated token),
greedy, a fixed answer cap and no early stop, and stores per generated token {"id", "logprob", "top"}: the same schema as
llama.cpp's `tokens`, top-20 log-probabilities computed in float32 from the ANE's logits, so `bench.nd_tune.record_hash`,
`bench.nd_stress analyse` and `bench.nd_audit_textlevel` apply unchanged.

    python bench/nd_ane_llm.py prepare <model_dir> reports/data/nd_m9_first20.json --out results/nd/st1a_mac/prompt_ids.json
    python bench/nd_ane_llm.py pilot   <model_dir> results/nd/st1a_mac/prompt_ids.json [--cap 60]
    python bench/nd_ane_llm.py run     <model_dir> results/nd/st1a_mac/prompt_ids.json --session A_a --reps 15 --cap 60 \
                                   --out results/nd/st1a_mac/A_a.jsonl [--max-len 824]

Runs in a Python with coremltools, numpy, tokenizers and jinja2 (G's `~/fieldmind-build/venv-coreml313`). Never on a board.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import subprocess
import sys
import time
from pathlib import Path

import numpy as np

TOP_K = 20             # the same top alternatives as every llama.cpp ND run (bench.nd_probs TOP_K)
DATE = "26 Jul 2024"   # the pinned date string every ND run renders (Llama 3 template default)
BATCH = 64             # ANEMLL prefill batch (meta.yaml batch_size)


# ---------------------------------------------------------------------------------------------- pure helpers (tested)
def token_record(logits: np.ndarray, top_k: int = TOP_K) -> tuple[int, dict]:
    """Greedy pick and the llama.cpp-schema record for one step, from the full vocabulary's logits.
    Log-probabilities in float32 (log-softmax with the max subtracted); top-k by value, ties by lower id."""
    x = np.asarray(logits, dtype=np.float32).reshape(-1)
    m = np.max(x)
    lse = m + np.log(np.sum(np.exp(x - m, dtype=np.float32), dtype=np.float32), dtype=np.float32)
    lp = (x - lse).astype(np.float32)
    chosen = int(np.argmax(x))
    order = np.lexsort((np.arange(x.size), -lp))[:top_k]
    top = {str(int(i)): float(lp[i]) for i in order}
    return chosen, {"id": chosen, "logprob": float(lp[chosen]), "top": top}


def causal_mask(length: int) -> np.ndarray:
    """ANEMLL chat.py make_causal_mask(length, 0): 0 on and below the diagonal, -inf above (float16)."""
    mask = np.full((1, 1, length, length), -np.inf, dtype=np.float16)
    r = np.arange(length).reshape(length, 1)
    c = np.arange(length).reshape(1, length)
    mask[:, :, c <= r] = 0
    return mask


def render_prompts(model_dir: str, requests_path: str) -> dict:
    """Render each request once with the model's own chat template (user message, generation prompt, pinned date)."""
    import jinja2
    from tokenizers import Tokenizer
    tc = json.loads(Path(model_dir, "tokenizer_config.json").read_text())
    tok = Tokenizer.from_file(str(Path(model_dir, "tokenizer.json")))
    env = jinja2.Environment()
    env.globals["raise_exception"] = lambda msg: (_ for _ in ()).throw(ValueError(msg))
    tpl = env.from_string(tc["chat_template"])
    doc = json.loads(Path(requests_path).read_text())
    out = []
    for r in doc["requests"]:
        text = tpl.render(messages=[{"role": "user", "content": r["prompt"]}], bos_token=tc.get("bos_token", "<|begin_of_text|>"),
                          add_generation_prompt=True, date_string=DATE)
        ids = tok.encode(text, add_special_tokens=False).ids
        out.append({"id": r["id"], "length": len(ids), "ids": ids})
    return {"source": requests_path, "source_sha256": hashlib.sha256(Path(requests_path).read_bytes()).hexdigest(),
            "date_string": DATE, "template": "tokenizer_config.json chat_template", "requests": out}


def file_hashes(model_dir: str) -> dict:
    """sha256 of every file under the model folder (logged before any call)."""
    out = {}
    for p in sorted(Path(model_dir).rglob("*")):
        if p.is_file():
            out[str(p.relative_to(model_dir))] = hashlib.sha256(p.read_bytes()).hexdigest()
    return out


# ---------------------------------------------------------------------------------------------- the model
class AneLlama:
    def __init__(self, model_dir: str, compute_units: str = "CPU_AND_NE"):
        import coremltools as ct
        import yaml
        from tokenizers import Tokenizer
        self.dir = Path(model_dir)
        meta = yaml.safe_load((self.dir / "meta.yaml").read_text())["model_info"]["parameters"]
        self.ctx = int(meta["context_length"])
        self.split = int(meta.get("split_lm_head", 8))
        cu = getattr(ct.ComputeUnit, compute_units)
        prefix = meta.get("model_prefix", "llama")
        ffn = sorted(self.dir.glob(f"{prefix}_FFN_PF*.mlmodelc"))       # 1 chunk (1B 0.3.4) or 4 (3B 0.2.0)
        assert ffn, f"no FFN chunk in {self.dir}"
        self.embed = ct.models.CompiledMLModel(str(self.dir / meta["embeddings"]), cu)
        # every chunk runs in order and shares one KV-cache state made by the first chunk (chat.py create_unified_state)
        self.infer = [ct.models.CompiledMLModel(str(f), cu, function_name="infer") for f in ffn]
        self.prefill = [ct.models.CompiledMLModel(str(f), cu, function_name="prefill") for f in ffn]
        self.n_chunks = len(ffn)
        self.head = ct.models.CompiledMLModel(str(self.dir / meta["lm_head"]), cu)
        self.tok = Tokenizer.from_file(str(self.dir / "tokenizer.json"))
        self.mask = causal_mask(self.ctx)
        self.compute_units = compute_units

    def _logits(self, hidden: np.ndarray) -> np.ndarray:
        out = self.head.predict({"hidden_states": hidden.astype(np.float16)})
        return np.concatenate([out[f"logits{i}"] for i in range(1, self.split + 1)], axis=-1)[0, -1, :]

    def generate(self, ids: list[int], cap: int) -> dict:
        """Greedy, exactly `cap` tokens (no early stop), a fresh KV-cache state per call."""
        t0 = time.perf_counter()
        state = self.prefill[0].make_state()
        n = len(ids)
        if n + cap > self.ctx:
            raise ValueError(f"prompt {n} + cap {cap} > context {self.ctx}")
        seq = list(ids)
        pos = 0
        while pos < n:                                       # prefill, as chat.py run_prefill
            end = min(pos + BATCH, n)
            batch = np.zeros((1, BATCH), dtype=np.int32)
            batch[0, :end - pos] = seq[pos:end]
            hidden = self.embed.predict({"input_ids": batch})["hidden_states"]
            for chunk in self.prefill:
                hidden = chunk.predict({"hidden_states": hidden.astype(np.float16),
                                        "position_ids": np.arange(pos, pos + BATCH, dtype=np.int32),
                                        "causal_mask": self.mask[:, :, pos:pos + BATCH, :],
                                        "current_pos": np.array([pos], dtype=np.int32)}, state)["output_hidden_states"]
            pos = end
        tokens = []
        p = n                                                 # chat.py generate_next_token(pos=p): re-run token p-1
        for _ in range(cap):
            hidden = self.embed.predict({"input_ids": np.array([[seq[p - 1]]], dtype=np.int32)})["hidden_states"]
            for chunk in self.infer:
                hidden = chunk.predict({"hidden_states": hidden.astype(np.float16),
                                        "position_ids": np.array([p - 1], dtype=np.int32),
                                        "causal_mask": self.mask[:, :, p - 1:p, :],
                                        "current_pos": np.array([p - 1], dtype=np.int32)}, state)["output_hidden_states"]
            chosen, rec = token_record(self._logits(hidden))
            tokens.append(rec)
            seq.append(chosen)
            p += 1
        reply = self.tok.decode([t["id"] for t in tokens], skip_special_tokens=True)
        return {"status": "ok", "reply": reply, "tokens": tokens, "latency_ms": (time.perf_counter() - t0) * 1000}


def therm() -> dict:
    """macOS thermal state without root (pmset); no degrees Celsius are available (a registered limit)."""
    try:
        out = subprocess.run(["pmset", "-g", "therm"], capture_output=True, text=True, timeout=10).stdout
        return {"pmset_therm": " ".join(out.split())[:300]}
    except Exception as e:  # never fatal
        return {"pmset_therm_error": str(e)[:200]}


def ordered(reqs: list, offset: int = 0) -> list:
    """The prompt list rotated to start at position `offset` (ST-1a2 P: two processes, lists offset by 10, as M9-S101g)."""
    if not reqs:
        return []
    k = offset % len(reqs)
    return reqs[k:] + reqs[:k]


def run(model: AneLlama, prompts: dict, session: str, reps: int, cap: int, out_path: str, max_len: int | None = None,
        therm_every: int = 12, offset: int = 0) -> dict:
    """reps passes over the prompts (rep-major), one row per call, as bench.nd_stress run; a thermal row every 12 calls."""
    kept = [r for r in prompts["requests"] if max_len is None or r["length"] <= max_len]
    dropped = [r["id"] for r in prompts["requests"] if r not in kept]
    reqs = ordered(kept, offset)
    os.makedirs(os.path.dirname(out_path) or ".", exist_ok=True)
    counts = {"ok": 0, "error": 0}
    n = 0
    with open(out_path, "a") as f, open(out_path.replace(".jsonl", ".therm.jsonl"), "a") as ft:
        for rep in range(reps):
            for r in reqs:
                if n % therm_every == 0:
                    ft.write(json.dumps({"session": session, "call": n, "laptop_time": time.strftime("%Y-%m-%dT%H:%M:%S%z")}
                                        | therm()) + "\n")
                    ft.flush()
                try:
                    res = model.generate(r["ids"], cap)
                except Exception as e:  # recorded, never retried
                    res = {"status": "error", "error": f"{type(e).__name__}: {e}"[:300], "reply": None, "tokens": [],
                           "latency_ms": None}
                counts[res["status"]] += 1
                f.write(json.dumps({"id": r["id"], "length": r["length"], "lane": "ane", "session": session,
                                    "rep": rep, "call": n, "cap": cap, "runtime": "anemll-coreml"} | res) + "\n")
                f.flush()
                n += 1
    return {"calls": n, "dropped": dropped} | counts


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("prepare"); p.add_argument("model_dir"); p.add_argument("requests"); p.add_argument("--out", required=True)
    q = sub.add_parser("pilot"); q.add_argument("model_dir"); q.add_argument("prompts"); q.add_argument("--cap", type=int, default=60)
    r = sub.add_parser("run"); r.add_argument("model_dir"); r.add_argument("prompts")
    r.add_argument("--session", required=True); r.add_argument("--reps", type=int, required=True)
    r.add_argument("--cap", type=int, required=True); r.add_argument("--out", required=True)
    r.add_argument("--max-len", type=int, default=None)
    r.add_argument("--offset", type=int, default=0, help="start the prompt list at this position (two-process arm)")
    r.add_argument("--compute-units", default="CPU_AND_NE", choices=["CPU_AND_NE", "ALL", "CPU_AND_GPU", "CPU_ONLY"],
                   help="M9-G4: Core ML compute units (default CPU_AND_NE, unchanged)")
    h = sub.add_parser("hashes"); h.add_argument("model_dir")
    a = ap.parse_args(argv)
    if a.cmd == "prepare":
        doc = render_prompts(a.model_dir, a.requests)
        Path(a.out).parent.mkdir(parents=True, exist_ok=True)
        Path(a.out).write_text(json.dumps(doc))
        print(json.dumps({"out": a.out, "sha256": hashlib.sha256(Path(a.out).read_bytes()).hexdigest(),
                          "lengths": [r["length"] for r in doc["requests"]]}))
    elif a.cmd == "hashes":
        print(json.dumps(file_hashes(a.model_dir), indent=1))
    elif a.cmd == "pilot":
        prompts = json.loads(Path(a.prompts).read_text())
        req = prompts["requests"][0]
        out = {}
        for cu in ("CPU_AND_NE", "CPU_ONLY"):
            m = AneLlama(a.model_dir, cu)
            m.generate(req["ids"], 4)                      # load / warm
            res = [m.generate(req["ids"], a.cap) for _ in range(2)]
            out[cu] = {"median_ms": float(np.median([x["latency_ms"] for x in res])),
                       "same_twice": res[0]["tokens"] == res[1]["tokens"], "reply": res[0]["reply"][:120],
                       "first_ids": [t["id"] for t in res[0]["tokens"][:8]]}
        out["ne_vs_cpu_same_ids"] = out["CPU_AND_NE"]["first_ids"] == out["CPU_ONLY"]["first_ids"]
        print(json.dumps(out, indent=1))
    else:
        prompts = json.loads(Path(a.prompts).read_text())
        print(json.dumps(run(AneLlama(a.model_dir, a.compute_units), prompts, a.session, a.reps, a.cap, a.out, a.max_len, offset=a.offset)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
