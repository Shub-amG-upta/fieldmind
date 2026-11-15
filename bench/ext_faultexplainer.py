#!/usr/bin/env python3
"""
=============================================================================
 EXTERNAL AUDIT: FaultExplainer (Khan et al., arXiv 2412.14492)
 the echo test on someone else's LLM fault-diagnosis system
 (PLAN_PAPER_B.md item 1; reports/ext_faultexplainer_prereg.md)
=============================================================================

    .venv/bin/python bench/ext_faultexplainer.py build <FaultExplainer checkout> --out requests.json
    .venv/bin/python bench/ext_faultexplainer.py run requests.json --url http://127.0.0.1:8080 \
        --model <gguf> --label <arm> --out rows.jsonl [--forms eval,app] [--only original] [--limit N]
    .venv/bin/python bench/ext_faultexplainer.py score requests.json rows.jsonl ...
    .venv/bin/python bench/ext_faultexplainer.py baseline requests.json --out code_rows.jsonl
    .venv/bin/python bench/ext_faultexplainer.py references requests.json [rows.jsonl ...]
    .venv/bin/python bench/ext_faultexplainer.py health rows.jsonl ...      (no pick is read)

`baseline` ranks the 15 causes by code alone (word overlap between the six T2 features and each
cause's line; reports/ext_faultexplainer_baseline_prereg.md) and writes rows that `score` reads like
a model's. It calls no model: it is the "model switched off" comparison, and a weak one.

FaultExplainer detects a TEP fault with PCA (T2), takes the six variables
with the largest T2 contributions, and asks an LLM which of 15 listed root
causes, IDV(1)..IDV(15), explains them ("root causes included" prompt, top 3).

`build` makes the prompts with FaultExplainer's OWN code at the audited commit:
its prompt strings (backend/prompts.py, loaded as a module) and its
generate_feature_comparison (backend/app.py, that one function, compiled from
the file's source), with the selection steps of its evaluation script
backend/test_explain.py (faults 3-15, first window of 6 consecutive T2
anomalies, top-6 T2 contributions). Nothing of FaultExplainer is copied into
this repository.

Three prompt forms:
  eval         byte-for-byte the evaluation script's GPT-4o prompt. Its LaTeX
               instruction says "start your response with
               \\subsubsection{Fault <i> ...}" where <i> is the TRUE fault
               number, and the root-cause list numbers each cause by its IDV
               number: the prompt carries the answer's index.
  eval_noleak  the same with <i> replaced by NOLEAK_LABEL.
  app          what the interactive app sends (backend/app.py /explain):
               system message + prompt + feature comparison, no LaTeX suffix.

Each form is sent in the orderings of bench.echo_test (original, two seeded
shuffles, line 1 last): the 15 root-cause lines are reordered and renumbered
1..15, each keeping its IDV label. A reply's picks are the first three
distinct IDV(k) it names (PARSE rule, fixed before any call).
=============================================================================
"""

from __future__ import annotations

import argparse
import ast
import json
import os
import re
import runpy
import sys
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from bench.echo_test import orderings  # noqa: E402

# CITED: github.com/li-group/FaultExplainer, the commit audited (cloned 2026-11-12).
EXT_COMMIT = "2fcfee975a687c350f10909eeccd1ecdd60340be"
# CITED: backend/test_explain.py: `for i in range(3, 16)`, `window_size = 6`, `.head(6)`, `seed = 12345`.
EVAL_FAULTS = tuple(range(3, 16))
WINDOW = 6
TOP_K = 6
SEED = 12345
# CITED: arXiv 2412.14492 Table 1, the aliases the paper credits as correct ("treated as correct as long
# as the model classifies the fault or its alias correctly"). Fault 15's printed alias "5, 15" is kept as
# printed (it names itself; PCA does not detect fault 15, so it is never scored).
ALIASES = {1: (8,), 2: (8,), 3: (9,), 4: (11, 14), 5: (12, 15), 8: (1, 2), 9: (3,), 11: (4, 14),
           12: (5, 15), 14: (4, 11), 15: (5, 15)}
# DESIGN: the label that replaces the true fault number in eval_noleak.
NOLEAK_LABEL = "N"
# DESIGN: answer cap (FaultExplainer sets none). The prompts are 2,470-2,641 tokens with the Llama 3.2
# chat template (counted with llama-server /tokenize, pinned build), and every lane runs -c 4096 (human
# rule), which leaves 1,455. Range 1000-1450. Affects how many long answers are cut (finish_reason "length").
MAX_TOKENS = 1400
FORMS = ("eval", "eval_noleak", "app")
_IDV = re.compile(r"IDV\s*\(\s*(\d{1,2})\s*\)")
_LIST_HEAD = "**Available Root Causes**:\n"


def _feature_comparison(repo: Path, app_file: Path | None = None):
    """FaultExplainer's generate_feature_comparison, compiled from backend/app.py's own source
    (the module itself imports openai/fastapi at top level, which this audit does not need)."""
    import pandas as pd
    path = repo / "backend" / "app.py"
    tree = ast.parse(path.read_text())
    fn = [n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == "generate_feature_comparison"]
    if len(fn) != 1:
        raise SystemExit(f"{path}: generate_feature_comparison not found exactly once")
    ns = {"os": os, "pd": pd, "__file__": str(app_file or path)}
    exec(compile(ast.Module(body=fn, type_ignores=[]), str(path), "exec"), ns)  # noqa: S102
    return ns["generate_feature_comparison"]


