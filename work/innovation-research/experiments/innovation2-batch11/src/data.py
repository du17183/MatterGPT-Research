from pathlib import Path
import sys,json,hashlib,inspect,random,time
import torch
import torch.nn.functional as F
B=Path(__file__).resolve().parents[1]; E=B.parent; R=E.parent; REF=R.parents[1]/'slices-inverse-generation'
def read(p):return json.loads(Path(p).read_bytes())
def save(p,d):Path(p).write_text(json.dumps(d,indent=1,ensure_ascii=False,allow_nan=False)+'\n')
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
S=E/'innovation2-wave8/config/c2-snapshot.json'
V=read(S)['stoi']; itos={i:t for t,i in V.items()}
sys.path[:0]=[str(E/f'innovation2-wave{n}/src') for n in (8,3,2)]
from rosters import key
def model(dev):
 from grammar_snapshot import install
 install(R,REF,S,lambda _:False)
 import action_residual as a
 fn=inspect.getsource(a.model_env)
 assert fn.count('.cuda()')==1
 scope=dict(a.__dict__)
 exec(fn.replace('.cuda()',f'.to("{dev}")'),scope)
 return scope['model_env'](R,REF,9301)
def setup():
 from architecture_pilots import SYSTEMS
 torch.set_num_threads(5);torch.manual_seed(59001)
 m,hidden,g,M,P,_,_,hashes=model('cpu')
 print('model',hashes,flush=True)
 rows=read(E/'innovation2-graph-edit-wave41/data/train.json')
 random.Random(77031).shuffle(rows)
 seen=set();sel=[]
 blocked=set(read(E/'innovation2-batch10/raw/features.json')['ids'])|set(read(E/'innovation2-batch09/raw/features.json')['ids']);seen={key(r['slices']) for r in rows if r['group'] in blocked}
 for row in rows:
  w=row['slices'].split()
  if not 24<=len(w)<128 or key(row['slices']) in seen:continue
  seen.add(key(row['slices']));sel.append(row)
  if len(sel)==256:break
 assert len(sel)==256
 out=[];mask=M(g); a=time.perf_counter()
 with torch.no_grad():
  for k in range(0,len(sel),8):
   r=sel[k:k+8];xx=[];yy=[];roles=[]
   for t in r:
    state=P(g);w=t['slices'].split();v=[V[u] for u in w];f=next(j for j,u in enumerate(w) if u.isdecimal())
    xx.append([V['>']]+v+[V['<']]*(127-len(v)))
    yy.append([-100]*(f+1)+v[f+1:]+[V['<']]+[-100]*(127-len(v)))
    roles.append([0]*(f+1)+[1+(j-f)%3 for j in range(f+1,len(v)+1)]+[0]*(127-len(v)))
    for j,u in enumerate(w):
     state.append(u)
     if j>=f:assert (v[j+1] if j+1<len(w) else V['<']) in mask.allowed_ids(state,415-j)
   sym=F.one_hot(torch.tensor([SYSTEMS.index(z['phase']) for z in r]),7).float()
   prop=torch.tensor([[z['energy']] for z in r]);logits=m(torch.tensor(xx),prop=prop,sym=sym)[0];h=hidden.pop()
   assert h.shape==(8,128,512) and torch.allclose(F.linear(h,m.head.weight),logits,atol=1e-4)
   out.append((torch.tensor(xx),torch.tensor(yy),torch.tensor(roles),prop,sym,logits))
 ds={l:torch.cat([a[j] for a in out]) for j,l in enumerate(('x','y','role','prop','sym','base'))}
 torch.save(ds,B/'raw/inputs.pt')
 save(B/'raw/features.json',dict(hashes=hashes,seconds=time.perf_counter()-a,ids=[t['group'] for t in sel],params=sum(q.numel() for q in m.parameters()),sha=sha(B/'raw/inputs.pt'),train=192,val=64,valid_tokens=int((ds['y']>=0).sum())))
 print('ready',ds['x'].shape,time.perf_counter()-a)
if __name__=='__main__':setup()
