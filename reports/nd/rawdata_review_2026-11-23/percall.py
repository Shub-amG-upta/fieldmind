import json,collections,hashlib
S='/private/tmp/claude-501/-Users-shubhamgupta-Desktop-field-mind/4c5c72b7-0d30-466c-b3eb-26c6df296e4f/scratchpad'
B='/Users/shubhamgupta/Desktop/field-mind/.worktrees/'
scan=json.load(open(S+'/scan.json')); L={int(k):v for k,v in json.load(open(S+'/plen.json')).items()}
def H(r): return hashlib.md5(json.dumps(r['tokens'],sort_keys=True).encode()).hexdigest()
out=collections.defaultdict(lambda: collections.defaultdict(lambda:[0,0]))
firstdiv=collections.defaultdict(list)
for chip in ('sm8650','sm8750'):
    arms=[o for o in scan if chip in o['file'] and o['n_prompts']==20 and o['calls']>=90 and 0<len(o['varying'])<15]
    for o in arms:
        rows=[json.loads(x) for x in open(B+o['file']) if x.strip()]
        rows=[r for r in rows if 'id' in r][2:]
        rows=[r for r in rows if r.get('status')=='ok' and r.get('tokens')]
        by=collections.defaultdict(list)
        for i,r in enumerate(rows): by[int(r['id'])].append((i,r))
        for pid,lst in by.items():
            c=collections.Counter(H(r) for _,r in lst); mode=c.most_common(1)[0][0]
            modal=[r for _,r in lst if H(r)==mode][0]
            for k,(i,r) in enumerate(lst):
                odd=H(r)!=mode
                for key in (('rep',k),('pid',pid),('pos_in_arm', i*5//len(rows))):
                    out[chip][key][0]+=odd; out[chip][key][1]+=1
                if odd:
                    a,b=modal['tokens'],r['tokens']
                    j=next((t for t in range(min(len(a),len(b))) if json.dumps(a[t],sort_keys=True)!=json.dumps(b[t],sort_keys=True)), min(len(a),len(b)))
                    firstdiv[chip].append(j)
for chip in out:
    d=out[chip]
    print(chip)
    print('  by rep (k-th call of that prompt):', ' '.join(f"{k[1]}:{v[0]}/{v[1]}={v[0]/v[1]:.3f}" for k,v in sorted(d.items()) if k[0]=='rep'))
    print('  by position in arm (fifths):', ' '.join(f"{k[1]}:{v[0]/v[1]:.3f}" for k,v in sorted(d.items()) if k[0]=='pos_in_arm'))
    pr=sorted(((k[1],v[0]/v[1]) for k,v in d.items() if k[0]=='pid'), key=lambda t:-t[1])
    print('  by prompt (rate):', ' '.join(f"{p}:{r:.3f}" for p,r in pr))
    fd=firstdiv[chip]; c=collections.Counter(min(x,10) for x in fd)
    print('  first differing token position (10 = 10+):', dict(sorted(c.items())), 'n', len(fd))
