"""Independent receipt recount, CPU and paired point estimates. No numerical jobs."""
from pathlib import Path
from statistics import median
from collections import Counter
from math import fsum,isclose
import json,csv,hashlib
w=Path(__file__).resolve().parents[1];raw=w/'raw';out=raw/'stats'
read=lambda p:json.loads(p.read_bytes())
def get(n):
    with (out/(n+'.csv')).open() as f:return list(csv.DictReader(f))
def close(x,y):assert isclose(x,float(y),rel_tol=1e-11,abs_tol=1e-12),(x,y)
for name,h in read(w/'config/seal.json')['files'].items():assert hashlib.sha256((w/name).read_bytes()).hexdigest()==h
d={};status=Counter()
for p in sorted(raw.glob('[LR]/*/receipt.json')):
    r=read(p);m=r['stage2'][0];key=(r['i'],r['protocol'],r['arm'])
    assert key not in d
    assert r['gc'] and r['clean'] and m['same']
    assert m['physical']==(m['signature']['d']+1)*m['fg']
    if r['protocol']=='hard':assert m['physical']<=15000
    close(r['worker_s']+r['parent_s'],r['core_s'])
    cif=p.parent/'structures/0000.cif'
    if cif.exists():assert hashlib.sha256(cif.read_bytes()).hexdigest()==r['result']['cif_sha256']
    status.update([r['result']['status']])
    d[key]=r|dict(solver_s=m['solver_s'])
assert len(d)==2016
print(len(d),status)
ends={l:read(raw/l/'done.json')['stamp'] for l in 'LR'}
sens=[]
for e in get('full-effects'):
    a,b,p,k=(e[q] for q in ('base','test','protocol','field'))
    x=[d[i,p,a][k] for i in range(84)]
    y=[d[i,p,b][k] for i in range(84)]
    X=fsum(x);Y=fsum(y)
    close(1-Y/X,e['effect']);close(X,e['base_sum']);close(Y,e['test_sum'])
    assert int(e['wins'])==sum(u>v for u,v in zip(x,y))
    def eff(ids):return 1-fsum(y[i] for i in ids)/fsum(x[i] for i in ids)
    lanes={l:eff([i for i in range(84) if d[i,p,a]['lane']==l]) for l in 'LR'}
    loo=[1-(Y-v)/(X-u) for u,v in zip(x,y)]
    simultaneous=[i for i in range(84) if max(d[i,p,t]['stamp']+d[i,p,t]['wall_s'] for t in (a,b))<=min(ends.values())]
    sens.append(dict(protocol=p,base=a,test=b,field=k,**lanes,drop1min=min(loo),drop1max=max(loo),n_both_lanes_active=len(simultaneous),both_active=eff(simultaneous),without86268=eff([i for i in range(84) if d[i,p,a]['id']!='JVASP-86268'])))
with (out/'sensitivity.csv').open('w',newline='') as f:
    t=csv.DictWriter(f,fieldnames=sens[0].keys());t.writeheader();t.writerows(sens)
for typ,pat,n in [('fixed','fixed-?/[012]_*.json',3024),('budget','cost-?/time_*.json',1008),('prior','prior/prior_*.json',1512)]:
    rows=[r for f in sorted(raw.glob(pat)) for r in read(f)]
    assert len(rows)==n
    z={(r['i'],r['arm']+('_'+r['protocol'] if typ=='budget' else ''),r['rep']):r for r in rows}
    assert len(z)==n
    for e in get(typ+'-effects'):
        k=e['field']
        ids=[i for i in range(84) if int(e['n'])==84 or d[i,'hard','B']['id']!='JVASP-12551']
        a,b=[fsum(median(z[i,e[j],rep][k] for rep in range(3)) for i in ids) for j in ('base','test')]
        close(a,e['base_sum']);close(b,e['test_sum']);close(1-b/a,e['effect'])
    print(typ,len(rows),'paired sums verified')
print('W47 receipt recount and effects PASS')
