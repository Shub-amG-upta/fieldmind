"""#51 / M9-52: is Apple's Neural Engine bit-for-bit repeatable on LLM-shaped work? Core ML (coremltools) on the Mac.

    <venv with coremltools, Python <= 3.13>/bin/python -m bench.nd_ane run --out results/nd/m9_ane_mac
    python -m bench.nd_ane analyse results/nd/m9_ane_mac

Cases (fp16, Llama 3.2 3B sizes, random weights and inputs from fixed seeds): a single matmul at several row counts
(1, 4, 5, 8, 64, 512: below and above the 4/5-row point where llama.cpp switches to HMX on Hexagon), the feed-forward
chain (gate / up 3072 -> 8192, SiLU, multiply, down 8192 -> 3072), and one decoder layer (RMSNorm, grouped-query
attention with 24 query / 8 KV heads of 128, causal mask, feed-forward). Each case is converted to an ML program,
its compute plan is read (a case counts only if every matmul / attention op prefers the Neural Engine), then run
REPS times in one process and FRESH times with a fresh model load each, and once on CPU_ONLY (the backend gap).
Rows: one per case with the hash of every output. coremltools is imported only by `run` (the analysis is stdlib).
"""
from __future__ import annotations

import argparse
import collections
import hashlib
import json
import os
import sys
import time

REPS = 500           # DESIGN (range 200-2,000): runs per case in one process
FRESH = 20           # DESIGN (range 10-50): fresh model loads per case, one run each
HID, FFN, NQ, NKV, HD = 3072, 8192, 24, 8, 128
COMPUTE_OPS = ("matmul", "linear", "scaled_dot_product_attention", "einsum", "conv")


def odd_runs(hashes: list[str]) -> int:
    """Runs whose output differs from the most common output."""
    if not hashes:
        return 0
    top = collections.Counter(hashes).most_common(1)[0][1]
    return len(hashes) - top


def reading(cases: list[dict]) -> str:
    """M9-52: over the cases placed on the Neural Engine."""
    ne = [c for c in cases if c.get("on_ne")]
    if not ne:
        return "no case on the Neural Engine"
    odd = [c["odd_warm"] + c["odd_fresh"] for c in ne]
    if all(o == 0 for o in odd):
        return "ANE repeatable at this depth"
    if any(o >= 2 for o in odd) or sum(1 for o in odd if o >= 1) >= 2:
        return "ANE varies"
    return "other"