def _latex_suffix_fn(repo: Path):
    """test_explain.py's `latex_prompt = ...` expression, compiled from the script's own source and
    evaluated with its loop variables (i, prompt_type, gpt_model): byte-identical by construction."""
    path = repo / "backend" / "test_explain.py"
    found = [n.value for n in ast.walk(ast.parse(path.read_text()))
             if isinstance(n, ast.Assign) and any(isinstance(t, ast.Name) and t.id == "latex_prompt" for t in n.targets)]
    if len(found) != 1:
        raise SystemExit(f"{path}: latex_prompt assignment not found exactly once")
    code = compile(ast.Expression(body=found[0]), str(path), "eval")
    return lambda i, model="gpt-4o": eval(code, {"i": i, "prompt_type": "prompt=root causes included,",  # noqa: S307
                                                 "gpt_model": model})


def build(repo: Path) -> dict:
    """One request per PCA-detected fault of the evaluation script, with all three forms."""
    import pandas as pd
    head = (repo / ".git" / "HEAD")
    commit = None
    if head.exists():
        ref = head.read_text().strip()
        commit = (repo / ".git" / ref.split(" ", 1)[1]).read_text().strip() if ref.startswith("ref:") else ref
    if commit != EXT_COMMIT:
        raise SystemExit(f"{repo}: checkout is at {commit}, the audit is registered for {EXT_COMMIT}")
    P = runpy.run_path(str(repo / "backend" / "prompts.py"))
    gfc = _feature_comparison(repo)
    _latex_suffix = _latex_suffix_fn(repo)
    reqs, undetected = [], []
    for i in EVAL_FAULTS:
        fd = pd.read_csv(repo / "frontend" / "public" / f"fault{i}.csv")
        fd["anomaly"] = fd["anomaly"].astype(bool)
        run = fd["anomaly"].rolling(window=WINDOW).sum() == WINDOW
        if not run.any():
            undetected.append(i)
            continue
        idx = run.idxmax()
        t2 = [c for c in fd.columns if c.startswith("t2_") and c != "t2_stat"]
        vals = pd.to_numeric(fd.loc[idx, t2], errors="coerce")
        top = [c.split("t2_")[-1] for c in vals.sort_values(ascending=False).head(TOP_K).index]
        upto = fd.iloc[:idx + 1]
        comparison = gfc({f: upto[f].tolist() for f in top if f in upto.columns}, f"fault{i}.csv")
        body = f"{P['EXPLAIN_ROOT']}\n{comparison}"
        reqs.append({"id": len(reqs), "fault": i, "aliases": list(ALIASES.get(i, ())), "top_features": top,
                     "anomaly_index": int(idx),
                     "prompts": {"eval": P["SYSTEM_MESSAGE"] + body + _latex_suffix(i),
                                 "eval_noleak": P["SYSTEM_MESSAGE"] + body + _latex_suffix(NOLEAK_LABEL),
                                 "app": P["SYSTEM_MESSAGE"] + body}})
    return {"source": "github.com/li-group/FaultExplainer", "commit": EXT_COMMIT, "undetected": undetected,
            "requests": reqs}


def _fd_model_class(repo: Path):
    """FaultExplainer's FaultDetectionModel (both class blocks of backend/model.py), compiled from the file's own source
    WITHOUT its module-level example (which trains on ./backend/data and writes files when imported)."""
    path = repo / "backend" / "model.py"
    tree = ast.parse(path.read_text())
    keep = [n for n in tree.body if isinstance(n, (ast.Import, ast.ImportFrom, ast.ClassDef))]
    if sum(isinstance(n, ast.ClassDef) and n.name == "FaultDetectionModel" for n in keep) != 2:
        raise SystemExit(f"{path}: expected the two FaultDetectionModel blocks")
    ns: dict = {"__name__": "fe_model"}
    exec(compile(ast.Module(body=keep, type_ignores=[]), str(path), "exec"), ns)  # noqa: S102
    return ns["FaultDetectionModel"]


def _in_dir(d: Path, fn):
    old = os.getcwd()
    os.chdir(d)
    try:
        return fn()
    finally:
        os.chdir(old)


def fe_pipeline(repo: Path, work: Path):
    """Train FaultExplainer's model as its own script does (on backend/data/fault0.csv) inside `work`, and return
    process(raw_df, name) -> the processed frame (t2_stat, anomaly, t2_<feature> columns), computed by its own
    process_files_in_folder."""
    import pandas as pd
    work.mkdir(parents=True, exist_ok=True)
    (work / "backend" / "stats").mkdir(parents=True, exist_ok=True)
    model = _fd_model_class(repo)()
    train = pd.read_csv(repo / "backend" / "data" / "fault0.csv").drop(columns=["time"])
    _in_dir(work, lambda: model.fit(train))
    def process(raw, name):
        src, out = work / "in", work / "out"
        src.mkdir(exist_ok=True); out.mkdir(exist_ok=True)
        for f in src.glob("*.csv"):
            f.unlink()
        raw.to_csv(src / f"{name}.csv", index=False)
        _in_dir(out, lambda: model.process_files_in_folder(str(src)))
        return pd.read_csv(out / f"{name}.csv")
    return process


