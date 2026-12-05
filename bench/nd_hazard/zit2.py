import os
"""Zero-inflated scaled-t noise WITHOUT survivorship bias: at every position up to and including the first divergence,
noise = g_a - g_b' where g_b' = lp_b(top1_a) - lp_b(top2_a) read from run b's top-20. A flip at that position <=> g_b' < 0."""
import sys, math, collections, itertools, json
import numpy as np
from scipy import stats
from scipy.optimize import minimize
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from common import *
import zit
LOCAL=os.environ.get('ND_LOCAL','.')+'/results/nd/'
def top2(t):
    v=[(k,x) for k,x in (t.get('top') or {}).items() if isinstance(x,(int,float)) and math.isfinite(x)]
    v.sort(key=lambda kv:-kv[1]); return v[:2] if len(v)>=2 else None
def tables2(rows, skip=2, maxpairs=None):
    rows=[r for r in rows[skip:] if r.get('status')=='ok' and r.get('tokens')]
    by=collections.defaultdict(list)
    for r in rows: by[(r['session'],r['id'],r.get('length'))].append(r)
    noise=[]; flips=[]; pid=0; miss=0
    for (s,src,ln),calls in by.items():
        prs=itertools.combinations(calls,2)
        if maxpairs: prs=itertools.islice(prs,maxpairs)
        for a,b in prs:
            for x,y in zip(a['tokens'],b['tokens']):
                t=top2(x)
                if t is None: break
                (k1,l1),(k2,l2)=t; ga=l1-l2
                ty=y.get('top') or {}
                ev = x['id']!=y['id']
                flips.append((pid,ln,ga,int(ev),src))
                if k1 in ty and k2 in ty and all(isinstance(ty[k],(int,float)) and math.isfinite(ty[k]) for k in (k1,k2)):
                    noise.append((ln, ga, ga-(ty[k1]-ty[k2])))
                else: miss+=1
                if ev: break
            pid+=1
    return np.array(noise,float), flips, miss
if __name__ == "__main__":   # analysis only when run; importing gives tables2 without side effects
    out={}
    for name,(folder,files,chip,thr) in SETS.items():
        rows=[r for f in files for r in load(folder,f)]
        N,F,miss=tables2(rows)
        if (N[:,2]!=0).sum()<50: out[name]='no race'; continue
        par=zit.fit_noise(N); r=zit.evaluate(par,F)
        out[name]={'nu':round(float(np.exp(par['t'][3])+1),2),'pi':[round(float(x),3) for x in par['pi']],'scale':[round(float(x),3) for x in par['t'][:3]],
                   'pair_pred':r['pair_pred'],'pair_obs':r['pair_obs'],'token_LL':r['token_logloss'],'cell_MAE':r['cell_MAE'],'noise samples':len(N),'missing in top-20':miss}
    for name,path,sw in [('ST1_v79_t6',AUD+'st1_sm8750/D.jsonl','v79_t6'),('ST1_v75_t4',LOCAL+'st1_sm8650/D.jsonl','v75_t4')]:
        rows=[json.loads(l) for l in open(path)]
        srcs=sorted(set(r['id'] for r in rows)); half=set(srcs[::2])
        Ntr,_,_=tables2([r for r in rows if r['id'] not in half],maxpairs=80); _,Fte,_=tables2([r for r in rows if r['id'] in half],maxpairs=80)
        r1=zit.evaluate(zit.fit_noise(Ntr),Fte)
        folder,files,_,_=SETS[sw]; Nsw,_,_=tables2([r for f in files for r in load(folder,f)]); _,Fall,_=tables2(rows,maxpairs=80)
        r2=zit.evaluate(zit.fit_noise(Nsw),Fall)
        out[name]={'half->half':(r1['pair_pred'],r1['pair_obs'],r1['by_length']),'cool sweep noise->hot':(r2['pair_pred'],r2['pair_obs'],r2['by_length'])}
    for k,v in out.items(): print(k,':',v)
