from pathlib import Path
import pandas as pd,numpy as np,os
r=Path("results");w=Path(os.environ['W47']);f=Path(os.environ['W46']);out=[]
for p in sorted((w/'raw').glob('fixed-?/*_*.npz')):
 i,a=p.stem.split('_')
 if a not in ['B','T','N','G','R','W','Y']: continue
 x=pd.read_csv(r/'W47_raw.csv') if not out else x
 id0=x[x.i==int(i)].iloc[0].id
 with np.load(p) as trial,np.load(f/'raw/serial'/id0/'native.npz') as ref:
  fn=ref['objectives'].reshape(trial['f'].shape)
  same=(fn.view('u8')==trial['f'].view('u8'));g=ref['g'].view('u8')==trial['g'].view('u8')
  out.append(dict(id=id0,arm=a,base=same[:,0].sum(),perturb_ok=same[:,1:].sum(),perturb_total=g.size,fg_ok=g.all(1).sum(),fg=len(g)))
z=pd.DataFrame(out);assert len(z)==84*7
print(z.groupby('arm').sum(numeric_only=True));z.to_csv(r/'W47_perturb.csv',index=False)
a=pd.read_csv(r/'W47_raw.csv');q=pd.read_csv(r/'quality.csv')
b=q[(q.source=='W47')&(q.protocol=='native')].pivot(index='id',columns='arm',values='joint')
print('actual gain loss B over R',b[b.B!=b.R][['B','R']])
m=pd.read_csv(r/'new_raw.csv')
print(m.groupby(['protocol','arm'])[['physical','fg','solver_s','solver_core_s','get_inner_p_target_core_s','relax_core_s']].sum().round(4).to_string())
