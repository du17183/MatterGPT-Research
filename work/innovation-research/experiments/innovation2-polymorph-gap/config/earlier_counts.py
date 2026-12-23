"""Retrospective counts only. No material generation, new scoring, selection policy or model fitting."""
import collections,csv,hashlib,itertools,json
from pathlib import Path
D=Path(__file__).resolve().parent
def read(path,h):
    p=D.parent/path
    b=p.read_bytes()
    assert hashlib.sha256(b).hexdigest()==h
    return json.loads(b)
a=read('innovation2-q01-oracle/raw/oracle-audit.json','1cbddd286736994a7d78f2a733c5009292847c259bc73ca76238fec424ca85d2')
q=read('innovation2-q10/raw/property_data.json','ec00ab20c0a620cf97d039d08330183bed10bfbbb41ae08b0449c2131f86f90d')
t=a['targets']
assert len(t)==len({r['target']for r in t})==64
keys=['reasonable','unique','d4_unique','eform_hit','gap_hit']
j='joint_unique'
scenarios=['preserve_counts','one_replacement','unchanged_unique','unchanged_unique_and_marginals','service_sum_cap','one_with_service_cap']
output=[];facets={}
for base in ['A3','A5']:
    for idx,r in enumerate(t):
        b=r['selected'][base];o=r['combinations']
        assert len(o)==20 and {tuple(sorted(v['order']))for v in o}==set(itertools.combinations(range(6),3))
        assert not any(v['metric_errors']for v in o)
        def safe(z):return all(z[k]>=b[k]for k in keys)
        def delta(v):return len(set(v['order'])-set(b['order']))
        def within(v):return v['b3_service_s_sum']<=b['b3_service_s_sum']+1e-10
        vset=[v for v in o if safe(v)]
        def best(f):return max(v[j]for v in vset if f(v))
        vals=[best(lambda v: True),best(lambda v:delta(v)<=1),best(lambda v:v['unique']==b['unique']),best(lambda v:all(v[k]==b[k]for k in keys)),best(within),best(lambda v:delta(v)<=1 and within(v))]
        assert min(vals)>=b[j]
        single=[v for v in o if delta(v)==1]
        assert len(single)==9
        output.append(dict(method=base,block=r['block'],target=r['target'],current=b[j],**dict(zip(scenarios,vals)),safe_gain_moves=sum(safe(v) and v[j]>b[j]for v in single),harm_moves=sum(not safe(v) or v[j]<b[j]for v in single)))
    rows=[x for x in output if x['method']==base]
    facets[base]={'current':sum(x['current']for x in rows),'sums':{s:sum(x[s]for x in rows)for s in scenarios},'pools':{s:sum(x[s]>x['current']for x in rows)for s in scenarios},'single_swaps':len(rows)*9,'positive_no_drop':sum(x['safe_gain_moves']for x in rows),'some_drop':sum(x['harm_moves']for x in rows)}
with (D/'pools.csv').open('w',newline='')as f:
    w=csv.DictWriter(f,fieldnames=output[0]);w.writeheader();w.writerows(output)
items=collections.defaultdict(list)
for r in q['data_rows']:items[str(r['composition'])].append(r)
assert len(items)==18318
pairs=[(g,x,y)for g,v in items.items()for x,y in itertools.combinations(v,2)if x['z0']!=y['z0'] and x['cif']!=y['cif']]
assert len(pairs)==2835
signals={}
for m in [.5,1.]:
    for mode in ['all','same_phase','same_phase_positive']:
        c=collections.Counter(g for g,x,y in pairs if abs(x['gap']-y['gap'])>=m and (mode=='all'or x['phase']==y['phase'])and(mode!='same_phase_positive'or min(x['gap'],y['gap'])>0))
        signals[str(m)+'_'+mode]={'pairs':sum(c.values()),'compositions':len(c)}
summary={'Q01':facets,'Q10_gap':signals,'energy_pairs_0.1':sum(abs(x['energy']-y['energy'])>=.1 for g,x,y in pairs)}
(D/'counts.json').write_text(json.dumps(summary,indent=2)+'\n')
print(summary)
