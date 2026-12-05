# Out-of-sample two-mechanism test: for each text source, fit the ZIT noise (survivorship-free, clean runs) AND the
# garbage law logit(gamma)=a+b ln n on the OTHER sources; predict the held-out source's pair divergence.
import sys, os, collections, itertools, math, json
import numpy as np
from scipy.optimize import minimize
H=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,H)
from common import SETS, load, gap
import zit, zit2
def bad(r):
    if '@@' in (r.get('reply') or ''): return True
    for t in r.get('tokens') or []:
        lp=t.get('logprob')
        if lp is None or (isinstance(lp,float) and not math.isfinite(lp)): return True
        if any(v is None or (isinstance(v,float) and not math.isfinite(v)) for v in (t.get('top') or {}).values()): return True
    return False
def glaw(rows):
    x=np.array([[math.log(r['length']),bad(r)] for r in rows[2:] if r.get('status')=='ok' and r.get('tokens')],float)
    if x[:,1].sum()==0: return None
    f=lambda th: -np.sum(x[:,1]*np.log(np.clip(1/(1+np.exp(-(th[0]+th[1]*x[:,0]))),1e-9,1))+(1-x[:,1])*np.log(np.clip(1-1/(1+np.exp(-(th[0]+th[1]*x[:,0]))),1e-9,1)))
    return minimize(f,[0,0]).x
out={}
for name in [a for a in sys.argv[1:]] or ('v75_t4','v75_t3','v75_t2','v79_t5','v79_t6'):
    folder,files,chip,thr=SETS[name]
    rows=[r for f in files for r in load(folder,f)]
    srcs=sorted(set(r['id'] for r in rows))
    P=[];O=[];percell=collections.defaultdict(lambda:[[],[]])
    for s in srcs:
        tr=[r for r in rows if r['id']!=s]; te=[r for r in rows if r['id']==s]
        N,_,_=zit2.tables2([r for r in tr if not bad(r)]); par=zit.fit_noise(N); th=glaw(tr)
        ev=[r for r in te[2:] if r.get('status')=='ok' and r.get('tokens')]
        by=collections.defaultdict(list)
        for r in ev: by[(r['session'],r['length'])].append(r)
        for (_,n),calls in by.items():
            gam=0.0 if th is None else 1/(1+math.exp(-(th[0]+th[1]*math.log(n))))
            for a,b in itertools.combinations(calls,2):
                gg=np.array([g if (g:=gap(t)) is not None else 1.0 for t in a['tokens']])
                pnt=1-np.prod(1-zit.q_flip(par,np.full(len(gg),float(n)),gg))
                p=1-(1-gam)**2*(1-pnt); o=int([t['id'] for t in a['tokens']]!=[t['id'] for t in b['tokens']])
                P.append(p);O.append(o);percell[n][0].append(p);percell[n][1].append(o)
    cells={int(k):(round(float(np.mean(v[0])),3),round(float(np.mean(v[1])),3)) for k,v in sorted(percell.items())}
    out[name]={'sources':len(srcs),'pairs':len(O),'pred':round(float(np.mean(P)),3),'obs':round(float(np.mean(O)),3),
               'cell_MAE':round(float(np.mean([abs(a-b) for a,b in cells.values()])),3),
               'brier':round(float(np.mean((np.array(P)-np.array(O))**2)),4),'brier_const':round(float(np.mean(O)*(1-np.mean(O))),4),'cells':cells}
    print(name,json.dumps(out[name]),flush=True)
