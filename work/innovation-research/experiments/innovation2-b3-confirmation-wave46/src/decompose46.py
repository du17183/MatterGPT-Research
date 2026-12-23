"""Post hoc additive accounting at measured median-wall requests. Does not change W46 tests."""
import json,csv,math
from pathlib import Path
import numpy as np
root=Path(__file__).resolve().parents[1]/'raw/stats'
rows=list(csv.DictReader((root/'requests.csv').open()))
known=json.loads((root/'summary.json').read_bytes())
rng=np.random.default_rng(460509)
b=np.column_stack([rng.integers(j,j+28,size=(50000,28),dtype=np.int32) for j in [0,28,56]])
fields=['wall_s','solver_s','gfn_s','relax_s','other_s']
def one(v):
    w,t,g,r=[float(v[k]) for k in fields[:-1]]
    assert w>=t+g+r
    return np.array([w,t,g,r,w-t-g-r])
def ci(v):return [float(x) for x in np.quantile(v,[.025,.975])]
out={};points={};bs={};dif={};samples=[]
for p in ['native','hard']:
    z=out[p]={}
    for a in ('A1','A5'):
        data=[]
        for i in range(84):
            rs=[r for r in rows if r['protocol']==p and r['arm']==a and int(r['i'])==i]
            assert len(rs)==3
            r=sorted(rs,key=lambda x:float(x['wall_s']))[1]
            y=one(r)
            samples.append({k:r[k] for k in ['protocol','arm','i','id','rep','record']}|dict(zip(fields,y)))
            data.append(y)
        u=points[p,a]=np.array(data)
        assert math.isclose(sum(u[:,0]),known[p]['arm'][a]['med_sum']['wall_s'],rel_tol=1e-12)
        z[a]=dict(zip(fields,u.sum(0)))
    x=points[p,'A1'];y=points[p,'A5']
    dif[p]=q=x-y
    z['delta']=dict(zip(fields,q.sum(0)))
    z['gap_to_5s']=sum(y[:,0])-.95*sum(x[:,0])
    z['intervals_s']={k:ci(q[:,j][b].sum(1)) for j,k in enumerate(fields)}
    z['solver_delta_over_baseline_wall']=q[:,1].sum()/sum(x[:,0])
    z['solver_share']=sum(x[:,1])/sum(x[:,0])
    z['gfn_share']=sum(x[:,2])/sum(x[:,0])
    z['non_solver_delta']=q[:,0].sum()-q[:,1].sum()
    z['non_solver_ci']=ci((q[:,0]-q[:,1])[b].sum(1))
    z['outliers']=[dict(id=samples[-84+i]['id'],delta=dict(zip(fields,q[i]))) for i in np.argsort(q[:,0])[:4]]
    loo=1-(sum(y[:,0])-y[:,0])/(sum(x[:,0])-x[:,0])
    z['loo_above_5']=[samples[-84+i]['id'] for i in np.flatnonzero(loo>=.05)]
    bs[p]=q[:,0][b].sum(1)/x[:,0][b].sum(1)
    assert np.allclose(ci(bs[p]),[known[p]['comparison']['A1']['wall_s'][k] for k in ('lo','hi')])
    print(p,{k:v for k,v in z.items() if k!='loo_above_5'})
    print('loo above',len(z['loo_above_5']),z['loo_above_5'][:1])
out['native_minus_hard']=dict(delta_effect=known['native']['comparison']['A1']['wall_s']['effect']-known['hard']['comparison']['A1']['wall_s']['effect'],ci95=ci(bs['native']-bs['hard']),delta_s=dict(zip(fields,(dif['native']-dif['hard']).sum(0))))
print(out['native_minus_hard'])
with (root/'at-median-wall.csv').open('w',newline='') as f:
    w=csv.DictWriter(f,fieldnames=list(samples[0]));w.writeheader();w.writerows(samples)
(root/'decomposition.json').write_text(json.dumps(out,indent=2)+'\n')
