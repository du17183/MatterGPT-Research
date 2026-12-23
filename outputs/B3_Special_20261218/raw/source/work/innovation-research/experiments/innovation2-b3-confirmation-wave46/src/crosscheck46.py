"""Independent readback from receipts, timed trajectories vs scalar controls, analysis of robustness."""
from pathlib import Path
import numpy as np
import json,csv,hashlib,math,statistics as st
from collections import Counter
home=Path(__file__).resolve().parents[1]
raw=home/'raw'
stats=raw/'stats'
read=lambda p:json.loads(p.read_bytes())
summ=read(stats/'summary.json')
refs=read(raw/'serial/summary.json')
cases=read(home/'config/locked-inputs.json')
bound=read(raw/'serial/edges.json')
assert len(refs)==len(cases)==84
def write(name,data):
    with (stats/name).open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(data[0]))
        w.writeheader()
        w.writerows(data)
d={}
for lane in 'LR':
    leased=0
    for p in sorted((raw/lane).glob('*/receipt.json')):
        r=read(p)
        leased+=int(r['arm']=='A5')
        assert leased==r['leases'] and r['clean']
        assert r['status']=='UNIQUE_CIF' and r['core_s']==r['worker_s']+r['parent_s']
        v=r['stage2'][0]
        v['path']=p.parent
        v['cif']=(p.parent/'structures/0000.cif').read_bytes()
        for k in ('wall_s','core_s','worker_s','lane','id','arm','rep','protocol','i'):
            v[k]=r[k]
        d[r['protocol'],r['i'],r['arm'],r['rep']]=v
    assert leased==252
assert len(d)==2016 and all(b['same'] for b in bound)
for b in bound:
    assert b['fg']==b['cap']//(b['n']+1) and b['denied']==1 and b['physical']==b['fg']*(b['n']+1)
def same(u,v,k):return u[k]==v[k]
fields='states objective_sha x_end final_grad f_sha physical denied nit task warn fg'.split()
def solveeq(u,v):return all(same(u,v,k) for k in fields)
def equal_arrays(u,v):
    return all(u[k].dtype==v[k].dtype and u[k].shape==v[k].shape and u[k].tobytes()==v[k].tobytes() for k in ('objectives','x','g','f','x_end','g_end'))
detail=[];indiv=[];out={}
for pr in ['native','hard']:
    for i,r in enumerate(refs):
        assert r['id']==cases[i]['id']
        ref=r[pr]
        if pr=='hard':
            assert solveeq(ref,r['observed_hard']),(i,[k for k in fields if not same(ref,r['observed_hard'],k)])
        with np.load(raw/'serial'/r['id']/'native.npz') as arr:
            for a in ['A1','A2','A3','A5']:
                for j in range(3):
                    v=d[pr,i,a,j]
                    line=dict(protocol=pr,i=i,id=r['id'],arm=a,rep=j,**{k:int(same(v,ref,k)) for k in fields})
                    line.update(solver_match=int(solveeq(v,ref)),cif_vs_A1=int(v['cif']==d[pr,i,'A1',j]['cif']),raw_arrays='')
                    if pr=='native':
                        with np.load(v['path']/'trace0.npz') as test:line['raw_arrays']=int(equal_arrays(arr,test))
                    detail.append(line)
        m=lambda a,k:st.median(d[pr,i,a,j][k] for j in range(3))
        iv=dict(protocol=pr,i=i,id=r['id'],band=cases[i]['band'],formula=str(cases[i]['formula']),d=cases[i]['identity']['d'])
        for k in ['wall_s','core_s','solver_s']:
            for a in ('A1','A2','A3','A5'):iv[a+'_'+k]=m(a,k)
            iv[k+'_saved']=m('A1',k)-m('A5',k)
            iv[k+'_reduction']=1-m('A5',k)/m('A1',k)
        iv['wins']=sum(d[pr,i,'A5',j]['wall_s']<d[pr,i,'A1',j]['wall_s'] for j in range(3))
        iv['physical']=ref['physical'];iv['task']=ref['task'];iv['denied']=ref['denied']
        iv['A5_native_vs_hard_cif']=int(d['native',i,'A5',0]['cif']==d['hard',i,'A5',0]['cif'])
        indiv.append(iv)
    g=[t for t in indiv if t['protocol']==pr]
    s=out[pr]={}
    for a in ['A1','A2','A3','A5']:
        group=[z for z in detail if z['protocol']==pr and z['arm']==a]
        s[a]=dict(d01=sum(z['solver_match'] for z in group),arr=sum(z['raw_arrays'] or 0 for z in group) if pr=='native' else None,
                  cif_vs_workers=sum(z['cif_vs_A1'] for z in group),worker_bill=sum(v['worker_s'] for v in d.values() if v['protocol']==pr and v['arm']==a))
        for k in ('wall_s','core_s','solver_s'):
            t=math.fsum(v[a+'_'+k] for v in g)
            assert math.isclose(t,summ[pr]['arm'][a]['med_sum'][k],rel_tol=1e-12)
            if a!='A5':
                assert abs((1-math.fsum(v['A5_'+k] for v in g)/t)-summ[pr]['comparison'][a][k]['effect'])<1e-12
    s['wins']=dict(sorted(Counter(x['wins'] for x in g).items()))
    s['savings']={t:sum(x['wall_s_saved'] for x in g if x['band']==t) for t in 'SML'}
    s['same_both_protocols']=sum(x['A5_native_vs_hard_cif'] for x in g)
    s['hard_ids']=[x['id'] for x in g if x['denied']]
    s['worst'],s['best']=[(v['id'],v['wall_s_saved']) for v in (min(g,key=lambda x:x['wall_s_saved']),max(g,key=lambda x:x['wall_s_saved']))]
    print(pr,s)
write('d01-audit.csv',detail);write('by-case.csv',indiv)
(stats/'crosscheck.json').write_text(json.dumps(out,indent=2)+'\n')
assert all(out[p][a]['d01']==out[p][a]['cif_vs_workers']==252 and out['native'][a]['arr']==252 for p in out for a in ['A1','A3','A5'])
print('Paired sums, serial audit and strict boundary tests OK',len(bound))
