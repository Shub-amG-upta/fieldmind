import json, itertools, collections, math, os
AUD=os.environ.get('ND_ROOT', '.')+'/results/nd/'
SETS = {  # name: (folder, files, chip, threads)
 'v75_t3': ('length_sm8650', ['LA','LB'], 'v75', 3),  # NHVX=3: lane log 'hwinfo: threads 3' (was mislabelled 4 until 21 Nov)
 'v75_t4': ('m9_distinct_sm8650', ['D_LA','D_LB'], 'v75', 4),  # M9-S58 default arm (D): distinct-prefix sources, lane log 'threads 4'
 'v75_t2': ('length_sm8650_t2', ['LA','LB'], 'v75', 2),
 'v79_t5': ('length_sm8750', ['LA','LB'], 'v79', 5),
 'v79_t6': ('m9_lengthdistinct_sm8750', ['LA','LB','LC'], 'v79', 6),
 'v79_t3': ('length_sm8750_t3', ['LA','LB'], 'v79', 3),
}
def load(folder, f):
    return [json.loads(l) for l in open(AUD+folder+'/'+f+'.jsonl')]
def gap(t):
    v=sorted((x for x in (t.get('top') or {}).values() if isinstance(x,(int,float)) and math.isfinite(x)), reverse=True)
    return v[0]-v[1] if len(v)>1 else None
def pairs_events(rows, skip=2):
    """yield (prompt_id, length, prompt_n, list_of_positions[(pos, gap_ref, event)]) per same-session pair"""
    rows=[r for r in rows[skip:] if r.get('status')=='ok' and r.get('tokens')]
    by=collections.defaultdict(list)
    for r in rows: by[(r['session'], r['id'])].append(r)
    for (sess,pid), calls in by.items():
        for a,b in itertools.combinations(calls,2):
            ta,tb=a['tokens'],b['tokens']; L=min(len(ta),len(tb))
            ev=[]
            for i in range(L):
                g=gap(ta[i]); gb=gap(tb[i])
                d = ta[i]['id']!=tb[i]['id']
                ev.append((i, g, gb, d))
                if d: break
            yield pid, a.get('length'), a.get('prompt_n') or a.get('length'), ev
