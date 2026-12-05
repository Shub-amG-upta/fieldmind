"""#63 / M9-S71: token files for ExecuTorch's qnn_llama_runner (--tokenized_prompt: raw little-endian uint64).

    python bench/nd_et_tokens.py <hf_dir> <requests.json> <out_dir>

Each prompt is formatted exactly as qnn_llama_runner formats a Llama 3 prompt itself (get_formatted_prompt, no system
prompt) and begins with <|begin_of_text|>, which the runner adds only on its text path:
  <|begin_of_text|><|start_header_id|>user<|end_header_id|>\\n\\n{prompt}<|eot_id|><|start_header_id|>assistant<|end_header_id|>\\n\\n
Writes p<id>.bin per prompt and lengths.json ({id: n_tokens}); seq_len per call = n_tokens + 60 (the agent's cap).
"""
from __future__ import annotations

import json
import os
import struct
import sys

from tokenizers import Tokenizer

BOS = "<|begin_of_text|>"
TEMPLATE = "<|start_header_id|>user<|end_header_id|>\n\n{p}<|eot_id|><|start_header_id|>assistant<|end_header_id|>\n\n"


def tokens(tok: Tokenizer, prompt: str) -> list[int]:
    return tok.encode(BOS + TEMPLATE.format(p=prompt), add_special_tokens=False).ids


def main(hf_dir: str, requests: str, out: str) -> int:
    tok = Tokenizer.from_file(os.path.join(hf_dir, "tokenizer.json"))
    os.makedirs(out, exist_ok=True)
    lengths = {}
    for r in json.load(open(requests))["requests"]:
        ids = tokens(tok, r["prompt"])
        assert ids[0] == 128000 and ids[-1] == 271, ids[-3:]          # BOS first; ends with the assistant header's "\n\n"
        with open(os.path.join(out, f"p{r['id']}.bin"), "wb") as f:
            f.write(struct.pack(f"<{len(ids)}Q", *ids))
        lengths[str(r["id"])] = len(ids)
    json.dump(lengths, open(os.path.join(out, "lengths.json"), "w"), indent=1)
    print(f"{len(lengths)} token files, lengths {min(lengths.values())}-{max(lengths.values())}")
    return 0


if __name__ == "__main__":
    sys.exit(main(*sys.argv[1:]))
