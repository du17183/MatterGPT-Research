"""After a batch, count unexposed source formulae, prior to SLICES eligibility, without storing future identities."""
from pathlib import Path
import json,sys
from collections import Counter
from zipfile import ZipFile
B=Path(__file__).resolve().parents[1];E=B.parent
sys.path[:0]=[str(E/'innovation2-cross-wave1/src'),str(E/'innovation2-graph-edit-wave41/src')]
import seal_live as s
from build_dataset import historic_exposure
s.ROOT=B/'history'
vocab=s.read(E/'innovation2-wave8/config/c2-snapshot.json')['stoi']
seen=s.exclusions(vocab)
seen.update(set().union(*historic_exposure().values()))
for f in E.glob('innovation2-*-wave4[567]/config/candidate-order.json'):
 for group in s.read(f).values():seen.update(s.key(row['raw']) for row in group if isinstance(row,dict) and 'raw' in row)
for k in s.read(next(E.glob('*wave46/config/prior.json'))):seen.add(tuple(map(tuple,k)))
with ZipFile(s.Q01/'data/jarvis-dft-3d-2021.zip') as c, c.open('jdft_3d-8-18-2021.json') as z:rows=json.load(z)
rem=set()
for r in rows:
 x=r['atoms']['elements'];gap=r['optb88vdw_bandgap'];e=r['formation_energy_peratom']
 if len(set(x)) not in (2,3,4) or not 2<=len(x)<=32 or not set(x)<=vocab.keys():continue
 if not isinstance(gap,(float,int)) or not 0<=gap<=6 or not isinstance(e,(float,int)) or not -3.5<e<.25:continue
 key=s.key(' '.join(x))
 if key not in seen:rem.add(key)
cnt=Counter(len(u) for u in rem)
result=dict(source_rows=len(rows),excluded=len(seen),pre_encoding_upper=dict(cnt),required=dict((k,10*v) for k,v in s.SPLIT.items()))
(B/'raw/capacity.json').write_text(json.dumps(result,indent=1))
print(result)
