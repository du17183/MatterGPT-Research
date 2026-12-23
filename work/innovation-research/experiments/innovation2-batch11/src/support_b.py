"""Counterfactual-free replay of frozen 9301 on the recorded dev-A proposals. No generation or reconstruction."""
from backbone import *
from assess import names
from architecture_pilots import SYSTEMS
import numpy as np,csv,hashlib,statistics as st
from collections import Counter,defaultdict
A=B/'raw'
def rows(p):return list(csv.DictReader(p.open()))
def dump(p,l):
 with p.open('w') as f:
  w=csv.DictWriter(f,fieldnames=l[0]);w.writeheader();w.writerows(l)
def cohort(p,r):
 p=p['proposals'];w=[q['slices'].split() for q in p]
 v=torch.full((6,max(map(len,w))+1),V['<'],dtype=torch.long)
 v[:,0]=V['>']
 for j,t in enumerate(w):v[j,1:len(t)+1]=torch.tensor([V[tk] for tk in t])
 prop=torch.tensor([[r['property']]]*6,dtype=torch.float)
 sym=F.one_hot(torch.tensor([SYSTEMS.index(r['phase'])]*6),7).float()
 return p,w,v,prop,sym
@torch.inference_mode()
def main():
 torch.set_num_threads(4)
 m,h,g,M,P,_,draw,hashes=model('cpu')
 assert hashes==read(A/'features.json')['hashes']
 mask=M(g)
 data=defaultdict(list)
 for k in range(6,12):
  for t in (0,1):
   for i in range(8):data[k,t,i]=[]
 stats=[];details=[];curve=[]
 for (k,t,i),rec in data.items():

  d=E/f'innovation2-batch{k:02d}'
  r=read(d/'config/roster-dev-b.json')[i]
  ledger=read(d/'raw'/f'live-dev-b-{t}-six-generate'/'six/proposal-ledger'/f'{i:03d}.json')
  p,words,x,prop,sym=cohort(ledger,r)
  tape=np.random.default_rng(p[0]['sampling_seed']).random((6,416))
  assert x.size(1)<=416
  x=x[:,:415]
  logits=m(x,prop=prop,sym=sym)[0];h.clear()
  vals=[]
  for j,w in enumerate(words):
   assert hashlib.sha256(tape[j].astype('<f8').tobytes()).hexdigest()==p[j]['tape_sha']
   first=next(q for q,u in enumerate(w) if u.isdecimal())+1
   state=P(g);end=len(w)+int(p[j]['status']=='EOS')
   allowed=torch.zeros(end-first,len(V),dtype=torch.bool)
   observed=[]
   for u in range(end):
    if u>=first:
     obs=V[w[u]] if u<len(w) else V['<']
     support=sorted(mask.allowed_ids(state,415-u))
     assert obs in support,(k,t,i,j,u,obs)
     allowed[u-first,support]=True;observed.append(obs)
    if u<len(w):state.append(w[u])
   if not observed:continue
   q=(logits[j,first:end]/.9).masked_fill(~allowed,-torch.inf)
   a,z=q.sort(-1,descending=True);tail=a.softmax(-1).cumsum(-1)>.9
   flags=F.pad(tail[:,:-1],(1,0),value=False)
   assert allowed.sum(-1).max()<=50
   after=q.masked_fill(flags.scatter(1,z,flags),-torch.inf).softmax(-1)
   draws=draw(after,torch.tensor(tape[j,first:end].copy(),dtype=torch.float64))
   dif=(draws.reshape(-1)!=torch.tensor(observed));n=(after>0).sum(-1);b=allowed.sum(-1)
   row=dict(batch=k,k=t,i=i,id=r['structure_group'],slot=j,status=p[j]['status'],positions=len(observed),mismatch=int(dif.sum()),legal_multi=int((b>1).sum()),active_multi=int((n>1).sum()),early_multi=int((n[:12]>1).sum()),min_peak=float(q.softmax(-1).amax(-1).min()))
   vals.append(row);details.append(row)
   curve.append([row['id'],k,t,i,j,b.tolist(),n.tolist(),q.softmax(-1).amax(-1).tolist()])
  assert len(vals)==6
  sm=lambda f:sum(x[f] for x in vals)
  stats.append(dict(batch=k,k=t,i=i,id=r['structure_group'],replayed=sm('positions'),mismatch=sm('mismatch'),legal_multi=sm('legal_multi'),multi=sm('active_multi'),early=sm('early_multi'),terminal=all(x['status']=='EOS' for x in vals)))
 dump(A/'support_draws_B.csv',details);dump(A/'support_pools_B.csv',stats)
 save(A/'support_curves_B.json',curve)
 print(len(details),sum(q['positions'] for q in details),sum(q['mismatch'] for q in details))
if __name__=='__main__':main()