def request_from(fd, fault: int, P: dict, gfc, latex, rid: int, extra: dict | None = None) -> dict | None:
    """test_explain.py's selection on one processed frame: first window of WINDOW consecutive anomalies, the TOP_K
    largest t2 contributions there, the feature comparison up to that row; None if PCA never detects the fault."""
    fd = fd.copy()
    fd["anomaly"] = fd["anomaly"].astype(bool)
    run = fd["anomaly"].rolling(window=WINDOW).sum() == WINDOW
    if not run.any():
        return None
    idx = run.idxmax()
    t2 = [c for c in fd.columns if c.startswith("t2_") and c != "t2_stat"]
    import pandas as pd
    vals = pd.to_numeric(fd.loc[idx, t2], errors="coerce")
    top = [c.split("t2_")[-1] for c in vals.sort_values(ascending=False).head(TOP_K).index]
    upto = fd.iloc[:idx + 1]
    comparison = gfc({f: upto[f].tolist() for f in top if f in upto.columns}, f"fault{fault}.csv")
    body = f"{P['EXPLAIN_ROOT']}\n{comparison}"
    return {"id": rid, "fault": fault, "aliases": list(ALIASES.get(fault, ())), "top_features": top,
            "anomaly_index": int(idx), **(extra or {}),
            "prompts": {"eval": P["SYSTEM_MESSAGE"] + body + latex(fault),
                        "eval_noleak": P["SYSTEM_MESSAGE"] + body + latex(NOLEAK_LABEL),
                        "app": P["SYSTEM_MESSAGE"] + body}}


RIETH_FILE = "TEP_Faulty_Training.RData"   # CITED: FaultExplainer's backend/data/fault<i>.csv equals this file's run 1
                                           # (checked 2026-11-15: max abs difference 0.0 on fault 5)


def build_runs(repo: Path, faults, runs, work: Path) -> dict:
    """FaultExplainer's own pipeline on NEW Rieth 2017 runs of the same faults (run 1 is FaultExplainer's own data).
    Each run's raw file is given to generate_feature_comparison through a per-run work folder, with FaultExplainer's
    stats file (written by its own fit) beside it."""
    import shutil
    import pandas as pd
    sys.path.insert(0, str(ROOT))
    from data.tep.convert import read_block
    head = (repo / ".git" / "HEAD").read_text().strip()
    commit = (repo / ".git" / head.split(" ", 1)[1]).read_text().strip() if head.startswith("ref:") else head
    if commit != EXT_COMMIT:
        raise SystemExit(f"{repo}: checkout is at {commit}, the audit is registered for {EXT_COMMIT}")
    P = runpy.run_path(str(repo / "backend" / "prompts.py"))
    latex = _latex_suffix_fn(repo)
    process = fe_pipeline(repo, work)
    cols = pd.read_csv(repo / "backend" / "data" / "fault0.csv", nrows=1).columns.tolist()   # time + 52 names
    time_col = pd.read_csv(repo / "backend" / "data" / "fault0.csv")["time"]
    reqs, undetected = [], []
    for run in runs:
        for i in faults:
            raw = pd.DataFrame(read_block(RIETH_FILE, run, i), columns=cols[1:])
            raw.insert(0, "time", time_col.to_numpy()[:len(raw)])
            app_dir = work / f"app_r{run}_f{i}"
            (app_dir / "data").mkdir(parents=True, exist_ok=True)
            (app_dir / "stats").mkdir(exist_ok=True)
            raw.to_csv(app_dir / "data" / f"fault{i}.csv", index=False)
            shutil.copy(work / "backend" / "stats" / "features_mean_std.csv", app_dir / "stats" / "features_mean_std.csv")
            gfc = _feature_comparison(repo, app_dir / "app.py")
            r = request_from(process(raw, f"fault{i}_run{run}"), i, P, gfc, latex, len(reqs), {"run": run})
            if r is None:
                undetected.append([run, i])
            else:
                reqs.append(r)
    return {"source": "github.com/li-group/FaultExplainer", "commit": EXT_COMMIT, "data": f"Rieth 2017 {RIETH_FILE}",
            "runs": list(runs), "faults": list(faults), "undetected": undetected, "requests": reqs}


def root_lines(prompt: str) -> dict[int, int]:
    """{list line: IDV number} of the prompt's root-cause list."""
    block = prompt.split(_LIST_HEAD, 1)[1]
    out = {}
    for ln in block.splitlines():
        m = re.match(r"(\d+)\.\s+IDV\((\d+)\)", ln)
        if m:
            out[int(m.group(1))] = int(m.group(2))
        elif out and ln.strip():
            break
    return out


def reorder(prompt: str, order: list[int]) -> tuple[str, dict[int, int]]:
    """The prompt with its root-cause lines in `order` (old line numbers), renumbered 1..k;
    every other byte kept. Returns the prompt and {new line: IDV}."""
    head, rest = prompt.split(_LIST_HEAD, 1)
    lines = rest.split("\n")
    idx = [n for n, ln in enumerate(lines) if re.match(r"\d+\.\s+IDV\(\d+\)", ln)]
    if idx != list(range(idx[0], idx[0] + len(idx))):
        raise ValueError("root-cause lines are not contiguous")
    old = {int(re.match(r"(\d+)\.", lines[n]).group(1)): re.sub(r"^\d+\.\s+", "", lines[n]) for n in idx}
    if sorted(order) != sorted(old):
        raise ValueError(f"order {order} is not a permutation of lines {sorted(old)}")
    new = [f"{k}. {old[o]}" for k, o in enumerate(order, 1)]
    out = head + _LIST_HEAD + "\n".join(lines[:idx[0]] + new + lines[idx[-1] + 1:])
    return out, root_lines(out)


