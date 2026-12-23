from pathlib import Path
import json,sys,torch
B=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(B/'src'))
import core
from backbone import Context
from c2check import c2
core.B=B/'correction'
from types import SimpleNamespace
torch.set_num_threads(1)
mods=[core.loadmod(x).Method() for x in ['I17','I18']]
rows=torch.load(B/'raw/inputs.pt',weights_only=True,map_location='cpu')['x']
dec={v:k for k,v in core.V.items()}
atoms=set(core.read(core.S)['elements'])
numbers=set(core.read(core.S)['indices'])
labels=set(core.read(core.S)['labels'])
checks=real=0
with torch.no_grad():
 for entries in rows.split(8):
  ids=torch.nn.functional.pad(entries,(1,0),value=core.N)
  captured=[]
  c=SimpleNamespace(ids=ids,full=True,h=torch.zeros(2,len(entries),ids.size(1),512))
  for a,j,r in zip(mods,[4,3],[mods[0].bank,mods[1].g]):
   handle=r.register_forward_pre_hook(lambda module,t:captured.append(t[0]))
   a.post(j,c);handle.remove()
  for k,t in enumerate(ids.tolist()):
   declarations=[];seen=set();ends=[];same=total=0
   for j,idx in enumerate(t):
    v=dec.get(idx)
    if v in atoms:declarations.append(v)
    if v in numbers and declarations:
     seen.add(v);ends.append(int(v))
     assert captured[0][k,j]==min(15,len(declarations)-len(seen))
     checks+=1
    if v in labels:
     same+=int(declarations[ends[-1]]==declarations[ends[-2]])
     total+=1
     assert captured[1][k,j]==4*same//total
     checks+=1
for q in ['screen','screen2']:
 for n in ['I17','I18']:
  for f in (core.B/'raw'/q/n/'proposal-ledger').glob('*.json'):
   a=core.read(f);old=core.read(B/'raw'/q/n/'proposal-ledger'/f.name)
   assert len(a['proposals'])==6 and len(a['selected'])==3
   for s,t in zip(a['proposals'],old['proposals']):
    assert s['tape_sha']==t['tape_sha']
    if s['status']=='EOS':assert c2(s['slices'],True)
    real+=1
assert real==192
old=core.read(B/'config/selected.json');new=core.read(core.B/'selected.json')
assert old['full']==new['full']
print(checks,real,old['full'],new['diagnostic'])
print([core.read(core.B/'raw/scores.json')[n] for n in ['I17','I18']])
