import sys, math, collections, itertools, json, os
import numpy as np
from scipy import stats
from scipy.optimize import minimize
H=os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0,H); sys.path.insert(0,os.environ.get('ND_REPO','.'))
from common import *
import zit, zit2
from bench.nd_posthoc_heat import pass_temps
from bench.nd_tune import record_hash
from bench import nd_gsm8k
LOCAL=os.environ.get('ND_LOCAL','.')+'/results/nd/'
def bad(r):
    if '@@' in (r.get('reply') or ''): return True
    for t in r.get('tokens') or []:
        lp=t.get('logprob')
        if lp is None or (isinstance(lp,float) and not math.isfinite(lp)): return True
        if any(v is None or (isinstance(v,float) and not math.isfinite(v)) for v in (t.get('top') or {}).values()): return True
    return False
R={}
# ---------- 1. two-mechanism prediction ----------
def two_mech(rows_fit, rows_eval, maxpairs=None):
    clean_fit=[r for r in rows_fit if not bad(r)]
    N,_,_=zit2.tables2(clean_fit); par=zit.fit_noise(N)
    ev=[r for r in rows_eval[2:] if r.get('status')=='ok' and r.get('tokens')]
    by=collections.defaultdict(list)
    for r in ev: by[(r['session'],r['id'],r.get('length'))].append(r)
    pred=[];obs=[]
    for k,calls in by.items():
        gam=np.mean([bad(c) for c in calls])            # per-run garbage rate in this cell (measured, not predicted)
        prs=itertools.combinations(calls,2)
        if maxpairs: prs=itertools.islice(prs,maxpairs)
        for a,b in prs:
            ta=a['tokens']; gg=np.array([g if (g:=gap(t)) is not None else 1.0 for t in ta]); nn=a.get('length') or 700
            q=zit.q_flip(par,np.full(len(gg),float(nn)),gg); pnt=1-np.prod(1-q)
            pg=1-(1-gam)**2
            pred.append(1-(1-pg)*(1-pnt)); obs.append(int([t['id'] for t in ta]!=[t['id'] for t in b['tokens']]))
    return round(float(np.mean(pred)),3), round(float(np.mean(obs)),3), len(obs)
two={}
for name,(folder,files,chip,thr) in SETS.items():
    if name=='v79_t3': continue
    rows=[r for f in files for r in load(folder,f)]
    two[name]=two_mech(rows,rows)
rows=[json.loads(l) for l in open(AUD+'st1_sm8750/D.jsonl')]; srcs=sorted(set(r['id'] for r in rows)); half=set(srcs[::2])
two['ST1_v79_t6 (noise fit on half the prompts, predict the other half)']=two_mech([r for r in rows if r['id'] not in half],[r for r in rows if r['id'] in half],maxpairs=80)
rows=[json.loads(l) for l in open(LOCAL+'st1_sm8650/D.jsonl')]; srcs=sorted(set(r['id'] for r in rows)); half=set(srcs[::2])
two['ST1_v75_t4 (half->half)']=two_mech([r for r in rows if r['id'] not in half],[r for r in rows if r['id'] in half],maxpairs=80)
R['1 two-mechanism (pred, obs, pairs)']=two
# ---------- 2. garbage-rate law ----------
gr=[]
for name in ('v79_t6','v79_t5'):
    folder,files,chip,thr=SETS[name]
    for f in files:
        for r in load(folder,f)[2:]:
            if r.get('status')=='ok' and r.get('tokens'): gr.append((r['length'],thr,int(bad(r))))
gr=np.array(gr,float)
def nll(th,X,y):
    p=1/(1+np.exp(-(X@th))); p=np.clip(p,1e-9,1-1e-9); return -np.sum(y*np.log(p)+(1-y)*np.log(1-p))
m6=gr[:,1]==6; X=np.column_stack([np.ones(m6.sum()),np.log(gr[m6,0])]); th=minimize(nll,[0,0],args=(X,gr[m6,2])).x
R['2 garbage law v79 6 threads: logit P(run is garbage) = a + b ln n']={'a':round(float(th[0]),3),'b':round(float(th[1]),3),
   'P at n=100,700,2500':[round(float(1/(1+np.exp(-(th[0]+th[1]*math.log(x))))),3) for x in (100,700,2500)],'garbage runs at 5 threads':int(gr[~m6,2].sum())}
# ---------- 3. heat law: exponential vs Arrhenius ----------
def heat_rows(folder):
    out=[]
    for arm in ['B_a','P_a','R_a','R_b','P_b','B_b']:
        rows=[json.loads(l) for l in open(os.path.join(folder,arm+'.jsonl'))]
        temp=pass_temps(os.path.join(folder,arm+'.passes.tsv'))
        ok=[r for r in rows if r.get('status')=='ok' and r.get('tokens')]
        byp=collections.defaultdict(list)
        for r in ok: byp[r['id']].append(record_hash(r['tokens']))
        mode={k:collections.Counter(v).most_common(1)[0][0] for k,v in byp.items()}
        for r in ok:
            t=temp.get(r['rep'])
            if t is not None and not bad(r): out.append((t,int(record_hash(r['tokens'])!=mode[r['id']])))
    return np.array(out,float)
