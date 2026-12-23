from pathlib import Path
import os,shutil,csv,json,hashlib
from pymatgen.core import Structure
from reference65 import matcher,pair,THRESHOLD
from collections import Counter
t=Path(os.environ['T'])
u=Path(os.environ['U'])
def get(n):return {r['record_id']:r['geometry'] for r in json.loads(Path(n).read_text())}
a,b=[get(p/'evaluation/work/endpoint_records.json') for p in [Path('raw/P116/data/test'),Path('raw/test')]]
def read(g,hist):
 p=Path(g['structure_json'])
 if hist:p=u/str(p).split('/'+u.name+'/')[-1]
 data=p.read_bytes();assert hashlib.sha256(data).hexdigest()==g['structure_sha256']
 if hist:
  z=t/'raw/P116/paired_structures'/g['structure_sha256'];z.parent.mkdir(exist_ok=True);z.write_bytes(data)
 return Structure.from_dict(json.loads(data))
m=matcher()
print(THRESHOLD)
p=t/'Thesis_04_C2_Reproduction.csv';x=list(csv.DictReader(p.open()))
for r in x:
 i=r['record_id'];g,h=a[i],b[i]
 both=g['valid'] and h['valid']
 r['both_cif']=both;r['cif_equal']=(g['cif_sha256']==h['cif_sha256']) if both else ''
 r['pair_match']=r['one_direction']=''
 if both:r['pair_match'],r['one_direction']=map(bool,pair(m,read(g,True),read(h,False)))
print(Counter((i['policy'],i['both_cif'],i['pair_match'],i['one_direction']) for i in x))
with p.open('w') as o:
 w=csv.DictWriter(o,fieldnames=x[0].keys());w.writeheader();w.writerows(x)
