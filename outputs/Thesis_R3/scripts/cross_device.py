import os,json,csv,hashlib,numpy as np
from pathlib import Path as P
from collections import Counter
from pymatgen.core import Structure
from pymatgen.symmetry.analyzer import SpacegroupAnalyzer
from reference65 import matcher,THRESHOLD,pair
from pymatgen.analysis.structure_matcher import StructureMatcher
from concurrent.futures import ProcessPoolExecutor
T=P(os.environ['T'])
def read(f):return json.loads(P(f).read_bytes())
def rows(k):return list(csv.DictReader(open(T/k)))
def write(n,a):
 with open(n,'w',encoding='utf-8-sig') as f:
  w=csv.DictWriter(f,a[0].keys());w.writeheader();w.writerows(a)
diag={r['id']:r for r in rows('results/paired_diagnostics.csv')}
raw={r['record_id']:r['geometry'] for r in read(T/'raw/test/evaluation/work/endpoint_records.json')}
def audit(r):
 i=r['record_id'];z=diag[i];d=dict(id=i,target=r['target'],policy=r['policy'],same_graph=(z['old_graph']==z['new_graph']!=''),same_input=z['new_input_sha']==z['old_input_sha'],same_cif=r['cif_equal'])
 a,b=[T/'raw/P116/paired_structures'/r['old_structure'],P(raw[i]['structure_json'])]
 for p,q in zip([a,b],['old','new']):assert hashlib.sha256(p.read_bytes()).hexdigest()==r[q+'_structure']
 a,b=[Structure.from_dict(read(s)) for s in [a,b]]
 m=matcher()
 observed,asym=pair(m,a,b);assert observed==(r['pair_match']=='True') and not asym
 d.update(fit=observed,same_comp=a.composition==b.composition,abs_vol_change_pct=abs(b.volume/a.volume-1)*100)
 for x,q in [(a,'old'),(b,'new')]:
  p=T/'raw/P116/paired_diagnostics'/(z['old_key']+'.json') if q=='old' else P(raw[i]['source_path'])
  data=read(p)['diagnostics']['L_BFGS_B']
  try:sg=SpacegroupAnalyzer(x,symprec=.01).get_space_group_number()
  except Exception:sg='UNKNOWN'
  for k,v in dict(sites=len(x),formula=x.composition.formula,abc_angles=' '.join('%.6f'%j for j in x.lattice.parameters),vol_A3=x.volume,sg_001=sg,primitive_size=len(x.get_primitive_structure(tolerance=.25)),nit=z[q+'_nit'],calls=z[q+'_calls'],stop=data.get('task'),relaxed=z[q+'_converged'],objective=data.get('f','UNKNOWN')).items():d[q+'_'+k]=v
 d['changed_calls']=d['new_calls']!=d['old_calls']
 d['changed_nit']=d['new_nit']!=d['old_nit']
 d['changed_sg']=d['old_sg_001']!=d['new_sg_001']
 d['site_order_equal']=a.species==b.species
 d['raw_wrap_frac_rms']=float(np.sqrt(np.mean(np.sum(((a.frac_coords-b.frac_coords+.5)%1-.5)**2,axis=1)))) if d['site_order_equal'] else 'UNKNOWN'
 def stage(x,y):
  u,v,fu,sc=m._preprocess(*m._process_species([x,y]))
  if len(u)!=len(v):return 'primitive_size'
  if len(u)<len(v):u,v,sc=v,u,not sc
  if next(iter(m._get_supercells(u,v,fu,sc)),None) is None:return 'lattice'
  return 'sites'
 d['forward']='match' if observed else stage(a,b);d['reverse']='match' if observed else stage(b,a)
 for name,opts in [('position',dict(stol=.4)),('lattice',dict(ltol=.3,angle_tol=8)),('combined',dict(ltol=.3,angle_tol=8,stol=.4)),('no_primitive',dict(primitive_cell=False))]:
  d[name]=bool(pair(StructureMatcher(**(THRESHOLD|opts)),a,b)[0]) if not observed else 'NA'
 d['descriptor']='matched' if observed else 'B/no_primitive' if d['no_primitive'] else 'C/tolerance' if d['combined'] else 'E/residual'
 d['cause']='F/first numerical divergence unknown'
 return d
r=rows('Thesis_04_C2_Reproduction.csv')
with ProcessPoolExecutor(5) as pool:allrows=list(pool.map(audit,[x for x in r if x['both_cif']=='True']))
bad=[x for x in allrows if not x['fit']]
assert len(allrows)==391 and len(bad)==93
write('results/Cross_391.csv',allrows);write('05_Mismatch_93_Analysis.csv',bad)
write('results/Two_changes.csv',[diag[x['record_id']] for x in r if x['old_valid']!=x['new_valid']])
for q in [bad,[x for x in allrows if x['fit']]]:
 print(len(q),np.percentile([x['abs_vol_change_pct'] for x in q],[25,50,75]),Counter((x['forward'],x['reverse']) for x in q))
 for k in ['same_comp','same_graph','changed_sg','changed_calls','changed_nit','position','lattice','combined','no_primitive','descriptor','site_order_equal']:print(k,Counter(x[k] for x in q))

