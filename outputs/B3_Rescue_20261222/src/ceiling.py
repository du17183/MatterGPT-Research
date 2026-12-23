from pathlib import Path
import pandas as pd,numpy as np,os,hashlib,re,json
R,E,H,A,W46=[Path(os.environ[k]) for k in ('R','E','H','A','W46')]
rows=[]
patterns={'dep':r'stencil.share|incremental|局部重算|增量|变化传播','gram':r'\bgram\b|inner_p\s*=|sddmm|目标槽|格拉姆','prefix':r'prefix|suffix|前缀|后缀|尾段|断点|续算','arith':r'\bfma\b|fused.multiply|dgemm|累加器|加法树|内积链','solver':r'finite.difference|b3|梯度|扰动|有限差分|objective|cocycle','matrix':r'periodic_rep|[.]U@|cycle_cocycle_I|\barcs\b'}
pats={k:re.compile(v,re.I) for k,v in patterns.items()}
for root in [A,E,R/'outputs/B3_Special_20261218/src',H/'src']:
 for base,ds,fs in os.walk(root):
    ds[:]=[u for u in ds if u not in {'build','raw','env','runtime','node_modules','.git','__pycache__','vendor','data','site-packages','jobs','third_party','model_cache','runs','cache','__MACOSX','outputs','checkpoints'}]
    for name in fs:
        p=Path(base)/name
        if p.suffix.lower() not in ('.md','.py','.cpp','.h','.cc','.cu','.c','.hpp') or p.is_symlink() or p.stat().st_size>2500000:continue
        b=p.read_bytes();s=b.decode(errors='replace')
        tags={k:int(bool(v.search(s))) for k,v in pats.items()}
        rows.append(dict(path=str(p.relative_to(R)),sha=hashlib.sha256(b).hexdigest(),**tags))
ix=pd.DataFrame(rows);ix.to_csv('results/search.csv',index=False)
print('files',len(ix));z=ix[(ix.matrix==1)&((ix.prefix==1)|(ix.arith==1))];print('intersect',len(z));z.to_csv('results/screen.csv',index=False)
x=pd.read_csv(H/'raw/fixed.csv').query("panel=='W84' and arm=='K'").copy()
l=x.nodes-1;d=x.d;k=d-3*l;e=x.edges;g=x.terms
assert (k.isin([1,2,3])).all()
# d+1 physical rows including the base. Multiply-add counts, NOT elapsed time
x['old_arc']=3*e*e*(d+1)
x['new_arc']=3*e*e+3*e*l*(l+1)//2
x['dense_gram']=3*e*e*(d+1);x['slot_gram']=3*g*(d+1)
x['common']=9*e*(d+1)
x['naive']=x.old_arc+x.dense_gram+x.common
x['slot']=x.old_arc+x.slot_gram+x.common
x['path']=x.new_arc+x.slot_gram+x.common
x.to_csv('results/shape.csv',index=False)
out=[]
for tag,j in [('all',x),*x.groupby('band')]:
 dct={f:int(j[f]@j.fg) for f in ['naive','slot','path','common','new_arc','old_arc']}
 out.append(dict(band=tag,n=len(j),fg=j.fg.sum(),**dct,save_v_slot=1-dct['path']/dct['slot'],save_v_dense=1-dct['path']/dct['naive']))
print(pd.DataFrame(out).to_string(index=False));pd.DataFrame(out).to_csv('results/work.csv',index=False)
times=[]
for tag,f,a in [('W46_N','W46','A2'),('W47_T','W47','T'),('W47_B','W47','B'),('W47_Y','W47','Y'),('S12_T','new','T')]:
 for p,j in pd.read_csv(H/f'raw/{f}_raw.csv').query('arm==@a').groupby('protocol'):
    y=j.groupby('id')[['wall_s','solver_s']].median()
    total,t=y.sum()
    times.append(dict(source=tag,protocol=p,n=len(y),all_s=total,solver_s=t,share=t/total,needed_for_5pct=.05*total/t))
print(pd.DataFrame(times).round(4).to_string(index=False));pd.DataFrame(times).to_csv('results/time.csv',index=False)
gate=out[0]['save_v_slot']>=.30 and max(t['share'] for t in times if t['source'].endswith('_T'))>.05
Path('config/gate.json').write_text(json.dumps({'development':bool(gate),'against_slot':out[0]['save_v_slot']}))

