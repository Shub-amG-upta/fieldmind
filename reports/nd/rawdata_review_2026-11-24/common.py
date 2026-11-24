import json, glob, os, hashlib
import os; R = os.environ.get("ND_RESULTS", os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../../results/nd"))
RUNS = ["m9_s135_sm8650","m9_s136_sm8750","m9_s137_sm8650","m9_s138_sm8750","m9_s144_sm8650","m9_s145_sm8750","m9_s146_sm8650","m9_s147_sm8750",
        "m9_s148_sm8650","m9_s151_sm8750","m9_s152_sm8650","m9_s153_sm8750","m9_s157_sm8750","m9_s163_sm8650",
        "m9_s165_sm8650","m9_s166_sm8750","m9_s171_sm8650","m9_s171_sm8750","m9_s172_sm8650","m9_s173_sm8650","m9_s173_sm8750","m9_s174_sm8650"]
def rows(path):
    out=[]
    for x in open(path, errors="replace"):
        x=x.strip()
        if x:
            try: out.append(json.loads(x))
            except Exception: pass
    return out
def rec(r):
    if r.get("status")!="ok" or not r.get("tokens"): return None
    return hashlib.sha1(json.dumps([t["id"] for t in r["tokens"]]).encode()).hexdigest()[:12]
def full(r):
    if r.get("status")!="ok" or not r.get("tokens"): return None
    return hashlib.sha1(json.dumps(r["tokens"],sort_keys=True).encode()).hexdigest()[:12]
def arms(run):
    return {os.path.basename(p)[:-6]: p for p in sorted(glob.glob(f"{R}/{run}/*.jsonl")) if os.path.basename(p).count(".")==1}
def chip(run): return "v75" if "8650" in run else "v79"
