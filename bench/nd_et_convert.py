"""#63: Hugging Face Llama 3.2 3B Instruct -> the Meta-format files ExecuTorch's Qualcomm llama example reads
(consolidated.00.pth, params.json, tokenizer.model). Host-side; needs torch + safetensors (not the agent's stdlib rule).

    python bench/nd_et_convert.py <hf_dir> <out_dir>
    python bench/nd_et_convert.py --selftest <hf_dir>

Weights: key renames as ExecuTorch's own HF converters (examples/models/granite/convert_weights.py), plus undoing the
q/k row permutation that HF's convert_llama_weights_to_hf applies for its rotate_half RoPE (Meta's RoPE rotates
adjacent pairs). params.json: DERIVED from config.json (ffn size checked against Meta's rule). tokenizer.model:
tiktoken ranks (base64 of the token bytes, rank) for the 128,000 ordinary tokens of tokenizer.json, bytes recovered
through the GPT-2 byte-to-unicode table.
Self-test (an independent route, not the inverse algebra): for one layer and random hidden states, attention scores
q.k after RoPE computed the HF way (rotate_half on the HF weights) and the Meta way (complex rotation of adjacent pairs
on the converted weights) must agree.
"""
from __future__ import annotations

import base64
import json
import os
import sys

import torch
from safetensors.torch import load_file

MAP = {
    "model.embed_tokens.weight": "tok_embeddings.weight",
    "model.norm.weight": "norm.weight",
    "lm_head.weight": "output.weight",
    "self_attn.q_proj.weight": "attention.wq.weight",
    "self_attn.k_proj.weight": "attention.wk.weight",
    "self_attn.v_proj.weight": "attention.wv.weight",
    "self_attn.o_proj.weight": "attention.wo.weight",
    "input_layernorm.weight": "attention_norm.weight",
    "post_attention_layernorm.weight": "ffn_norm.weight",
    "mlp.gate_proj.weight": "feed_forward.w1.weight",
    "mlp.down_proj.weight": "feed_forward.w2.weight",
    "mlp.up_proj.weight": "feed_forward.w3.weight",
}


