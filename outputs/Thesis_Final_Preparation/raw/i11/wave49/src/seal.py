from pathlib import Path
import sys,json
B=Path(__file__).resolve().parents[1];E=B.parent
sys.path[:0]=[str(E/'innovation2-cross-wave1/src'),str(E/'innovation2-graph-edit-wave41/src')]
import seal_live as s
from build_dataset import historic_exposure
s.ROOT=B;s.RNG=849202656
s.BLOCKS=tuple(a+'-'+b for a,m in [('base','abcdefghijklmnopqr')] for b in m)
old=s.exclusions
ex=set().union(*(v for k,v in historic_exposure().items() if B.name not in k))
for f in E.glob('innovation2-*-wave4[567]/config/candidate-order.json'):
 for group in s.read(f).values():
  ex.update(s.key(row['raw']) for row in group if isinstance(row,dict) and 'raw' in row)
for k in s.read(next(E.glob('*wave46/config/prior.json'))):ex.add(tuple(map(tuple,k)))
s.exclusions=lambda vocab: old(vocab)|ex
s.main()
import hashlib,random
config=B/'config'
manifest=s.read(config/'live-seal.json')

names=list(s.BLOCKS)
index={}; unique=set();cursor=0
for i in range(12):
 count=8 if i%2==0 else 16
 members=names[cursor:cursor+count//8];cursor+=len(members)
 g=f'n{count:02d}-'+chr(97+i//2)
 out=[]
 for m in members:
  out+=s.read(config/f'roster-{m}.json')
 for v in out:
  key=s.key(v['raw']);assert key not in unique and key not in ex
  unique.add(key)
 tape=s.RNG+45001+i*2017
 payload=json.dumps(out,indent=2)+chr(10)
 (config/f'roster-{g}.json').write_text(payload)
 index[g]=dict(profile='standard' if count==8 else 'large',count=count,workers=6,
   sha256=hashlib.sha256(payload.encode()).hexdigest(),checkpoint=9301,seeds=[tape,tape],sources=members,raw_token_count=sum(len(row['raw'].split()) for row in out))
assert len(unique)==144 and cursor==len(names)==18
manifest.update(assignment=manifest['rosters'],rosters=index,extra_exclusions=len(ex),new_compositions=len(unique))
(config/'live-seal.json').write_text(json.dumps(manifest,indent=2)+chr(10))
print([(g,r['seeds'][0],r['raw_token_count']) for g,r in index.items()])