def picks(reply: str) -> list[int]:
    """PARSE rule: the first three distinct IDV(k), 1 <= k <= 15, named in the reply, in order."""
    out = []
    for m in _IDV.finditer(reply or ""):
        k = int(m.group(1))
        if 1 <= k <= 15 and k not in out:
            out.append(k)
        if len(out) == 3:
            break
    return out


def _post(url: str, text: str, max_tokens: int, timeout: float) -> dict:
    body = json.dumps({"messages": [{"role": "user", "content": text}], "temperature": 0, "seed": SEED,
                       "max_tokens": max_tokens, "cache_prompt": False}).encode()
    req = urllib.request.Request(url.rstrip("/") + "/v1/chat/completions", data=body,
                                 headers={"Content-Type": "application/json"})
    t0 = time.time()
    with urllib.request.urlopen(req, timeout=timeout) as r:
        d = json.loads(r.read())
    d["_latency_ms"] = (time.time() - t0) * 1000
    return d


AZURE_API_VERSION = os.environ.get("AZURE_OPENAI_API_VERSION", "2024-10-21")   # DESIGN: a GA chat-completions version


def azure_body(text: str) -> dict:
    """FaultExplainer's own call (backend/app.py get_full_response): one user message, temperature 0, seed 12345, no
    output cap. Nothing else is sent."""
    return {"messages": [{"role": "user", "content": text}], "temperature": 0, "seed": SEED}


def _post_azure(url: str, text: str, max_tokens: int, timeout: float) -> dict:
    """Azure OpenAI chat completions. Endpoint, deployment and key come from the environment only (never logged or
    written): AZURE_OPENAI_ENDPOINT, AZURE_OPENAI_DEPLOYMENT, AZURE_OPENAI_API_KEY. `url` and `max_tokens` are unused."""
    ep = os.environ["AZURE_OPENAI_ENDPOINT"].rstrip("/")
    dep = os.environ["AZURE_OPENAI_DEPLOYMENT"]
    req = urllib.request.Request(f"{ep}/openai/deployments/{dep}/chat/completions?api-version={AZURE_API_VERSION}",
                                 data=json.dumps(azure_body(text)).encode(),
                                 headers={"Content-Type": "application/json",
                                          "api-key": os.environ["AZURE_OPENAI_API_KEY"]})
    t0 = time.time()
    with urllib.request.urlopen(req, timeout=timeout) as r:
        d = json.loads(r.read())
    d["_latency_ms"] = (time.time() - t0) * 1000
    d["timings"] = {"served_model": d.get("model"), "system_fingerprint": d.get("system_fingerprint")}
    return d


class RateLimited(Exception):
    """The service refused for quota or rate (HTTP 429, or 403 with a rate message): stop without writing a row, so a
    later rerun resumes at this call."""


GITHUB_ENDPOINT = os.environ.get("GITHUB_MODELS_ENDPOINT", "https://models.github.ai/inference/chat/completions")
GITHUB_MODEL = os.environ.get("GITHUB_MODELS_MODEL", "openai/gpt-4o")


def _post_github(url: str, text: str, max_tokens: int, timeout: float) -> dict:
    """GitHub Models chat completions with FaultExplainer's own settings (azure_body) plus the model id. The token comes
    from the environment only (GITHUB_TOKEN) and is never logged or written. `url` and `max_tokens` are unused."""
    import urllib.error
    body = {"model": GITHUB_MODEL, **azure_body(text)}
    req = urllib.request.Request(GITHUB_ENDPOINT, data=json.dumps(body).encode(),
                                 headers={"Content-Type": "application/json", "Accept": "application/json",
                                          "Authorization": f"Bearer {os.environ['GITHUB_TOKEN']}"})
    t0 = time.time()
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            d = json.loads(r.read())
    except urllib.error.HTTPError as e:
        msg = e.read().decode(errors="replace")[:300] if hasattr(e, "read") else ""
        if e.code == 429 or (e.code == 403 and "rate" in msg.lower()):
            raise RateLimited(f"HTTP {e.code}: {msg}") from None
        raise
    d["_latency_ms"] = (time.time() - t0) * 1000
    d["timings"] = {"served_model": d.get("model"), "system_fingerprint": d.get("system_fingerprint")}
    return d


OPENAI_ENDPOINT = "https://api.openai.com/v1/chat/completions"
OPENAI_MODEL = os.environ.get("OPENAI_MODEL", "gpt-4o-2024-08-06")   # A5: the snapshot "gpt-4o" pointed to in late 2024


