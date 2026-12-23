"""Check supplemental hard P96 against independently measured boundary results."""
from runtime44 import *
from reference65 import matcher,pair
from pymatgen.core import Structure
import csv,collections
out=RAW/'summary';ms=matcher()
plan=read(CFG/'strict-p96.json')
assert sha((HOME/'src/strict_p96.py').read_bytes())==plan['source']
arms=['A1','A2','A3','A5']
p={}
for f in sorted((RAW/'strict-p96').glob('*/receipt.json')):
    r=read(f);i,a=r['index'],r['arm'];m=r['stage2'][0];c=f.parent/'structures/0000.cif'
    assert plan['order'][r['ordinal']]==dict(index=i,arm=a)
    assert sha(c.read_bytes())==r['result']['cif_sha256']
    assert 0<m['rows']<=15000
    if a!='A2':
        q=read(RAW/'budget'/r['id']/'15000/summary.json')['rows'][a]
        assert all(m[k]==q[k] for k in ('trace','values','rows','denied','x','nit','task','nfev','fg')),(i,a,q,m)
    p[i,a]=r,m,c
assert len(p)==192
rows=[]
for (i,a),(r,m,c) in p.items():
    b,x,bc=p[i,'A1']
    assert b['id']==r['id']
    same,asym=pair(ms,Structure.from_file(bc),Structure.from_file(c))
    native=next((RAW/'paired').glob('*_'+a+'_'+r['id']+'/structures/0000.cif'))
    row=dict(id=r['id'],index=i,arm=a,band=r['band'],ordinal=r['ordinal'],status=r['result']['status'],
            wall_s=r['wall_s'],core_s=r['core_s'],solver_s=m['solver_s'],physical=m['rows'],denied=m['denied'],
            nfev=m['nfev'],fg=m['fg'],nit=m['nit'],task=m['task'],trace=int(m['trace']==x['trace']),
            values=int(m['values']==x['values']),endpoint=int(m['x']==x['x']),cif=int(c.read_bytes()==bc.read_bytes()),
            match=int(same),asym=int(asym),vs_native_cif=int(c.read_bytes()==native.read_bytes()))
    rows.append(row)
with (out/'strict-p96.csv').open('w') as f:
    w=csv.DictWriter(f,fieldnames=rows[0]);w.writeheader();w.writerows(rows)
rng=np.random.default_rng(450513)
ix=np.column_stack([rng.integers(j,j+16,(20000,16)) for j in [0,16,32]])
results={}
for a in arms:
    g=[v for v in rows if v['arm']==a]
    results[a]={k:sum(r[k] for r in g) for k in ['wall_s','core_s','solver_s','trace','values','endpoint','cif','match','vs_native_cif','physical','fg','denied']}
    results[a]['status']=dict(collections.Counter(r['status'] for r in g))
    results[a]['denials']=[r['id'] for r in g if r['denied']]
    results[a]['mismatch']=[r['id'] for r in g if not r['match']]
    x,y=[np.array([p[j,arm][0]['wall_s'] for j in range(48)]) for arm in [a,'A5']]
    results[a].update(reduction=1-y.sum()/x.sum(),ci=np.quantile(1-y[ix].sum(1)/x[ix].sum(1),[.025,.975]),wins=int((y<x).sum()))
save(out/'strict-p96.json',results)
print(results)
