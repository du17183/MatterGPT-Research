from base import *
sys.path.insert(0,str(G/'src'))
from extension import allmp
from intake import source
def finite(x):
 return isinstance(x,(int,float))and math.isfinite(x)
def get(d):
 p=rows(G/'raw'/f'roster_{d}.csv');needed={x['id']:x for x in p};idx={};old={v['id']:float(v['gap']) for v in rows(G/'raw'/f'gap_{d}.csv')}
 conv={}
 for line in (G/'raw'/('records.jsonl'if d=='J'else'records_x.jsonl')).open():
  rec=json.loads(line)
  if rec['domain']==d:conv[rec['id']]=rec
 for x in (source() if d=='J' else allmp()):
  t=x['jid' if d=='J'else'id']
  if t not in needed:continue
  v=needed[t]; a=x['atoms']
  assert chem(a['elements'])==(v['formula'],v['el'])
  assert fixhash(a)==conv[t]['digest'] and conv[t]['text']==v['text']
  if d=='J':
   g=x['optb88vdw_bandgap'];en=x['formation_energy_peratom'];en0=x['optb88vdw_total_energy']
   assert x['func']=='OptB88vdW'
   h=x['encut'];k=x['kpoint_length_unit']
  else:
   assert x['id']==x['material_id'] and x['is_compatible'] and x['is_hubbard'] is False and not any(float(i) for i in (x.get('hubbards')or{}).values())
   g=x['band_gap'];en=x['formation_energy_per_atom'];en0=x['energy_per_atom'];h=k=None
  assert g==old[t] and t not in idx
  idx[t]=dict(id=t,formula=v['formula'],el=v['el'],phase=v['phase'],formation=en,total_per_atom=en0,gap=g,cut=h,klen=k,atoms_sha=conv[t]['digest'])
 assert set(idx)==set(needed)
 save(A/f'catalog_{d}.json',idx)
 out=[]
 for v in rows(G/'raw'/f'pairs_{d}.csv'):
  x=idx[v['a']];y=idx[v['b']]
  assert v['outcome']=='different' and x['formula']==y['formula']==v['formula']
  if not all(finite(z[k])for z in [x,y]for k in ('formation','gap','total_per_atom')):continue
  de=x['formation']-y['formation'];dg=x['gap']-y['gap'];r=abs(de-(x['total_per_atom']-y['total_per_atom']))
  cut=all(finite(x[k])and x[k]>0 and x[k]==y[k]for k in ['cut','klen'])
  out.append(dict(**v,dE=de,dG=dg,ref_residual=r,ref_ok=int(r<=1e-4),same_settings=int(cut),strict=int(d=='J' and cut and r<=1e-4)))
 put(A/f'pairs_{d}.csv',out)
 print(d,len(p),len(out),Counter((v['same_settings'],v['ref_ok']) for v in out),np.quantile([v['ref_residual']for v in out],[0,.5,.9,1]),flush=True)
for d in ['J','X']:get(d)