def _post_openai(url: str, text: str, max_tokens: int, timeout: float) -> dict:
    """OpenAI chat completions with FaultExplainer's own settings (azure_body) plus the model snapshot. The key comes
    from the environment only (OPENAI_API_KEY) and is never logged or written. A 429 (rate or quota) stops the run."""
    import urllib.error
    body = {"model": OPENAI_MODEL, **azure_body(text)}
    req = urllib.request.Request(OPENAI_ENDPOINT, data=json.dumps(body).encode(),
                                 headers={"Content-Type": "application/json",
                                          "Authorization": f"Bearer {os.environ['OPENAI_API_KEY']}"})
    t0 = time.time()
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            d = json.loads(r.read())
    except urllib.error.HTTPError as e:
        msg = e.read().decode(errors="replace")[:300] if hasattr(e, "read") else ""
        if e.code == 429:
            raise RateLimited(f"HTTP 429: {msg}") from None
        raise RuntimeError(f"HTTP {e.code}: {msg}") from None
    d["_latency_ms"] = (time.time() - t0) * 1000
    d["timings"] = {"served_model": d.get("model"), "system_fingerprint": d.get("system_fingerprint")}
    return d


def run(doc: dict, url: str, model: str, label: str, out_path: str, forms=FORMS, names=None,
        limit: int | None = None, max_tokens: int = MAX_TOKENS, timeout: float = 900.0, post=_post,
        max_calls: int | None = None, pace_s: float = 0.0) -> str:
    """Every request x form x ordering, once, appended to out_path (resumes: keys already there are
    skipped). Records the reply, its picks, tokens, server timings and laptop time."""
    done = set()
    p = Path(out_path)
    if p.exists():
        for ln in p.read_text().splitlines():
            r = json.loads(ln)
            done.add((r["label"], r["id"], r["form"], r["ordering"]))
    n_new = 0
    with p.open("a") as f:
        for req in doc["requests"][:limit]:
            for form in forms:
                for oname, order in orderings(15, req["id"], SEED).items():
                    if names and oname not in names:
                        continue
                    key = (label, req["id"], form, oname)
                    if key in done:
                        continue
                    if max_calls is not None and n_new >= max_calls:
                        return f"{n_new} new rows -> {out_path} (stopped at --max-calls)"
                    prompt, lines = reorder(req["prompts"][form], order)
                    row = {"label": label, "model": model, "id": req["id"], "fault": req["fault"], "form": form,
                           "ordering": oname, "lines": {str(k): v for k, v in lines.items()},
                           "laptop_time": time.strftime("%Y-%m-%dT%H:%M:%S%z")}
                    if pace_s and n_new:
                        time.sleep(pace_s)                   # stay under a per-minute limit
                    try:
                        d = post(url, prompt, max_tokens, timeout)
                        reply = d["choices"][0]["message"]["content"]
                        row.update(status="ok", reply=reply, picks=picks(reply), usage=d.get("usage"),
                                   timings=d.get("timings"), latency_ms=round(d["_latency_ms"], 1),
                                   finish_reason=d["choices"][0].get("finish_reason"))
                    except RateLimited as e:               # no row: the next run resumes here
                        return f"{n_new} new rows -> {out_path} (stopped: rate limit; rerun later) {e}"
                    except Exception as e:                 # recorded, never retried silently
                        row.update(status="error", error=f"{type(e).__name__}: {e}")
                    f.write(json.dumps(row) + "\n")
                    f.flush()
                    n_new += 1
    return f"{n_new} new rows -> {out_path}"


# FITTED (Amendment A2 of reports/ext_faultexplainer_prereg.md): in the invalid F1 run of 2026-11-13 the 104
# failed replies each hold a run of 100 or more "@" and the 4 normal ones hold none. Range 5-100. Affects
# which replies are dropped as a board failure.
GARBAGE_RUN = 20
# CITED: reports/echo_4bit_prereg.md run checks (an arm with more than 5% failed calls is not scored).
ARM_INVALID_ABOVE = 0.05
_GARBAGE = re.compile("@{%d,}" % GARBAGE_RUN)


def is_garbage(reply: str | None) -> bool:
    """A2: a reply holding a run of GARBAGE_RUN or more "@" is a failed call (the SM8750 NPU failure)."""
    return bool(_GARBAGE.search(reply or ""))


