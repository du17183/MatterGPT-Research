from pathlib import Path
import sys,json
from collections import Counter
from zipfile import ZipFile
B=Path(__file__).resolve().parents[1];E=B.parent
sys.path[:0]=[str(E/'innovation2-cross-wave1/src'),str(E/'innovation2-graph-edit-wave41/src')]
import seal_live as s
from build_dataset import historic_exposure
v=s.read(E/'innovation2-wave8/config/c2-snapshot.json')['stoi']
ex=set().union(*historic_exposure().values())|s.exclusions(v)
for f in E.glob('innovation2-*-wave4[567]/config/candidate-order.json'):
 for group in s.read(f).values():
  ex.update(s.key(row['raw']) for row in group if isinstance(row,dict) and 'raw' in row)
for x in s.read(next(E.glob('*wave46/config/prior.json'))):ex.add(tuple(map(tuple,x)))
cap=Counter();intersect=Counter()
with ZipFile(s.Q01/'data/jarvis-dft-3d-2021.zip') as f, f.open('jdft_3d-8-18-2021.json') as g:records=json.load(g)
for t in records:
 el=t['atoms']['elements'];m=len(set(el))
 if m not in (2,3,4):continue
 e,g=t['formation_energy_peratom'],t['optb88vdw_bandgap']
 if not (2<=len(el)<=32 and set(el)<=v.keys() and isinstance(e,(float,int)) and -3.5<e<.25 and isinstance(g,(float,int)) and 0<=g<=6):continue
 k=s.key(' '.join(el))
 if k in ex:intersect[m]+=1
 else:cap[m]+=1;ex.add(k)
print('remaining pre-encoding independent upper bound',cap)
(B/'raw/source_cap.json').write_text(json.dumps(dict(candidates=cap,reused_or_duplicate=intersect,n=len(records)),indent=2))

