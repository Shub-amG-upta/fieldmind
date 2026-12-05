# Independent route to the heat doubling: per-pass odd share -> empirical logit (+0.5 continuity) ->
# Theil-Sen slope of logit vs pass temperature (no likelihood fit, no per-call model).
import sys, os, json, collections, math
import numpy as np
from scipy import stats
H=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,H); sys.path.insert(0,os.environ.get('ND_REPO','.'))
from common import AUD
from bench.nd_posthoc_heat import pass_temps
from bench.nd_tune import record_hash
LOCAL=os.environ.get('ND_LOCAL','.')+'/results/nd/'
def bad(r):
    if '@@' in (r.get('reply') or ''): return True
    for t in r.get('tokens') or []:
        lp=t.get('logprob')
        if lp is None or (isinstance(lp,float) and not math.isfinite(lp)): return True
        if any(v is None or (isinstance(v,float) and not math.isfinite(v)) for v in (t.get('top') or {}).values()): return True
    return False
for name,folder in [('v79 stock M9-S103',AUD+'m9_heatdef_sm8750'),('v75 75us M9-S84',LOCAL+'m9_heatage_sm8650')]:
    T=[];L=[]
    for arm in ['B_a','P_a','R_a','R_b','P_b','B_b']:
        rows=[json.loads(l) for l in open(os.path.join(folder,arm+'.jsonl'))]
        temp=pass_temps(os.path.join(folder,arm+'.passes.tsv'))
        ok=[r for r in rows if r.get('status')=='ok' and r.get('tokens')]
        byp=collections.defaultdict(list)
        for r in ok: byp[r['id']].append(record_hash(r['tokens']))
        mode={k:collections.Counter(v).most_common(1)[0][0] for k,v in byp.items()}
        per=collections.defaultdict(lambda:[0,0])
        for r in ok:
            if r['rep'] in temp and not bad(r):
                per[r['rep']][0]+=record_hash(r['tokens'])!=mode[r['id']]; per[r['rep']][1]+=1
        for rep,(k,n) in per.items():
            T.append(temp[rep]); L.append(math.log((k+.5)/(n-k+.5)))
    s,i,lo,hi=stats.theilslopes(L,T)
    print(name,'passes',len(T),'Theil-Sen doubling degC',round(math.log(2)/s,1),'95% CI',round(math.log(2)/hi,1),'-',round(math.log(2)/lo,1) if lo>0 else 'inf')
    o=np.argsort(T); Ta=np.array(T)[o]; La=np.array(L)[o]
    sh=1/(1+np.exp(-La))
    for b in np.array_split(np.arange(len(Ta)),9):
        print('   T %.1f-%.1f  mean share %.3f  zero-passes %d/%d'%(Ta[b].min(),Ta[b].max(),sh[b].mean(),int((La[b]<-3.6).sum()),len(b)))
    # interior passes only (0<k<n): removes the continuity floor
    m=(La>-3.6)&(La<3.6)
    if m.sum()>5:
        s2=stats.theilslopes(La[m],Ta[m])[0]; print('   interior passes',int(m.sum()),'doubling',round(math.log(2)/s2,1))
