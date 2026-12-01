"""Build demo_app/data/recorded.json from real board runs (no numbers are made up here).

Sources (all Llama 3.2 3B pure Q4_0 on the Snapdragon 8 Elite / SM8750 NPU, llama.cpp b11371):
  GSM8K    results/nd/m9_gsm8k_sm8750   D_s* = default (6 HVX threads), F_s* = fix (3 threads)      M9-41
  MMLU     results/nd/m9_mmlu_sm8750    D_s* = default (6 HVX threads), T_s* = fix (3 threads)      M9-S65
  ALFWorld results/nd/m9_s203_sm8750    D*   = default,                 C*   = HMX fix (ND_HMX_NHVX=1) M9-S203b
  Agent    results/nd/m9_agent_sm8750   D_a/D_b default, F_a/F_b fix (summary counts only)           M9-S95

Usage: python demo_app/build_data.py <nd results repo root>   (e.g. .worktrees/nd-run18)
"""
import json, os, re, sys, glob
from collections import defaultdict

ROOT = sys.argv[1]
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "recorded.json")


def jl(path):
    with open(path, encoding="utf-8") as f:
        return [json.loads(l) for l in f if l.strip()]


def by_id(rows):
    d = defaultdict(list)
    for r in sorted(rows, key=lambda r: r.get("rep", 0)):
        d[str(r["id"])].append(r)
    return d


# Same extraction as the experiment's own scorer (bench/nd_gsm8k.py: _FINAL, _norm, final_number).
_FINAL = re.compile(r"####\s*([-+]?[$\d.,]*\d)")


def _norm(s):
    t = s.replace(",", "").replace("$", "").rstrip(".")
    try:
        v = float(t)
    except ValueError:
        return None
    return str(int(v)) if v == int(v) else repr(v)


def gsm_answer(reply):
    found = _FINAL.findall(reply or "")
    return _norm(found[-1]) if found else None


def garbage(reply):
    # A run of "@" tokens (the NaN garbage of reports/nd/m9_gsm8k_sm8750.md; this rule reproduces its
    # per-pass counts 24, 58, 57, 77, 81 for D_s1).
    return "@@" in (reply or "")


def bench_items(req_path, run_dir, arms, kind):
    reqs = {str(r["id"]): r for r in json.load(open(os.path.join(ROOT, req_path)))["requests"]}
    arm_rows = {}
    for label, pat in arms.items():
        files = sorted(glob.glob(os.path.join(ROOT, run_dir, pat)))
        arm_rows[label] = {"file": os.path.relpath(files[0], ROOT), "rows": by_id(jl(files[0]))}
    items = []
    for qid, req in reqs.items():
        it = {"id": qid, "prompt": req["prompt"], "gold": req.get("answer")}
        if kind == "mmlu":
            it["subject"] = req.get("subject")
        for label, a in arm_rows.items():
            reps = [r.get("reply") for r in a["rows"].get(qid, []) if r.get("status") == "ok"]
            if not reps:
                continue
            if kind == "gsm8k":
                ans = [gsm_answer(x) for x in reps]
            else:
                ans = [(x or "").strip()[:1] for x in reps]
            it[label] = {
                "replies": reps,
                "distinct": len(set(reps)),
                "answers": ans,
                "correct": [a_ == str(req.get("answer")) for a_ in ans],
                "garbage": sum(garbage(x) for x in reps),
            }
        if all(l in it for l in arm_rows):
            items.append(it)
    return items, {l: a["file"] for l, a in arm_rows.items()}


def summarise(items, arms):
    s = {}
    for l in arms:
        n = len(items)
        reps = len(items[0][l]["replies"]) if items else 0
        varies = sum(1 for it in items if it[l]["distinct"] > 1)
        acc = [sum(it[l]["correct"][k] for it in items if k < len(it[l]["correct"])) / n for k in range(reps)]
        s[l] = {"questions": n, "repeats": reps, "questions_varying": varies,
                "accuracy_per_pass": [round(a, 3) for a in acc],
                "garbage_replies": sum(it[l]["garbage"] for it in items)}
    return s


