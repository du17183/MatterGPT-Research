from c2_replay import *
from inference.scheduler_interface import draw,p16
import shutil
t=T/'raw/P116/data/test'
req={v['request_id']:stream(v) for v in read(T/'raw/P116/manifests/test_requests.json')}
old={v['record_id']:v for v in read(t/'generated.json')}
stat=[]
for arm in ['C0','C2']:
 for seed in [9301,9302,9303]:
  f=U/'data/test'/('%s_%s_0000.npz'%(seed,arm))
  shutil.copy(f,t/f.name)
  tr=np.load(f);xs,js,z,chosen=[tr[v] for v in ['request','position','logits','chosen']]
  legal=np.ones(z.shape,bool);prefix={};m=Masks(g)
  for k,(x,j,i) in enumerate(zip(xs,js,chosen)):
   a=old[arm+':'+x]
   assert a['token_ids'][j]==i
   if arm=='C2':
    if x not in prefix:
     s=Prefix(g)
     for w in a['prompt']:s.append(g.itos[w])
     prefix[x]=(s,len(a['prompt']))
    s,pos=prefix[x];assert pos==j
    legal[k]=False;legal[k,list(m.allowed_ids(s,415-j)) or [g.stoi['<']]]=True
    s.append(g.itos[i]);prefix[x]=(s,j+1)
  val=torch.from_numpy(z)/.9
  q=torch.softmax(p16.p15.filtered(val.masked_fill(~torch.from_numpy(legal),-torch.inf),50,.9),-1)
  uu=torch.tensor([req[x][j] for x,j in zip(xs,js)],dtype=torch.float64)
  got=draw(q,uu).numpy()
  stat.append(dict(arm=arm,seed=seed,requests=len(set(xs)),positions=len(js),chosen_equal=int((got==chosen).sum()),archived_tokens=int(len(js)),sha256=sha(f)))
  print(stat[-1])
emit(T/'results/historical_logits_replay.csv',stat)
