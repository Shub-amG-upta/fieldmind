import sys, math, collections, json, itertools, os
import numpy as np
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.isotonic import IsotonicRegression
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
LOCAL=os.environ.get('ND_LOCAL', '.')+'/results/nd/'
# training table (all length-sweep data)
R=[]
for name,(folder,files,chip,thr) in SETS.items():
    for f in files:
        for src,ln,pn,ev in pairs_events(load(folder,f)):
            for (i,g,gb,d) in ev: R.append((name,ln,i,g,int(d),thr,1 if chip=='v79' else 0))
n=np.array([r[1] for r in R],float); pos=np.array([r[2] for r in R],float); g=np.array([np.nan if r[3] is None else r[3] for r in R],float)
g=np.where(np.isnan(g),np.nanmedian(g),g); y=np.array([r[4] for r in R],float); thr=np.array([r[5] for r in R],float); v79=np.array([r[6] for r in R],float); sets=np.array([r[0] for r in R])
X=lambda n,g,pos,thr,v79: np.column_stack([np.log(n),np.log(g+1e-3),g,pos,thr,v79,np.log(n)*v79,thr*v79])
gb=HistGradientBoostingClassifier(max_iter=200,learning_rate=0.05,max_depth=4,min_samples_leaf=50,l2_regularization=1.0, early_stopping=False, random_state=0).fit(X(n,g,pos,thr,v79),y)
iso={s:IsotonicRegression(y_min=1e-5,y_max=1,out_of_bounds='clip').fit(np.log(n[sets==s]),y[sets==s]) for s in set(sets)}
def h_len(setname, nn): return float(iso[setname].predict([math.log(nn)])[0])

def m4_pairs(rows, setname, thr_, v79_, n_override=None, skip=2):
    """predicted vs observed pairwise token-id divergence (16+ tokens) with M4 using run a's gaps"""
    rows=[r for r in rows[skip:] if r.get('status')=='ok' and r.get('tokens')]
    by=collections.defaultdict(list)
    for r in rows: by[(r['session'],r['id'])].append(r)
    P=[];O=[];Pl=[]
    for k,calls in by.items():
        for a,b in itertools.combinations(calls,2):
            ta,tb=a['tokens'],b['tokens']; L=min(len(ta),len(tb))
            nn=n_override or a.get('length') or a.get('prompt_n')
            gg=np.array([ (gap(t) if gap(t) is not None else np.nanmedian(g)) for t in ta[:L]])
            h=gb.predict_proba(X(np.full(L,nn,float),gg,np.arange(L,dtype=float),np.full(L,thr_,float),np.full(L,v79_,float)))[:,1]
            P.append(1-np.prod(1-h)); O.append(int([t['id'] for t in ta[:L]]!=[t['id'] for t in tb[:L]]))
            Pl.append(1-np.prod([1-h_len(setname, nn+i) for i in range(L)]))
    return np.mean(P), np.mean(Pl), np.mean(O), len(O)

out={}
# 1. ST-1 300-call hot sessions (default threads), per prompt length
for chip,path,setname,thr_,v in [('v79 ST-1 (6 thr, hot 300-call)',AUD+'st1_sm8750/D.jsonl','v79_t6',6,1),('v75 ST-1 (4 thr, hot 300-call)',LOCAL+'st1_sm8650/D.jsonl','v75_t4',4,0)]:
    rows=[json.loads(l) for l in open(path)]
    for Lp in (1400,2500):
        rr=rows[:2]+[r for r in rows[2:] if r.get('length')==Lp]
        p4,pl,o,k=m4_pairs(rr,setname,thr_,v)
        out[f'{chip} prompt {Lp}']={'pairs':k,'observed':round(o,3),'M4 predicted':round(p4,3),'M1b(length) predicted':round(pl,3)}