def _build_cases():
    import numpy as np
    import coremltools as ct
    from coremltools.converters.mil import Builder as mb
    from coremltools.converters.mil.mil import types

    def w(seed, *shape):
        return (np.random.default_rng(seed).standard_normal(shape) * 0.02).astype(np.float16)

    cases = []
    spec = lambda n: [mb.TensorSpec(shape=(1, n, HID), dtype=types.fp16)]  # noqa: E731
    W = w(1, HID, FFN)

    def mk_matmul(n):          # factories: mb.program treats default arguments as model inputs
        @mb.program(input_specs=spec(n), opset_version=ct.target.macOS15)
        def p(x):
            return mb.matmul(x=x, y=W, name="y")
        return p
    for n in (1, 4, 5, 8, 64, 512):
        cases.append((f"matmul_n{n}", n, mk_matmul(n)))
    Wg, Wu, Wd = w(2, HID, FFN), w(3, HID, FFN), w(4, FFN, HID)
    def mk_ffn(n):
        @mb.program(input_specs=spec(n), opset_version=ct.target.macOS15)
        def p(x):
            g = mb.silu(x=mb.matmul(x=x, y=Wg))
            u = mb.matmul(x=x, y=Wu)
            return mb.matmul(x=mb.mul(x=g, y=u), y=Wd, name="y")
        return p
    for n in (5, 64, 512):
        cases.append((f"ffn_n{n}", n, mk_ffn(n)))
    Wq, Wk, Wv, Wo = w(5, HID, NQ * HD), w(6, HID, NKV * HD), w(7, HID, NKV * HD), w(8, NQ * HD, HID)
    def rms(x):            # RMSNorm from primitives (MIL has no rms_norm op); gamma = 1
        ms = mb.reduce_mean(x=mb.mul(x=x, y=x), axes=[-1], keep_dims=True)
        return mb.mul(x=x, y=mb.rsqrt(x=ms, epsilon=np.float16(1e-5)))

    def mk_layer(n):
        mask = np.triu(np.full((n, n), -1e4, dtype=np.float16), 1).reshape(1, 1, n, n)

        @mb.program(input_specs=spec(n), opset_version=ct.target.macOS15)
        def p(x):
            h = rms(x)
            q = mb.transpose(x=mb.reshape(x=mb.matmul(x=h, y=Wq), shape=[1, n, NQ, HD]), perm=[0, 2, 1, 3])
            k = mb.transpose(x=mb.reshape(x=mb.matmul(x=h, y=Wk), shape=[1, n, NKV, HD]), perm=[0, 2, 1, 3])
            v = mb.transpose(x=mb.reshape(x=mb.matmul(x=h, y=Wv), shape=[1, n, NKV, HD]), perm=[0, 2, 1, 3])
            k = mb.tile(x=k, reps=[1, NQ // NKV, 1, 1])
            v = mb.tile(x=v, reps=[1, NQ // NKV, 1, 1])
            a = mb.scaled_dot_product_attention(query=q, key=k, value=v, attn_mask=mask)
            a = mb.reshape(x=mb.transpose(x=a, perm=[0, 2, 1, 3]), shape=[1, n, NQ * HD])
            x2 = mb.add(x=x, y=mb.matmul(x=a, y=Wo))
            h2 = rms(x2)
            f = mb.matmul(x=mb.mul(x=mb.silu(x=mb.matmul(x=h2, y=Wg)), y=mb.matmul(x=h2, y=Wu)), y=Wd)
            return mb.add(x=x2, y=f, name="y")
        return p
    for n in (64, 512):
        cases.append((f"layer_n{n}", n, mk_layer(n)))
    return cases


def run(out_dir: str, reps: int = REPS, fresh: int = FRESH) -> list[dict]:
    import numpy as np
    import coremltools as ct
    os.makedirs(out_dir, exist_ok=True)
    rows = []
    for name, n, prog in _build_cases():
        path = os.path.join(out_dir, f"{name}.mlpackage")
        m = ct.convert(prog, convert_to="mlprogram", minimum_deployment_target=ct.target.macOS15,
                       compute_units=ct.ComputeUnit.CPU_AND_NE, compute_precision=ct.precision.FLOAT16)
        m.save(path)
        plan = ct.models.compute_plan.MLComputePlan.load_from_path(path=m.get_compiled_model_path(),
                                                                     compute_units=ct.ComputeUnit.CPU_AND_NE)
        placement = collections.Counter()
        for op in plan.model_structure.program.functions["main"].block.operations:
            if any(k in op.operator_name for k in COMPUTE_OPS):
                u = plan.get_compute_device_usage_for_mlprogram_operation(op)
                dev = type(u.preferred_compute_device).__name__ if u else "none"
                placement[f"{op.operator_name}:{dev}"] += 1
        on_ne = bool(placement) and all(k.endswith("MLNeuralEngineComputeDevice") for k in placement)
        x = np.random.default_rng(100 + n).standard_normal((1, n, HID)).astype(np.float16)
        h = lambda a: hashlib.sha256(np.ascontiguousarray(a).tobytes()).hexdigest()[:16]  # noqa: E731
        t0 = time.time()
        warm = [h(m.predict({"x": x})["y"]) for _ in range(reps)]
        t_warm = (time.time() - t0) / reps
        fresh_h = [h(ct.models.MLModel(path, compute_units=ct.ComputeUnit.CPU_AND_NE).predict({"x": x})["y"])
                   for _ in range(fresh)]
        ne_out = m.predict({"x": x})["y"].astype(np.float32)
        cpu_out = ct.models.MLModel(path, compute_units=ct.ComputeUnit.CPU_ONLY).predict({"x": x})["y"].astype(np.float32)
        row = {"case": name, "n_rows": n, "on_ne": on_ne, "placement": dict(placement), "reps": reps, "fresh": fresh,
               "warm_hashes": warm, "fresh_hashes": fresh_h, "distinct_warm": len(set(warm)),
               "distinct_fresh": len(set(fresh_h)), "odd_warm": odd_runs(warm), "odd_fresh": odd_runs(fresh_h),
               "fresh_equals_warm_mode": collections.Counter(warm).most_common(1)[0][0] == collections.Counter(fresh_h).most_common(1)[0][0],
               "ne_vs_cpu_max_abs": float(np.max(np.abs(ne_out - cpu_out))), "mean_run_s": t_warm,
               "laptop_time": time.strftime("%Y-%m-%d %H:%M:%S")}
        rows.append(row)
        with open(os.path.join(out_dir, "rows.jsonl"), "a") as f:
            f.write(json.dumps(row) + "\n")
        print(name, "on_ne", on_ne, "distinct warm/fresh", row["distinct_warm"], row["distinct_fresh"],
              "odd", row["odd_warm"], row["odd_fresh"], "NE-CPU", round(row["ne_vs_cpu_max_abs"], 4), flush=True)
    return rows


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="what", required=True)
    r = sub.add_parser("run")
    r.add_argument("--out", required=True)
    r.add_argument("--reps", type=int, default=REPS)
    r.add_argument("--fresh", type=int, default=FRESH)
    a_ = sub.add_parser("analyse")
    a_.add_argument("dir")
    a = ap.parse_args(argv)
    if a.what == "run":
        run(a.out, a.reps, a.fresh)
        return 0
    cases = [json.loads(ln) for ln in open(os.path.join(a.dir, "rows.jsonl")) if ln.strip()]
    print(json.dumps({"cases": [{k: c[k] for k in ("case", "on_ne", "distinct_warm", "distinct_fresh", "odd_warm",
                                                   "odd_fresh", "fresh_equals_warm_mode", "ne_vs_cpu_max_abs")}
                                for c in cases], "reading": reading(cases)}, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
