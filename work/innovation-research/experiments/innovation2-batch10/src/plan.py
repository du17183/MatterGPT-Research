from assess import *
from c2check import Graph
def choose():
 s=[screen(k) for k in (0,1)]
 assert all(len(x)==22 for x in s)
 rows={}
 for n in ['six','mle']+names:
  routed=cap=total=0
  for q in ('screen','screen2'):
   for j in range(8):
    ledger=read(A/q/n/f'proposal-ledger/{j:03d}.json')
    r=ledger['proposals'];keys={i:Graph.parse(t['slices']).quotient() for i,t in enumerate(r) if t['eligible']}
    unique=len(set(keys.values()));total+=unique;cap+=min(3,unique)
    routed+=len({keys[i] for i in ledger['selected'] if i in keys})
  loss=read(A/f'{n}-cuda.json')['nll'] if n!='six' else read(A/'mle-cuda.json')['base']
  rows[n]=dict(routed=routed,capacity=cap,eligible_keys=total,nll=loss,
   change=sum(x[n]['routed_changes'] for x in s),admit=any(x[n]['admit'] for x in s))
 save(A/'scores.json',rows)
 def rank(n):
  t=rows[n];return (t['admit'],t['routed'],t['capacity'],t['eligible_keys'],-t['nll'])
 promoted=[];diag=[]
 for group in [names[:6],names[6:10],names[10:15],names[15:]]:
  choices=[n for n in group if rows[n]['change']]
  if choices:
   n=max(choices,key=rank)
   (promoted if rows[n]['admit'] else diag).append(n)
 print('eligible',promoted,'diagnostic',diag,flush=True)
 return promoted,diag
def schedule(phase,arms):
 random.Random(1010137).shuffle(arms)
 panels=[(u,k) for k in range(1 if phase=='formal' else 2) for u in rosters() if u.startswith(phase+'-')]
 order=[]
 for j,(group,k) in enumerate(panels):
  i=j*max(1,len(arms)//len(panels))%len(arms)
  order.extend([group,n,k] for n in arms[i:]+arms[:i])
 return order
if __name__=='__main__':
 full,diagnostic=choose()
 controls=['fixed','rawsix','six','S2','mle']
 save(B/'config/selected.json',dict(full=full,diagnostic=diagnostic,controls=controls,order=schedule('dev',controls+full+diagnostic)))