# 2. agent M9-S76 (grammar; prompts ~630-815 tokens -> 700)
rows=[json.loads(l) for l in open(AUD+'m9_req100_sm8750/D_a.jsonl')]+[json.loads(l) for l in open(AUD+'m9_req100_sm8750/D_b.jsonl')][2:]
p4,pl,o,k=m4_pairs(rows,'v79_t6',6,1,n_override=700)
out['v79 agent M9-S76 (grammar, ~700-token prompts)']={'pairs':k,'observed':round(o,3),'M4 predicted':round(p4,3),'M1b(length) predicted':round(pl,3)}
# 3. GSM8K and MMLU: text only -> length-only model integrated over answer positions (n grows during generation)
def text_task(paths, setname):
    diff=tot=0; preds=[]
    for p in paths:
        rows=[json.loads(l) for l in open(p)][2:]
        by=collections.defaultdict(list)
        for r in rows:
            if r.get('status')=='ok': by[(r['session'],r['id'])].append(r)
        for calls in by.values():
            for a,b in itertools.combinations(calls,2):
                tot+=1; diff+=(a.get('reply') or '')!=(b.get('reply') or '')
                L=min(int(a.get('decode') or 1),int(b.get('decode') or 1)); n0=int(a.get('prefill') or 140)
                preds.append(1-np.prod([1-h_len(setname,n0+i) for i in range(L)]))
    return round(diff/tot,3), round(float(np.mean(preds)),3), tot
for name,paths,s in [('v79 GSM8K (6 thr, ~146-token answers)',[AUD+'m9_gsm8k_sm8750/D_s1.jsonl',AUD+'m9_gsm8k_sm8750/D_s2.jsonl'],'v79_t6'),
                     ('v75 GSM8K (4 thr, ~130-token answers)',[AUD+'m9_gsm8k_sm8650/D_s1.jsonl',AUD+'m9_gsm8k_sm8650/D_s2.jsonl'],'v75_t4'),
                     ('v79 MMLU (grammar, 1 letter)',[AUD+'m9_mmlu_sm8750/D_s1.jsonl',AUD+'m9_mmlu_sm8750/D_s2.jsonl'],'v79_t6')]:
    o,pl,k=text_task(paths,s); out[name]={'pairs':k,'observed text change':o,'M1b(length) predicted':pl}
print(json.dumps(out,indent=1))

# 4. one-run risk score: per prompt, predict from ONE run's gaps (its first ok call) vs the observed divergence rate of that prompt
from scipy.stats import spearmanr
def prompt_level(rows, thr_, v79_, n_override=None, skip=2):
    rows=[r for r in rows[skip:] if r.get('status')=='ok' and r.get('tokens')]
    by=collections.defaultdict(list)
    for r in rows: by[(r['session'],r['id'])].append(r)
    pred=[];obs=[]; mingap=[]
    for k,calls in by.items():
        if len(calls)<3: continue
        a=calls[0]; ta=a['tokens']; L=len(ta); nn=n_override or a.get('length') or a.get('prompt_n')
        gg=np.array([(gap(t) if gap(t) is not None else np.nanmedian(g)) for t in ta])
        h=gb.predict_proba(X(np.full(L,nn,float),gg,np.arange(L,dtype=float),np.full(L,thr_,float),np.full(L,v79_,float)))[:,1]
        pred.append(1-np.prod(1-h)); mingap.append(-float(np.min(gg)))
        seqs=[json.dumps([t['id'] for t in c['tokens']]) for c in calls[1:]]
        prs=list(itertools.combinations(seqs,2)); obs.append(sum(x!=y for x,y in prs)/len(prs))
    return len(pred), round(float(spearmanr(pred,obs).correlation),3), round(float(spearmanr(mingap,obs).correlation),3)
print('one-run risk score (prompts, Spearman M4 risk vs observed, Spearman smallest-gap vs observed):')
print(' v79 agent M9-S76:', prompt_level(rows,6,1,n_override=700))
print(' v79 ST-1:', prompt_level([json.loads(l) for l in open(AUD+'st1_sm8750/D.jsonl')],6,1))
print(' v75 ST-1:', prompt_level([json.loads(l) for l in open(LOCAL+'st1_sm8650/D.jsonl')],4,0))
print(' v79 M9-S103 agent B_a (hot 300):', prompt_level([json.loads(l) for l in open(AUD+'m9_heatdef_sm8750/B_a.jsonl')],6,1,n_override=700))