def alfworld(run_dir):
    arms = {"default": "D", "fix": "C"}
    games = defaultdict(lambda: defaultdict(dict))
    for label, p in arms.items():
        for f in sorted(glob.glob(os.path.join(ROOT, run_dir, f"{p}[0-9].jsonl"))):
            run = os.path.basename(f).split(".")[0]
            for g in jl(f):
                games[g["game"]][label][run] = {"won": g.get("won"),
                                                "actions": [s.get("action") for s in g.get("steps", [])]}
    items = []
    for gid, arm in sorted(games.items()):
        it = {"id": gid.split("/")[-2] + "/" + gid.split("/")[-1][-6:], "game": gid}
        for label in arms:
            runs = arm.get(label, {})
            paths = [tuple(r["actions"]) for r in runs.values()]
            it[label] = {"runs": {k: v["actions"] for k, v in sorted(runs.items())},
                         "won": {k: v["won"] for k, v in sorted(runs.items())},
                         "distinct_paths": len(set(paths))}
        items.append(it)
    summ = {l: {"games": len(items), "runs_per_game": len(items[0][l]["runs"]) if items else 0,
                "games_with_different_paths": sum(1 for it in items if it[l]["distinct_paths"] > 1)}
            for l in arms}
    return items, summ


def agent(run_dir):
    out = {}
    for name, f in {"default vs default": "ticks_D_a_D_b.json", "fix vs fix": "ticks_F_a_F_b.json"}.items():
        d = json.load(open(os.path.join(ROOT, run_dir, f)))
        s = d["summary"]
        pub = s["rules"]["published"]
        out[name] = {"arms": d["arms"], "ticks_compared": s["ticks_aligned"], "reply_differ": s["reply_differ"],
                     "top_cause_differ": pub.get("top1_differ"), "plant_state_differ": s["published_only"]["state"],
                     "actions_differ": s["published_only"]["actions"], "source": os.path.join(run_dir, f)}
    return out


def main():
    data = {"note": "Recorded board runs. Llama 3.2 3B pure Q4_0, llama.cpp b11371, Snapdragon 8 Elite (SM8750) NPU, "
                    "temperature 0, date pinned. Built by demo_app/build_data.py from the results folders named below.",
            "benchmarks": {}}
    arms = {"default": "D_s1.jsonl", "fix": "F_s1.jsonl"}
    items, files = bench_items("reports/data/nd_gsm8k100_requests.json", "results/nd/m9_gsm8k_sm8750", arms, "gsm8k")
    data["benchmarks"]["gsm8k"] = {"title": "GSM8K (grade-school maths)", "experiment": "M9-41",
                                   "fix_label": "fix: 3 HVX threads (the 8 Elite's safe count)",
                                   "default_label": "default: 6 HVX threads", "files": files,
                                   "summary": summarise(items, arms), "items": items}
    arms = {"default": "D_s1.jsonl", "fix": "T_s1.jsonl"}
    items, files = bench_items("reports/data/nd_mmlu300_requests.json", "results/nd/m9_mmlu_sm8750", arms, "mmlu")
    data["benchmarks"]["mmlu"] = {"title": "MMLU (one-letter answers)", "experiment": "M9-S65",
                                  "fix_label": "fix: 3 HVX threads", "default_label": "default: 6 HVX threads",
                                  "files": files, "summary": summarise(items, arms), "items": items}
    items, summ = alfworld("results/nd/m9_s203_sm8750")
    data["benchmarks"]["alfworld"] = {"title": "ALFWorld (multi-step agent games)", "experiment": "M9-S203b",
                                      "fix_label": "fix: HMX multiplies on one thread (ND_HMX_NHVX=1)",
                                      "default_label": "default", "files": {"dir": "results/nd/m9_s203_sm8750"},
                                      "summary": summ, "items": items}
    data["agent"] = {"title": "FieldMind agent, 18 episodes run twice", "experiment": "M9-S95",
                     "comparisons": agent("results/nd/m9_agent_sm8750")}
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    json.dump(data, open(OUT, "w"), ensure_ascii=False)
    for k, b in data["benchmarks"].items():
        print(k, json.dumps(b["summary"]))
    print("agent", json.dumps({k: {x: v[x] for x in ("ticks_compared", "reply_differ", "top_cause_differ", "plant_state_differ")}
                               for k, v in data["agent"]["comparisons"].items()}))
    print("wrote", OUT, os.path.getsize(OUT), "bytes")


if __name__ == "__main__":
    main()
