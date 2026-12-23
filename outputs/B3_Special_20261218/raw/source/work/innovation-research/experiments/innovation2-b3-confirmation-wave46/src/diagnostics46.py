"""Read-only, descriptive robustness checks. No additional inclusion or acceptance criteria."""
import csv,statistics as st,collections,json
from pathlib import Path
w=Path(__file__).resolve().parents[1]
s=w/'raw/stats'
rows=list(csv.DictReader((s/'requests.csv').open()))
cases=list(csv.DictReader((s/'by-case.csv').open()))
pre={a:json.loads((w/'raw'/a/'boot.json').read_bytes()) for a in 'LR'}
u=json.loads((s/'summary.json').read_bytes())
pools=sum(v['pool'] for v in pre.values());objs=sum(v['objects'] for v in pre.values())
out=dict(objects=objs,pools=pools)
for p in ['native','hard']:
    m=[r for r in rows if r['protocol']==p]
    cc=[r for r in cases if r['protocol']==p]
    e=out[p]={}
    for a in ('A1','A2','A3','A5'):
        ar=[r for r in m if r['arm']==a]
        assert len(ar)==252
        e[a]=dict(stops=dict(collections.Counter(v['task'] for v in ar)),n=sum(int(v['physical']) for v in ar),
            fg=sum(int(v['fg']) for v in ar),worker_rows=sum(int(v['worker_rows']) for v in ar),
            selected=[{k:x[k] for k in ['id','d','fg','nit','task','physical','overshoot','denied','cif']} for x in ar if int(x['denied']) or int(x['overshoot'])],
            gc=sum(float(x['gc_s']) for x in ar),seconds=sum(float(x['wall_s']) for x in ar))
    for x in ('A1','A2','A3'):
        for k in ['wall_s','core_s']:
            q=sorted(float(v[x+'_'+k])-float(v['A5_'+k]) for v in cc)
            e[x][k+'_diff']=dict(gain=sum(q),top=sum(q[-3:]),fast=sum(v>0 for v in q))
        e[x]['all_three_faster']=sum(all(next(float(v['wall_s']) for v in m if v['arm']=='A5' and v['i']==r['i'] and v['rep']==t)<next(float(v['wall_s']) for v in m if v['arm']==x and v['i']==r['i'] and v['rep']==t) for t in ('0','1','2')) for r in cc)
    e['cold_setup_extra']=objs-pools
    for x in ('A1','A3'):
        e[x]['setup_comparison']=1-(e['A5']['seconds']+objs)/(e[x]['seconds']+(pools if x=='A1' else 0))
        assert abs(e[x]['setup_comparison']-u[p]['comparison'][x]['with_setup'])<1e-12
    e['witness_out']=1-sum(float(v['A5_wall_s']) for v in cc if v['id']!='JVASP-12551')/sum(float(v['A1_wall_s']) for v in cc if v['id']!='JVASP-12551')
    e['distinct_cif']=len(set(v['cif'] for v in m if v['arm']=='A5'))
(s/'diagnostics.json').write_text(json.dumps(out,indent=2)+'\n')
