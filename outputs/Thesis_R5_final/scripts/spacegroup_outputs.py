"""Post hoc geometry-only analysis of archived CIF files. Never used for scoring or selection."""
from pathlib import Path as P
from pymatgen.core import Structure
from pymatgen.symmetry.analyzer import SpacegroupAnalyzer as SA
from concurrent.futures import ProcessPoolExecutor
import os,csv,hashlib,json,collections
U=P(os.environ['U'])
targets={i['id']:i for i in csv.DictReader(open('evidence/prompt_targets.csv'))}
def analyze(x):
 t=targets[x['target_id']];file=U/x['cif'].split(U.name+'/')[-1]
 assert file.resolve().is_relative_to(U.resolve())
 assert hashlib.sha256(file.read_bytes()).hexdigest()==x['cif_sha'],x['id']
 r=dict(record=x['id'],target=t['id'],arm=x['policy'],input_sg=t['sg'],input_system=t['system'],sha=x['cif_sha'])
 try:
  s=Structure.from_file(file)
  for v,k in [(.01,'001'),(.1,'010')]:
   obj=SA(s,symprec=v);r['group_'+k]=obj.get_space_group_number();r['system_'+k]=obj.get_crystal_system()
 except Exception as e:r['error']=type(e).__name__
 return r
if __name__=='__main__':
 xs=[r for pool in json.loads((U/'data/test/pools.json').read_text()) for r in pool['rows'] if r['valid']]
 with ProcessPoolExecutor(max_workers=4)as pool: rows=list(pool.map(analyze,xs,chunksize=20))
 with open('evidence/output_sg.csv','w')as h:
  w=csv.DictWriter(h,fieldnames=list(rows[0])+['error'] if 'error'not in rows[0]else list(rows[0]));w.writeheader();w.writerows(rows)
 for k in ['C0','C2']:
  a=[r for r in rows if r['arm']==k]
  print(k,len(a),'errors',sum('error'in r for r in a))
  for s in ['001','010']:
   print(s,'sg match',sum(r.get('group_'+s)==int(r['input_sg'])for r in a),'system match',sum(r.get('system_'+s)==r['input_system'] for r in a),'P1',sum(r.get('group_'+s)==1 for r in a))
 for a in rows:
  if a['record'].endswith('1009429238705466993-agm001000085-0'):print('historical',a)
 s=Structure.from_file('figure_data/example.cif')
 print('migrated ScGePt',[(h,SA(s,h).get_space_group_number()) for h in (.01,.1)])