def unpermute(w: torch.Tensor, n_heads: int) -> torch.Tensor:
    """Inverse of HF's permute(w, n_heads, d1, d2) = w.view(n, d1/n/2, 2, d2).transpose(1, 2).reshape(d1, d2)."""
    d1, d2 = w.shape
    return w.view(n_heads, 2, d1 // n_heads // 2, d2).transpose(1, 2).reshape(d1, d2)


def load_hf(hf_dir: str) -> dict:
    single = os.path.join(hf_dir, "model.safetensors")
    if not os.path.exists(os.path.join(hf_dir, "model.safetensors.index.json")) and os.path.exists(single):
        return dict(load_file(single))                  # the 1B ships one unsharded file
    idx = json.load(open(os.path.join(hf_dir, "model.safetensors.index.json")))["weight_map"]
    out = {}
    for shard in sorted(set(idx.values())):
        out.update(load_file(os.path.join(hf_dir, shard)))
    return out


def params(cfg: dict) -> dict:
    dim, multiple_of = cfg["hidden_size"], 256

    def ffn_of(m: float) -> int:                     # Meta's FFN sizing rule (llama/model.py)
        f = int(m * int(2 * (4 * dim) / 3))
        return multiple_of * ((f + multiple_of - 1) // multiple_of)
    # Meta's published params use 1.0 (3B) and 1.5 (1B); take the one that reproduces HF's intermediate_size
    fits = [m for m in (1.0, 1.3, 1.5) if ffn_of(m) == cfg["intermediate_size"]]
    assert fits, ("no published ffn_dim_multiplier reproduces", cfg["intermediate_size"])
    mult = fits[0]
    assert cfg["rope_scaling"]["rope_type"] == "llama3" and cfg["rope_scaling"]["factor"] == 32.0
    return {"dim": dim, "ffn_dim_multiplier": mult, "multiple_of": multiple_of, "n_heads": cfg["num_attention_heads"],
            "n_kv_heads": cfg["num_key_value_heads"], "n_layers": cfg["num_hidden_layers"], "norm_eps": cfg["rms_norm_eps"],
            "rope_theta": cfg["rope_theta"], "use_scaled_rope": True, "vocab_size": cfg["vocab_size"]}


def convert(sd: dict, cfg: dict) -> dict:
    nh, nkv = cfg["num_attention_heads"], cfg["num_key_value_heads"]
    out = {}
    for k, v in sd.items():
        if k.startswith("model.layers."):
            _, _, i, rest = k.split(".", 3)
            nk = f"layers.{i}.{MAP[rest]}"
            if rest == "self_attn.q_proj.weight":
                v = unpermute(v, nh)
            elif rest == "self_attn.k_proj.weight":
                v = unpermute(v, nkv)
        else:
            nk = MAP[k]
        out[nk] = v
    if "output.weight" not in out:                     # tied embeddings (Llama 3.2 small models)
        out["output.weight"] = out["tok_embeddings.weight"]
    return out


def bytes_to_unicode() -> dict:
    bs = list(range(ord("!"), ord("~") + 1)) + list(range(ord("¡"), ord("¬") + 1)) + list(range(ord("®"), ord("ÿ") + 1))
    cs = bs[:]
    n = 0
    for b in range(256):
        if b not in bs:
            bs.append(b)
            cs.append(256 + n)
            n += 1
    return dict(zip(bs, map(chr, cs)))


def tiktoken_ranks(tok_json: dict) -> list[tuple[bytes, int]]:
    inv = {c: b for b, c in bytes_to_unicode().items()}
    vocab = tok_json["model"]["vocab"]
    special = {t["id"] for t in tok_json.get("added_tokens", [])}
    out = [(bytes(inv[ch] for ch in tok), rank) for tok, rank in vocab.items() if rank not in special]
    out.sort(key=lambda x: x[1])
    assert [r for _, r in out] == list(range(len(out))), "ranks are not 0..n-1"
    return out


def _rope_hf(x, pos, theta, hd):
    inv = 1.0 / (theta ** (torch.arange(0, hd, 2).float() / hd))
    f = torch.outer(pos.float(), inv)
    emb = torch.cat([f, f], -1)
    rot = torch.cat([-x[..., hd // 2:], x[..., :hd // 2]], -1)
    return x * emb.cos() + rot * emb.sin()


def _rope_meta(x, pos, theta, hd):
    inv = 1.0 / (theta ** (torch.arange(0, hd, 2).float() / hd))
    f = torch.polar(torch.ones(len(pos), hd // 2), torch.outer(pos.float(), inv))
    xc = torch.view_as_complex(x.float().reshape(*x.shape[:-1], hd // 2, 2))
    return torch.view_as_real(xc * f).flatten(-2)


def selftest(hf_dir: str) -> float:
    cfg = json.load(open(os.path.join(hf_dir, "config.json")))
    hd, nh, nkv, theta = cfg["head_dim"], cfg["num_attention_heads"], cfg["num_key_value_heads"], 10000.0
    sd = load_hf(hf_dir)
    wq, wk = sd["model.layers.3.self_attn.q_proj.weight"].float(), sd["model.layers.3.self_attn.k_proj.weight"].float()
    torch.manual_seed(0)
    h = torch.randn(7, cfg["hidden_size"])
    pos = torch.arange(7)

    def scores(q, k, rope):
        q = rope(q.view(7, nh, hd).transpose(0, 1), pos, theta, hd)
        k = rope(k.view(7, nkv, hd).transpose(0, 1), pos, theta, hd).repeat_interleave(nh // nkv, 0)
        return q @ k.transpose(-1, -2)

    a = scores(h @ wq.T, h @ wk.T, _rope_hf)
    b = scores(h @ unpermute(wq, nh).T, h @ unpermute(wk, nkv).T, _rope_meta)
    rel = ((a - b).abs().max() / a.abs().max()).item()
    print(f"selftest: max |HF - Meta| / max |HF| attention score = {rel:.3e}")
    return rel


def main(argv: list[str]) -> int:
    if argv[0] == "--selftest":
        return 0 if selftest(argv[1]) < 1e-5 else 1
    hf_dir, out_dir = argv
    os.makedirs(out_dir, exist_ok=True)
    cfg = json.load(open(os.path.join(hf_dir, "config.json")))
    json.dump(params(cfg), open(os.path.join(out_dir, "params.json"), "w"), indent=1)
    torch.save(convert(load_hf(hf_dir), cfg), os.path.join(out_dir, "consolidated.00.pth"))
    ranks = tiktoken_ranks(json.load(open(os.path.join(hf_dir, "tokenizer.json"))))
    with open(os.path.join(out_dir, "tokenizer.model"), "w") as f:
        for b, r in ranks:
            f.write(f"{base64.b64encode(b).decode()} {r}\n")
    print(f"wrote {out_dir}: params.json, consolidated.00.pth, tokenizer.model ({len(ranks)} ranks)")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
