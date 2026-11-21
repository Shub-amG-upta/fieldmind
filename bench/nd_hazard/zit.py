import os
"""Zero-inflated scaled-t noise model: fit the noise (no flips used), then predict flips."""
import sys, math, collections, itertools, json
import numpy as np
from scipy import stats
from scipy.optimize import minimize
from scipy.stats import spearmanr
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from common import *
LOCAL=os.environ.get('ND_LOCAL','.')+'/results/nd/'
G0=0.05  # DESIGN: offset in the gap dependence of the noise scale

def tables(rows, skip=2, maxpairs=None):
    """noise samples (n, g_a, dgap) at identical-prefix positions; flip table (pair, n, g_a, event)"""
    rows=[r for r in rows[skip:] if r.get('status')=='ok' and r.get('tokens')]
    by=collections.defaultdict(list)
    for r in rows: by[(r['session'],r['id'],r.get('length'))].append(r)
    noise=[]; flips=[]; pid=0
    for (s,src,ln),calls in by.items():
        prs=itertools.combinations(calls,2)
        if maxpairs: prs=itertools.islice(prs,maxpairs)
        for a,b in prs:
            for x,y in zip(a['tokens'],b['tokens']):
                ga,gb=gap(x),gap(y)
                if ga is None: break
                ev = x['id']!=y['id']
                flips.append((pid,ln,ga,int(ev),src))
                if ev: break
                if gb is not None: noise.append((ln,ga,ga-gb))
            pid+=1
    return np.array(noise,float), flips

def fit_noise(N):
    n,g,d=N[:,0],N[:,1],N[:,2]
    nz=(d!=0).astype(float)
    # pi(n): logistic in log n
    def nll_pi(th):
        p=1/(1+np.exp(-(th[0]+th[1]*np.log(n)))); p=np.clip(p,1e-9,1-1e-9)
        return -np.sum(nz*np.log(p)+(1-nz)*np.log(1-p))
    tp=minimize(nll_pi,[0,0],method='Nelder-Mead').x
    m=d!=0
    if m.sum()<50: return {'pi':tp,'t':None}
    # nonzero part: scaled t, scale = exp(a + b log n + c log(g+G0)), dof nu
    def nll_t(th):
        a,b,c,lnu=th; s=np.exp(a+b*np.log(n[m])+c*np.log(g[m]+G0)); nu=np.exp(lnu)+1.0
        return -np.sum(stats.t.logpdf(d[m]/s,nu)-np.log(s))
    tt=minimize(nll_t,[-4,0.3,0.5,1.0],method='Nelder-Mead',options={'maxiter':4000,'xatol':1e-4,'fatol':1e-4}).x
    return {'pi':tp,'t':tt}

def q_flip(par, n, g):
    """P(flip at a token with reference gap g, prompt n) = pi(n) * P(D > g), D ~ scaled t (one-sided: the other run's gap crosses 0)"""
    a0,a1=par['pi']; pi=1/(1+np.exp(-(a0+a1*np.log(n))))
    if par['t'] is None: return np.zeros_like(g)+1e-7
    a,b,c,lnu=par['t']; s=np.exp(a+b*np.log(n)+c*np.log(g+G0)); nu=np.exp(lnu)+1.0
    return np.clip(pi*stats.t.sf(g/s,nu),1e-9,1-1e-9)

def evaluate(par, flips):
    pid=np.array([f[0] for f in flips]); n=np.array([f[1] for f in flips],float); g=np.array([f[2] for f in flips],float); y=np.array([f[3] for f in flips],float)
    q=q_flip(par,n,g)
    ll=-np.mean(y*np.log(q)+(1-y)*np.log(1-q))
    P=collections.defaultdict(lambda:[1.0,0]); cellp=collections.defaultdict(list); cello=collections.defaultdict(list); pn={}
    for i,qi,yi,nn in zip(pid,q,y,n): P[i][0]*=(1-qi); P[i][1]=max(P[i][1],yi); pn[i]=nn
    for i,(keep,o) in P.items(): cellp[pn[i]].append(1-keep); cello[pn[i]].append(o)
    cp=np.array([np.mean(cellp[k]) for k in sorted(cellp)]); co=np.array([np.mean(cello[k]) for k in sorted(cellp)])
    return {'token_logloss':round(float(ll),5),'pair_pred':round(float(np.mean([1-v[0] for v in P.values()])),3),
            'pair_obs':round(float(np.mean([v[1] for v in P.values()])),3),'cell_MAE':round(float(np.mean(np.abs(cp-co))),4),
            'by_length':{int(k):(round(float(a),3),round(float(b),3)) for k,a,b in zip(sorted(cellp),cp,co)}}

if __name__ == "__main__":
    out={}
    if __name__ != "__main__": out=None
    # A. per setting: fit noise on the sweep (all sources except one), predict flips of the held-out source; then pooled
    for name,(folder,files,chip,thr) in SETS.items():
        rows=[r for f in files for r in load(folder,f)]
        N,F=tables(rows)
        srcs=sorted(set(f[4] for f in F))
        if not len(N) or (N[:,2]!=0).sum()<50: out[name]='noise almost always zero (no race)'; continue
        # leave-one-source-out: refit noise without that source's rows
        allpred=[]; 
        par_full=fit_noise(N)
        res_full=evaluate(par_full,F)
        a,b,c,lnu=par_full['t']; out[name]={'pi(n)=logistic(a0+a1 ln n)':[round(float(x),3) for x in par_full['pi']],
            'scale=exp(a+b ln n + c ln(g+0.05))':[round(float(a),3),round(float(b),3),round(float(c),3)],'nu':round(float(np.exp(lnu)+1),2),
            'in-sample':res_full}
    # B. unseen: noise fitted on ST-1 hot sessions' OWN noise -> predict their flips (fair: same conditions, flips never used)
    for name,path in [('ST1_v79_t6',AUD+'st1_sm8750/D.jsonl'),('ST1_v75_t4',LOCAL+'st1_sm8650/D.jsonl')]:
        rows=[json.loads(l) for l in open(path)]
        N,F=tables(rows,maxpairs=80)
        # split by source: fit noise on half the sources, predict flips on the other half
        srcs=sorted(set(f[4] for f in F)); half=set(srcs[::2])
        Nrows=[]; 
        # rebuild noise per source for the split
        Ntr,Ftr=tables([r for r in rows if r['id'] not in half] , maxpairs=80); Nte,Fte=tables([r for r in rows if r['id'] in half], maxpairs=80)
        par=fit_noise(Ntr)
        out[name]={'fit on half the prompts, predict the other half':evaluate(par,Fte)}
        # and the sweep-fitted noise of the same setting (cool) on these hot flips
        sw={'ST1_v79_t6':'v79_t6','ST1_v75_t4':'v75_t3'}[name]
        folder,files,_,_=SETS[sw]; Nsw,_=tables([r for f in files for r in load(folder,f)])
        out[name]['noise from the cool sweep, predict hot ST-1']=evaluate(fit_noise(Nsw),F)
    print(json.dumps(out,indent=1,default=str))
    
