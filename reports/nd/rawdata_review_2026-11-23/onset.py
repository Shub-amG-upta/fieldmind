import json,collections,hashlib,subprocess,sys
def H(r): return hashlib.md5(json.dumps(r['tokens'],sort_keys=True).encode()).hexdigest()
def load_git(p):
    t=subprocess.run(['git','show','origin/nd-paper:'+p],capture_output=True,text=True).stdout
    return [json.loads(x) for x in t.splitlines() if x.strip()]
def ref_of(rowsets):
    ref={}
    for rows in rowsets:
        for r in rows[2:]:
            if r.get('status')=='ok' and r.get('tokens'): ref.setdefault(r['id'],set()).add(H(r))
    return {k:next(iter(v)) for k,v in ref.items() if len(v)==1}
def blocks(rows,ref,bs=20):
    k=collections.Counter(); n=collections.Counter()
    for i,r in enumerate(rows):
        if r.get('status')!='ok' or r.get('id') not in ref or not r.get('tokens'): continue
        q=i//bs; n[q]+=1; k[q]+=H(r)==ref[r['id']]
    return [(k[q],n[q]) for q in sorted(n)]
for run in sys.argv[1:]:
    d='results/nd/'+run
    C=[load_git(f'{d}/C_a.jsonl'),load_git(f'{d}/C_b.jsonl')]
    ref=ref_of(C)
    for a in ('D_a','D_b'):
        rows=load_git(f'{d}/{a}.jsonl')
        print(f'{run:16s} {a} ref {len(ref):2d}  equal-to-fix per 20 calls:', ' '.join(f'{x}/{y}' for x,y in blocks(rows,ref)))
