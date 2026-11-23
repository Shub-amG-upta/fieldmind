import json,subprocess,sys,datetime as dt,numpy as np,bisect
sys.path.insert(0,'.')
from bench import nd_s125_129 as P
from scipy.optimize import minimize
from scipy.stats import fisher_exact
def src(p, git): return subprocess.run(['git','show','origin/nd-paper:'+p],capture_output=True,text=True).stdout if git else open(p).read()
def ts(s): return dt.datetime.strptime(s,'%Y-%m-%d %H:%M:%S').timestamp()
def analyse(d, stem, git, label):
    rows=[json.loads(x) for x in src(f'{d}/{stem}.jsonl',git).splitlines() if x.strip()]; rows=[r for r in rows if 'id' in r]
    tt=[l.split() for l in src(f'{d}/{stem}.temps.txt',git).splitlines() if l.strip()]
    tt=[(ts(a+' '+b),float(c)) for a,b,c in [x[:3] for x in tt] if c!='None']
    tx=[a for a,_ in tt]
    blocks=[l.split() for l in src(f'{d}/blocks.tsv',git).splitlines() if l.strip()]
    f=P.odd_flags(rows)
    T=[];Y=[];K=[];J=[]
    for b in blocks:
        bi,kind,t0,start=int(b[0]),b[1],b[2],b[3].replace('_',' ')
        t=ts(start)
        for j in range(12):
            i=bi*12+j
            if i>=len(rows): break
            k=bisect.bisect_left(tx,t); k=min(max(k,0),len(tx)-1)
            temp=tt[k][1] if abs(tx[k]-t)<45 else None
            if f[i] is not None and temp is not None:
                T.append(temp);Y.append(f[i]);K.append(kind);J.append(j)
            t+= (rows[i].get('latency_ms') or 0)/1000
    T=np.array(T);Y=np.array(Y);J=np.array(J);K=np.array(K)
    print(label,'calls with a temperature',len(Y),'of',len(rows))
    print('   odd share by CPU temperature at the call:', '  '.join(f'{lo}-{lo+10}C {Y[(T>=lo)&(T<lo+10)].sum()}/{((T>=lo)&(T<lo+10)).sum()}' for lo in range(30,110,10) if ((T>=lo)&(T<lo+10)).sum()))
    def nll(th):
        z=th[0]+th[1]*(T-60)/10; p=np.clip(1/(1+np.exp(-z)),1e-9,1-1e-9); return -(Y*np.log(p)+(1-Y)*np.log(1-p)).sum()
    a,b=minimize(nll,[1,1],method='Nelder-Mead').x
    print(f'   logistic on temperature: odds x{np.exp(b):.2f} per 10 C; P(odd)=0.5 at {60-10*a/b:.1f} C')
    m=J<4
    oc=Y[m&(K=="C")].sum(); nc=(m&(K=="C")).sum(); oh=Y[m&(K=="H")].sum(); nh=(m&(K=="H")).sum()
    print(f'   first 4 calls of each block: C {oc}/{nc} = {oc/nc:.2f}, H {oh}/{nh} = {oh/nh:.2f}; one-sided Fisher p = {fisher_exact([[oh,nh-oh],[oc,nc-oc]],alternative="greater").pvalue:.2g} (POST HOC)')
    m=J>=4
    oc=Y[m&(K=="C")].sum(); nc=(m&(K=="C")).sum(); oh=Y[m&(K=="H")].sum(); nh=(m&(K=="H")).sum()
    print(f'   calls 5-12: C {oc}/{nc} = {oc/nc:.2f}, H {oh}/{nh} = {oh/nh:.2f}')
analyse('results/nd/m9_s125_sm8750','S125',True,'M9-S125 (8 Elite)')
analyse('results/nd/m9_s130_sm8650','S130',False,'M9-S130 (8 Gen 3)')
analyse('results/nd/m9_s150_sm8650','S130',False,'M9-S150 (8 Gen 3)')
