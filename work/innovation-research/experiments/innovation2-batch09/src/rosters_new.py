from pathlib import Path
import sys,json
B=Path(__file__).resolve().parents[1];E=B.parent
sys.path[:0]=[str(E/'innovation2-cross-wave1/src'),str(E/'innovation2-graph-edit-wave41/src')]
import seal_live as s
from build_dataset import historic_exposure
s.ROOT=B;s.RNG=580721991+int(B.name[-2:])*133017
s.BLOCKS=tuple(a+'-'+b for a,m in [('dev','ab'),('confirm','ab'),('formal','abcdef')] for b in m)
old=s.exclusions
ex=set().union(*(v for k,v in historic_exposure().items() if B.name not in k))
for f in E.glob('innovation2-*-wave4[567]/config/candidate-order.json'):
 for group in s.read(f).values():
  ex.update(s.key(row['raw']) for row in group if isinstance(row,dict) and 'raw' in row)
for k in s.read(next(E.glob('*wave46/config/prior.json'))):ex.add(tuple(map(tuple,k)))
s.exclusions=lambda vocab: old(vocab)|ex
s.main()
p=B/'config/live-seal.json';data=s.read(p)
for i,r in enumerate(data['rosters'].values()):
 r.update(checkpoint=9301,seeds=[s.RNG+31029+917*i,s.RNG+51203+917*i]);r.pop('seed')
data.update(extra_exclusions=len(ex))
p.write_text(json.dumps(data,indent=2)+'\n')
