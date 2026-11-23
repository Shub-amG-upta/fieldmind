import json,collections,sys,os
sys.path.insert(0,'.')
from bench import nd_s125_129 as P
def run(rows, blocks, label):
    rows=[r for r in rows if 'id' in r]
    f=P.odd_flags(rows)
    pos=collections.defaultdict(lambda:[0,0]); temp=collections.defaultdict(lambda:[0,0])
    for b,kind,t0 in blocks:
        fl=f[b*12:(b+1)*12]
        for j,x in enumerate(fl):
            if x is None: continue
            pos[(kind,j//4)][0]+=x; pos[(kind,j//4)][1]+=1
        if t0 is not None:
            tb=int(t0//10)*10
            n=[x for x in fl if x is not None]; temp[(kind,tb)][0]+=sum(n); temp[(kind,tb)][1]+=len(n)
    print(label)
    for k in 'CH':
        print('  ',k,'odd share by thirds of the 12-call block:', ' '.join(f"{pos[(k,t)][0]}/{pos[(k,t)][1]}={pos[(k,t)][0]/max(1,pos[(k,t)][1]):.2f}" for t in range(3)))
    print('   odd share by block start temperature (10 °C bins):', ' '.join(f"{k}{tb}:{v[0]}/{v[1]}" for (k,tb),v in sorted(temp.items(),key=lambda x:(x[0][1],x[0][0]))))
def blk(path):
    out=[]
    for line in open(path):
        b,kind,t0=line.split()[:3]; out.append((int(b),kind,None if t0=='None' else float(t0)))
    return out
for d,fn in [('results/nd/m9_s130_sm8650','S130.jsonl'),('results/nd/m9_s150_sm8650','S130.jsonl')]:
    rows=[json.loads(x) for x in open(f'{d}/{fn}') if x.strip()]
    run(rows, blk(f'{d}/blocks.tsv'), d.split('/')[-1])