heat={}
for name,folder in [('v79 stock M9-S103',AUD+'m9_heatdef_sm8750'),('v75 75us M9-S84',LOCAL+'m9_heatage_sm8650')]:
    D=heat_rows(folder); T=D[:,0]; y=D[:,1]
    Xe=np.column_stack([np.ones(len(T)),T]); te=minimize(nll,[0,0],args=(Xe,y)).x; ll_e=-nll(te,Xe,y)
    Xa=np.column_stack([np.ones(len(T)),-1/(T+273.15)]); ta=minimize(nll,[0,0],args=(Xa,y),method='Nelder-Mead',options={'maxiter':5000}).x; ll_a=-nll(ta,Xa,y)
    Xc=np.ones((len(T),1)); tc=minimize(nll,[0],args=(Xc,y)).x; ll_c=-nll(tc,Xc,y)
    kB=8.617e-5
    heat[name]={'calls':len(y),'odd share':round(float(y.mean()),3),'logLik const / exp(T) / Arrhenius':[round(float(x),1) for x in (ll_c,ll_e,ll_a)],
                'odds double every (deg C)':round(float(math.log(2)/te[1]),1) if te[1]>0 else None,
                'Arrhenius Ea (eV)':round(float(ta[1]*kB),3),
                'LR test exp(T) vs none: p':float(stats.chi2.sf(2*(ll_e-ll_c),1))}
R['3 heat law (per call, record-level odd, clean runs; pass-start cpu C)']=heat
# ---------- 4. distinct answers in k runs ----------
def distinct(rows,k):
    ok=[r for r in rows[2:] if r.get('status')=='ok']
    by=collections.defaultdict(list)
    for r in ok: by[(r['session'],r['id'],r.get('length'))].append(r.get('reply') or '')
    err2=[];errV=[];obsl=[];p2l=[]
    for key,rep in by.items():
        if len(rep)<k: continue
        rep=rep[:k]; prs=list(itertools.combinations(rep,2)); P2=sum(a!=b for a,b in prs)/len(prs)
        pi=0.5+0.5*math.sqrt(max(0.0,1-2*P2)) if P2<=0.5 else 0.5     # two-answer model
        e2=2-pi**k-(1-pi)**k if P2>0 else 1.0
        m=math.sqrt(max(0.0,1-P2)); eV=(1-(1-m)**k)+k*(1-m)            # modal + unique variants
        o=len(set(rep)); obsl.append(o); err2.append(e2-o); errV.append(eV-o); p2l.append(P2)
    return {'prompts':len(obsl),'mean distinct observed':round(float(np.mean(obsl)),2),'two-answer model bias / MAE':(round(float(np.mean(err2)),2),round(float(np.mean(np.abs(err2))),2)),
            'modal+unique-variants bias / MAE':(round(float(np.mean(errV)),2),round(float(np.mean(np.abs(errV))),2))}
R['4 distinct answers among k runs (text), predicted from pairwise disagreement']={
 'v79 ST-1 k=25':distinct([json.loads(l) for l in open(AUD+'st1_sm8750/D.jsonl')],25),
 'v75 ST-1 k=25':distinct([json.loads(l) for l in open(LOCAL+'st1_sm8650/D.jsonl')],25),
 'v79 GSM8K k=5':distinct([json.loads(l) for l in open(AUD+'m9_gsm8k_sm8750/D_s1.jsonl')],5)}
# ---------- 5. benchmark accuracy overdispersion ----------
req=json.load(open(os.path.join(os.environ.get('ND_REPO','.'),'reports/data/nd_gsm8k100_requests.json')))['requests']
gold={r['id']:r['answer'] for r in req}
od={}
for name,path in [('v79 default s1',AUD+'m9_gsm8k_sm8750/D_s1.jsonl'),('v79 default s2',AUD+'m9_gsm8k_sm8750/D_s2.jsonl'),('v79 fix s1',AUD+'m9_gsm8k_sm8750/F_s1.jsonl'),
                  ('v75 default s1',AUD+'m9_gsm8k_sm8650/D_s1.jsonl'),('v75 default s2',AUD+'m9_gsm8k_sm8650/D_s2.jsonl')]:
    rows=[json.loads(l) for l in open(path)]
    C=collections.defaultdict(dict)
    for r in rows: C[r['rep']][r['id']]=int(nd_gsm8k.final_number(r.get('reply'))==gold.get(r['id']))
    reps=sorted(C); ids=sorted(set().union(*[set(C[p]) for p in reps]))
    acc=[np.mean([C[p].get(i,0) for i in ids]) for p in reps]
    c=np.array([np.mean([C[p].get(i,0) for p in reps]) for i in ids])
    sd_ind=math.sqrt(np.sum(c*(1-c)))/len(ids)
    od[name]={'accuracy per pass':[round(float(a),2) for a in acc],'observed SD':round(float(np.std(acc,ddof=1)),3),
              'SD if questions flipped independently':round(float(sd_ind),3),'ratio':round(float(np.std(acc,ddof=1)/sd_ind),1) if sd_ind>0 else None}
R['5 GSM8K accuracy spread vs independent-flip prediction']=od
print(json.dumps(R,indent=1,default=str))
