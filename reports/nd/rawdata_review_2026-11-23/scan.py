import json, sys, hashlib, collections, os
from pathlib import Path
dirs=[l.strip() for l in open(sys.argv[1])]
base=Path('/Users/shubhamgupta/Desktop/field-mind/.worktrees')
out=[]
for d in dirs:
    p=base/d
    for f in sorted(p.glob('*.jsonl')):
        try:
            rows=[json.loads(x) for x in open(f) if x.strip()]
        except Exception: continue
        rows=[r for r in rows if isinstance(r,dict) and 'id' in r]
        if len(rows)<40: continue
        by=collections.defaultdict(list)
        for r in rows[2:]:
            if r.get('status')=='ok' and r.get('tokens'):
                by[r['id']].append(hashlib.md5(json.dumps(r['tokens'],sort_keys=True).encode()).hexdigest())
        if len(by)<5: continue
        var=sorted(k for k,v in by.items() if len(set(v))>1)
        out.append({'file':str(f.relative_to(base)),'n_prompts':len(by),'calls':sum(map(len,by.values())),'varying':var})
json.dump(out,open(sys.argv[2],'w'))
part=[o for o in out if 0<len(o['varying'])<o['n_prompts']]
print(len(out),'arm files;',len(part),'partial')
