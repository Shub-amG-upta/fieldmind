"""M9-S212: GenieX (Qualcomm's successor to Genie) through the M9-G1b / M9-S121 runners, unchanged.

    python -m bench.nd_geniex pairs reports/data/nd_stress_genie_1400.json --out <dir>/PN.jsonl --hold-c 80      (M9-G1b's plan)
    python -m bench.nd_geniex hot   reports/data/nd_stress_genie_1400.json --session BN --reps 50 --out <dir>/BN.jsonl  (M9-S121 arm B)

Only the board class is new: one `geniex-bench --accuracy` process per call (as one genie-t2t-run per call), greedy, 200 tokens. Its
"[gen ] " lines are put back into the "[BEGIN]:...[END]" form bench.nd_genie.parse_reply reads. The raw prompt text is sent unchanged: the
board's bundle folder is a copy whose chat template is a pass-through (the stock template inserts the board's date).
"""
from __future__ import annotations

import argparse
import json
import os

from bench import nd_genie, nd_genie_pair

ROOT = "/data/local/tmp/llm/nd_geniex"
MAX_TOKENS = 200        # M9-G1b / M9-S121's cap (genie_config_nd_cap200)
GEN = "[gen ] "


def gen_text(stdout: str) -> str | None:
    """The reply: the "[gen ] " lines joined; None when there is none."""
    lines = stdout.replace("\r\n", "\n").split("\n")
    gen = [ln[len(GEN):] for ln in lines if ln.startswith(GEN)]
    return "\n".join(gen) if gen else None


def npu_used(stdout: str) -> bool:
    """The final result line: the run finished, and on the NPU."""
    return "[ok  ] cell  plugin=qairt device=npu(id=NPU)" in stdout


class GenieXBoard(nd_genie.Board):
    """push_prompt / sha256 as nd_genie.Board (the bundle folder); generate runs geniex-bench."""

    def __init__(self, serial: str, prompt_file: str, root: str = ROOT):
        super().__init__(serial, f"{root}/bundle", "genie_config.json", prompt_file=prompt_file)
        self.root = root

    def generate(self, tag: str) -> tuple[int, str, str]:
        p = nd_genie._sh(self.serial, (
            f"cd {self.root}/pkg && LD_LIBRARY_PATH=./lib GENIEX_PLUGIN_PATH=./lib ADSP_LIBRARY_PATH={self.root}/pkg/lib/qairt/htp-files "
            f"./bin/geniex-bench --plugin qairt --device npu -m {self.root}/bundle --accuracy --prompt-file {self.root}/bundle/{self.prompt_file} "
            f"-n {MAX_TOKENS} --temperature 0 --seed 42"))
        t = gen_text(p.stdout)
        if t is None or not npu_used(p.stdout):
            return p.returncode, p.stdout, p.stderr            # no markers -> nd_genie counts the call as failed
        return p.returncode, f"[BEGIN]:{t}[END]", p.stderr

    def profile(self, tag: str) -> dict:
        return {}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("what", choices=["pairs", "hot"])
    ap.add_argument("requests"); ap.add_argument("--out", required=True)
    ap.add_argument("--serial", default=os.environ.get("ANDROID_SERIAL", "1d9c8f40"))
    ap.add_argument("--hold-c", type=float, default=80.0); ap.add_argument("--steps", type=int, default=nd_genie_pair.STEPS)
    ap.add_argument("--session", default="BN"); ap.add_argument("--reps", type=int, default=50)
    a = ap.parse_args(argv)
    doc = json.load(open(a.requests))
    if a.what == "pairs":
        print(nd_genie_pair.run(doc, {k: GenieXBoard(a.serial, nd_genie_pair.PF[k]) for k in ("A", "B")}, a.out, hold_c=a.hold_c, steps=a.steps))
    else:
        print(nd_genie.run(doc, GenieXBoard(a.serial, "_nd_geniex_prompt_hot.txt"), a.session, a.reps, a.out, temp_each_call=True, wall=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
