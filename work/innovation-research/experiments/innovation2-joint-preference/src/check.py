"""Independent reconstruction of decisions from archived predictions and endpoints only."""
from base import *
from fractions import Fraction
from importlib.metadata import version
from platform import python_version
p=read(A/'pre.json');y=read(A/'outcomes.json');r=read(A/'route.json')
act=rows(R/'all_576.csv');pred=dict(np.load(R/'predictions.npz'))
choices=rows(R/'choices.csv')
out=[];data=[];pieces=[]
for s in sorted(pred):
 h=[x for x in choices if x['method']==s]
 counts=Counter();dist={0:Fraction(1)}
 arr=[]
 for i,b in enumerate(h):
  q=p[i];lab=y[q['name']];t=q['target'];old=lab['a5'];o=lab['comb'][old]
  assert t==b['target']==act[9*i]['target'] and old==r[i]['a5']
  alts={sub(a)for a in combinations(range(6),3)if len(set(a)&set(map(int,old)))==2}
  moves=[z for z in act if z['target']==t]
  assert alts=={z['subset']for z in moves}and len(moves)==9
  valid=[(a['subset'],pred[s][i,j])for j,a in enumerate(moves)if a['allowed']=='True']
  allowed=sorted(valid,key=lambda v:(-v[1],v[0]))
  chosen=old
  if allowed and (allowed[0][1]>1e-12 or s=='nextDiversity'):chosen=allowed[0][0]
  assert b['delivered']==chosen
  m=lab['comb'][chosen]
  change=np.subtract(m['y'],o['y'])
  arr.append(m['y']+[m['s']])
  if chosen==old:continue
  counts['swaps']+=1
  if change[5]>0:counts['wins']+=1
  elif change[5]<0:counts['lost_joint']+=int(-change[5])
  if np.any(change<0):counts['harm']+=1
  if not np.any(change):counts['flat']+=1
  cnt=Counter(lab['comb'][x]['y'][5]-o['y'][5]for x,v in valid)
  x=defaultdict(Fraction)
  for v,f in dist.items():
   for dw,c in cnt.items():x[v+dw]+=f*Fraction(c,len(valid))
  dist=dict(x)
  if s in ('catalog','jointSwap','jointPoint') and np.any(change):
   for slot in sorted(set(map(int,old+chosen))):
    rr=lab['proxy'][slot]
    pieces.append(dict(method=s,target=t,before=old,after=chosen,slot=slot,action=('kept'if str(slot)in old else 'added')if str(slot)in chosen else 'removed',target_ef=q['ef'],target_gap=q['gap'],**rr))
 total=np.sum(arr,axis=0);row,=[z for z in rows(R/'comparison.csv')if z['method']==s]
 assert all(abs(float(row[k])-n)<1e-6 for k,n in zip(metric+['service_s'],total))
 assert all(counts[k]==int(row[k])for k in ('swaps','wins','lost_joint','harm','flat'))
 assert sum(dist.values())==1
 net=int(total[5]-104)
 out.append(dict(method=s,observed=net,random_mean=float(sum(v*f for v,f in dist.items())),random_ge_observed=float(sum(f for v,f in dist.items()if v>=net)),random_ge_six=float(sum(f for v,f in dist.items()if v>=6))))
 data.extend(dict(method=s,n=v,probability=float(f))for v,f in sorted(dist.items()))
put(R/'fixed_targets_random.csv',out);put(R/'random_pmf.csv',data);put(R/'changed_slots.csv',pieces)
checks={}
for f,ix in read(R/'splits.json').items():
 def exposed(keys,subset):return {x[k]for x in p if x['name']in ix[subset]for k in keys}
 for v in ('target','el'):
  assert not exposed([v],'train')&exposed([v],'test')
 checks[f]=[len(exposed(['target'],side))for side in ('train','test')]
assert all(len(v['comb'])==20 and len(v['proxy'])==6 for v in y.values())
assert len(act)==576 and sum(x['kind']=='win'for x in act)==26
assert not read(R/'gates.json')['admit']
print('Verified',len(out),'prediction rules;',len(out)*64,'decisions, fold target counts',checks)