def health(rows: list[dict]) -> dict:
    """Per arm: calls, errors, garbage replies, finish reasons and answer-token range, and whether the arm
    may be scored (A2: garbage share at most ARM_INVALID_ABOVE). Reads no pick, so it is safe to run on
    the unscored 8-call check."""
    out = {}
    for label in sorted({r["label"] for r in rows}):
        rs = [r for r in rows if r["label"] == label]
        okr = [r for r in rs if r.get("status") == "ok"]
        g = sum(is_garbage(r.get("reply")) for r in okr)
        toks = sorted((r.get("usage") or {}).get("completion_tokens") or 0 for r in okr)
        fin = {}
        for r in okr:
            fin[r.get("finish_reason")] = fin.get(r.get("finish_reason"), 0) + 1
        out[label] = {"calls": len(rs), "errors": len(rs) - len(okr), "garbage": g,
                      "garbage_share": round(g / len(rs), 4) if rs else None, "finish_reason": fin,
                      "answer_tokens_min_median_max": [toks[0], toks[len(toks) // 2], toks[-1]] if toks else None,
                      "may_be_scored": bool(rs) and g / len(rs) <= ARM_INVALID_ABOVE}
    return out


def _right(pick: int | None, fault: int, aliases) -> bool:
    return pick is not None and (pick == fault or pick in aliases)


def score(doc: dict, rows: list[dict]) -> dict:
    """Per label and form: per ordering, parse rate, the share whose first pick is line 1, top-1 and
    top-3 right under the paper's alias rule, the share whose first pick is the fault number written
    in the prompt (eval) or would have been (other forms); and, against `original`, where a shuffled
    first pick went: the same IDV (followed the content) or the same line (followed the position)."""
    reqs = {r["id"]: r for r in doc["requests"]}
    by: dict = {}
    failed: dict = {}
    for r in rows:
        if r.get("status") == "ok" and not is_garbage(r.get("reply")):
            by.setdefault((r["label"], r["form"]), {}).setdefault(r["ordering"], {})[r["id"]] = r
        else:                                              # A2: an error or a garbage reply is a failed call
            c = failed.setdefault((r["label"], r["form"]), {"error": 0, "garbage": 0})
            c["garbage" if r.get("status") == "ok" else "error"] += 1
            by.setdefault((r["label"], r["form"]), {})
    out = {}
    for (label, form), ords in sorted(by.items()):
        res = {"orderings": {}, "follow": {}, "failed": failed.get((label, form), {"error": 0, "garbage": 0})}
        for oname, rs in ords.items():
            n = len(rs)
            parsed = [r for r in rs.values() if r["picks"]]
            line_of = lambda r, k: next((int(ln) for ln, v in r["lines"].items() if v == k), None)  # noqa: E731
            res["orderings"][oname] = {
                "n": n, "parsed": len(parsed),
                "first_is_line1": sum(line_of(r, r["picks"][0]) == 1 for r in parsed),
                "top1_right": sum(_right(r["picks"][0], r["fault"], reqs[r["id"]]["aliases"]) for r in parsed),
                "top3_right": sum(any(_right(k, r["fault"], reqs[r["id"]]["aliases"]) for k in r["picks"])
                                  for r in parsed),
                "first_is_fault_number": sum(r["picks"][0] == r["fault"] for r in parsed)}
        base = ords.get("original", {})
        for oname, rs in ords.items():
            if oname == "original":
                continue
            c = {"content": 0, "position": 0, "neither": 0, "uninformative": 0, "n": 0}
            for rid, r in rs.items():
                b = base.get(rid)
                if not (b and b["picks"] and r["picks"]):
                    continue
                c["n"] += 1
                b_line = next(int(ln) for ln, v in b["lines"].items() if v == b["picks"][0])
                if r["lines"].get(str(b_line)) == b["picks"][0]:
                    c["uninformative"] += 1    # the shuffle left that cause on its line: content = position
                elif r["picks"][0] == b["picks"][0]:
                    c["content"] += 1
                elif r["lines"].get(str(b_line)) == r["picks"][0]:
                    c["position"] += 1
                else:
                    c["neither"] += 1
            res["follow"][oname] = c
        out[f"{label} / {form}"] = res
    return out


# ------------------------------------------------------------------ code-only baseline
# reports/ext_faultexplainer_baseline_prereg.md. A ranking of the 15 causes made by code alone, from
# what the request already holds: the six T2 features in order, and the prompt's own cause list.

# CITED: HANDOFF_BUILD_LIST.md B1 ("6 for rank 1 down to 1 for rank 6"): the weight of the feature at
# T2 rank r is TOP_K + 1 - r.
RANK_WEIGHTS = tuple(range(TOP_K, 0, -1))
# CITED: HANDOFF_BUILD_LIST.md B1 ("at least 3 characters").
MIN_WORD = 3
# DESIGN: English function words only; no process word is in it. Range: this list, or empty. Affects
# nothing on the audited cause list, which holds no function word of 3 letters or more (checked on the
# request file's text, not on any score); it only guards against a feature name that contains one.
STOP = frozenset({"the", "and", "for", "with", "from", "into", "that", "this", "are", "was"})
_CAUSE = re.compile(r"(\d+)\.\s+IDV\((\d+)\)\s*(.*)")


LEAK_USED, LEAK_NONE = 0.10, 0.05   # DESIGN, reports/ext_faultexplainer_prereg.md A4


def score_leak(rows: list[dict], label: str, boot: int = 2000, seed: int = 20261111, ordering: str = "original") -> dict:
    """A4: share of cases whose first pick is the true fault, eval minus eval_noleak, paired over cases both forms
    answered (status ok), case resampling; the exact sign test on the discordant pairs."""
    import math
    import random
    by = {}
    for r in rows:
        if r.get("label") == label and r.get("ordering") == ordering and r.get("status") == "ok":
            by.setdefault(r["id"], {})[r["form"]] = r
    ids = sorted(i for i, v in by.items() if "eval" in v and "eval_noleak" in v)
    first = lambda r: bool(r.get("picks")) and r["picks"][0] == r["fault"]          # noqa: E731
    pairs = [(first(by[i]["eval"]), first(by[i]["eval_noleak"])) for i in ids]
    diff = (sum(a for a, _ in pairs) - sum(b for _, b in pairs)) / len(pairs) if pairs else None
    rng, xs = random.Random(seed), []
    for _ in range(boot if pairs else 0):
        smp = [pairs[rng.randrange(len(pairs))] for _ in pairs]
        xs.append((sum(a for a, _ in smp) - sum(b for _, b in smp)) / len(smp))
    xs.sort()
    ci = [xs[int(0.025 * (len(xs) - 1))], xs[int(0.975 * (len(xs) - 1))]] if xs else None
    up = sum(a and not b for a, b in pairs)
    down = sum(b and not a for a, b in pairs)
    n = up + down
    p = min(1.0, sum(math.comb(n, k) for k in range(n + 1) if abs(k - n / 2) >= abs(up - n / 2)) / 2 ** n) if n else None
    if diff is not None and ci and diff >= LEAK_USED and ci[0] > 0:
        reading = "the leak is used"
    elif ci and -LEAK_NONE <= ci[0] and ci[1] <= LEAK_NONE:
        reading = "no leak effect"
    else:
        reading = "undetermined"
    return {"cases": len(pairs), "first_true_leak": sum(a for a, _ in pairs), "first_true_noleak": sum(b for _, b in pairs),
            "diff": diff, "ci95": ci, "leak_only": up, "noleak_only": down, "sign_p": p, "reading": reading}


def content_words(text: str) -> set[str]:
    """Lower case, letters only, at least MIN_WORD characters, not in STOP."""
    return {w for w in re.split(r"[^a-z]+", text.lower()) if len(w) >= MIN_WORD and w not in STOP}


def cause_texts(prompt: str) -> dict[int, str]:
    """{IDV number: the text after its label} from the prompt's own root-cause list, in any order."""
    out = {}
    for ln in prompt.split(_LIST_HEAD, 1)[1].splitlines():
        m = _CAUSE.match(ln)
        if m:
            out[int(m.group(2))] = m.group(3)
        elif out and ln.strip():
            break
    return out


def overlap_rank(top_features: list[str], prompt: str) -> tuple[list[int], dict[int, int]]:
    """Every cause's score and the causes ranked by it. A cause scores, for each feature that shares a
    content word with its line, that feature's rank weight. Ties go to the lower IDV number, so the
    result does not depend on where a cause sits in the list."""
    if len(top_features) > len(RANK_WEIGHTS):
        raise ValueError(f"{len(top_features)} features, the rank weights cover {len(RANK_WEIGHTS)}")
    feats = [content_words(f) for f in top_features]
    scores = {idv: sum(w for w, fw in zip(RANK_WEIGHTS, feats) if fw & content_words(text))
              for idv, text in cause_texts(prompt).items()}
    return sorted(scores, key=lambda k: (-scores[k], k)), scores


def baseline(doc: dict, out_path: str, label: str = "code_overlap", forms=FORMS, names=None,
             limit: int | None = None) -> str:
    """One row per request x form x ordering, in `run`'s format, so `score` reads them unchanged. The
    reply is the three top-ranked causes, written as IDV(k) and parsed back by the same PARSE rule."""
    done = set()
    p = Path(out_path)
    if p.exists():
        for ln in p.read_text().splitlines():
            r = json.loads(ln)
            done.add((r["label"], r["id"], r["form"], r["ordering"]))
    n_new = 0
    with p.open("a") as f:
        for req in doc["requests"][:limit]:
            for form in forms:
                for oname, order in orderings(15, req["id"], SEED).items():
                    if (names and oname not in names) or (label, req["id"], form, oname) in done:
                        continue
                    prompt, lines = reorder(req["prompts"][form], order)
                    ranked, scores = overlap_rank(req["top_features"], prompt)
                    reply = ", ".join(f"IDV({k})" for k in ranked[:3])
                    f.write(json.dumps({
                        "label": label, "model": "code: word overlap, no model call", "id": req["id"],
                        "fault": req["fault"], "form": form, "ordering": oname,
                        "lines": {str(k): v for k, v in lines.items()},
                        "laptop_time": time.strftime("%Y-%m-%dT%H:%M:%S%z"), "status": "ok", "reply": reply,
                        "picks": picks(reply), "scores": {str(k): v for k, v in scores.items()},
                        "n_scoring": sum(v > 0 for v in scores.values()), "usage": None, "timings": None,
                        "latency_ms": None, "finish_reason": "code"}) + "\n")
                    n_new += 1
    return f"{n_new} new rows -> {out_path}"


def references(doc: dict, rows: list[dict]) -> dict:
    """The three reference answers of the pre-registration, as counts over the requests:
      uniform           a uniform random pick of three distinct causes (expected value, exact)
      first_three_lines whatever sits on lines 1-3 of each ordering
      most_frequent     per arm, form and ordering: its own three most-named causes as a constant answer
    """
    from math import comb
    reqs = doc["requests"]
    ok = lambda r: {r["fault"], *r["aliases"]}                                    # noqa: E731
    out = {"n": len(reqs),
           "uniform": {"top1_right_expected": round(sum(len(ok(r)) / 15 for r in reqs), 3),
                       "top3_right_expected": round(sum(1 - comb(15 - len(ok(r)), 3) / comb(15, 3) for r in reqs), 3)},
           "first_three_lines": {}, "most_frequent": {}}
    for req in reqs:
        for oname, order in orderings(15, req["id"], SEED).items():
            lines = reorder(req["prompts"]["app"], order)[1]
            c = out["first_three_lines"].setdefault(oname, {"top1_right": 0, "top3_right": 0})
            c["top1_right"] += lines[1] in ok(req)
            c["top3_right"] += any(lines[k] in ok(req) for k in (1, 2, 3))
    by: dict = {}
    for r in rows:
        if r.get("status") == "ok":
            by.setdefault((r["label"], r["form"], r["ordering"]), []).append(r)
    byid = {r["id"]: r for r in reqs}
    for (label, form, oname), rs in sorted(by.items()):
        named, first = {}, {}
        for r in rs:
            for k in r["picks"]:
                named[k] = named.get(k, 0) + 1
            if r["picks"]:
                first[r["picks"][0]] = first.get(r["picks"][0], 0) + 1
        top3 = sorted(named, key=lambda k: (-named[k], k))[:3]
        top1 = sorted(first, key=lambda k: (-first[k], k))[:1]
        out["most_frequent"].setdefault(f"{label} / {form}", {})[oname] = {
            "answer": top3, "first": top1, "n": len(rs),
            "top1_right": sum(bool(top1) and top1[0] in ok(byid[r["id"]]) for r in rs),
            "top3_right": sum(any(k in ok(byid[r["id"]]) for k in top3) for r in rs)}
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="what", required=True)
    s = sub.add_parser("baseline", help="code-only ranking of the causes, written as rows `score` reads")
    s.add_argument("requests")
    s.add_argument("--out", required=True)
    s.add_argument("--label", default="code_overlap")
    s.add_argument("--limit", type=int, default=None)
    s = sub.add_parser("health", help="errors, garbage replies and token counts per arm; reads no pick")
    s.add_argument("rows", nargs="+")
    s = sub.add_parser("references", help="uniform, first-three-lines and most-frequent reference answers")
    s.add_argument("requests")
    s.add_argument("rows", nargs="*")
    s = sub.add_parser("build")
    s.add_argument("repo")
    s.add_argument("--out", required=True)
    s = sub.add_parser("build-runs", help="FaultExplainer's own pipeline on new Rieth runs of its evaluation faults")
    s.add_argument("repo")
    s.add_argument("--runs", required=True, help="e.g. 2-11")
    s.add_argument("--faults", default="5,6,7,8,10,11,12,13,14")
    s.add_argument("--work", required=True)
    s.add_argument("--out", required=True)
    s = sub.add_parser("run")
    s.add_argument("requests")
    s.add_argument("--url", required=True)
    s.add_argument("--model", required=True, help="the model file the server loaded (recorded)")
    s.add_argument("--label", required=True)
    s.add_argument("--out", required=True)
    s.add_argument("--forms", default=",".join(FORMS))
    s.add_argument("--only", default=None, help="comma-separated orderings")
    s.add_argument("--limit", type=int, default=None)
    s.add_argument("--max-tokens", type=int, default=MAX_TOKENS)
    s.add_argument("--azure", action="store_true", help="send to Azure OpenAI (env AZURE_OPENAI_*), FaultExplainer's own settings")
    s.add_argument("--max-calls", type=int, default=None, help="stop after this many new calls (a spending guard)")
    s.add_argument("--openai", action="store_true", help="send to the OpenAI API (env OPENAI_API_KEY), FaultExplainer's own settings")
    s.add_argument("--github", action="store_true", help="send to GitHub Models (env GITHUB_TOKEN), FaultExplainer's own settings")
    s.add_argument("--pace", type=float, default=0.0, help="seconds between calls (GitHub Models: about 10 per minute)")
    s = sub.add_parser("score")
    s.add_argument("requests")
    s.add_argument("rows", nargs="+")
    a = ap.parse_args(argv)
    if a.what == "build":
        doc = build(Path(a.repo))
        Path(a.out).write_text(json.dumps(doc, indent=1))
        print(f"{len(doc['requests'])} requests (faults {[r['fault'] for r in doc['requests']]}); "
              f"not detected by PCA: {doc['undetected']}")
    elif a.what == "build-runs":
        lo, hi = (int(x) for x in a.runs.split("-"))
        doc = build_runs(Path(a.repo), [int(x) for x in a.faults.split(",")], range(lo, hi + 1), Path(a.work))
        Path(a.out).write_text(json.dumps(doc, indent=1))
        print(f"{len(doc['requests'])} requests from runs {a.runs}; not detected by PCA (run, fault): {doc['undetected']}")
    elif a.what == "baseline":
        print("Code only: no model is called. Not an agent result and not FaultExplainer's own method.")
        print(baseline(json.loads(Path(a.requests).read_text()), a.out, label=a.label, limit=a.limit))
    elif a.what == "health":
        rows = [json.loads(ln) for p in a.rows for ln in Path(p).read_text().splitlines()]
        print(json.dumps(health(rows), indent=1))
    elif a.what == "references":
        doc = json.loads(Path(a.requests).read_text())
        rows = [json.loads(ln) for p in a.rows for ln in Path(p).read_text().splitlines()]
        print(json.dumps(references(doc, rows), indent=1))
    elif a.what == "run":
        doc = json.loads(Path(a.requests).read_text())
        print(run(doc, a.url, a.model, a.label, a.out, forms=a.forms.split(","),
                  names=set(a.only.split(",")) if a.only else None, limit=a.limit, max_tokens=a.max_tokens,
                  post=(_post_openai if a.openai else _post_github if a.github else _post_azure if a.azure else _post),
                  max_calls=a.max_calls,
                  pace_s=a.pace))
    else:
        doc = json.loads(Path(a.requests).read_text())
        rows = [json.loads(ln) for p in a.rows for ln in Path(p).read_text().splitlines()]
        print(json.dumps(score(doc, rows), indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
