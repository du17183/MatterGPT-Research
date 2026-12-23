"""Blind acquisition from chemical formulas only, no access to template file or structure labels."""
from common import *
def affinities(fa,fb,c):
 if key(fa)!=key(fb):raise ValueError()
 a=sorted(fa);b=sorted(fb)
 def loss(p):
  return sum(fa[x]*c[x,y] for x,y in zip(a,p))
 assignment=min((y for y in permutations(b) if all(fa[x]==fb[u] for x,u in zip(a,y))),key=loss)
 g=math.exp(-loss(assignment)/sum(fa.values())/2e5)
 return g,[g*math.exp(-c[x,y]/2e5) for x,y in zip(a,assignment)]
def block(G,W,m):
 n,l,h=W.shape
 selected=[];seen=set()
 top=1 if m=='FL' else (6 if m=='Six' else h)
 best=np.zeros((n,top));state=np.zeros((n,1<<h));full=(1<<h)-1
 left=[np.array([mask for mask in range(1<<h) if mask&(1<<j)]) for j in range(h)]
 for i in range(min(l,1000)):
  if m in ['FL','Six','Multi']:
   inc=np.maximum(0,G-best[:,0,None]).sum(0)/top
  elif m=='Free':
   inc=np.maximum(0,W-best[:,None,:]).sum((0,2))/h
  else:
   # Each new source serves at most one role per query.
   opp=state[:,full,None]-state[:,[full^(1<<j) for j in range(h)]]
   inc=np.maximum(0,(W-opp[:,None,:]).max(2)).sum(0)/h
  if seen:inc[list(seen)]=-1
  s=int(np.argmax(inc));gain=float(inc[s])
  if gain<1e-12:break
  seen.add(s);selected.append((gain,s))
  if m in ['FL','Six','Multi']:
   best[:,0]=np.maximum(best[:,0],G[:,s]);best.sort(axis=1)
  elif m=='Free':best=np.maximum(best,W[:,s])
  else:
   prev=state;state=prev.copy()
   for j,b in enumerate(left):
    state[:,b]=np.maximum(state[:,b],prev[:,b^(1<<j)]+W[:,s,j,None])
   assert abs(gain-(state[:,full]-prev[:,full]).sum()/h)<1e-8
  if len(selected)>1:assert selected[-2][0]+1e-8>=gain
 return selected
def main():
 refs=get(D/'catalog.json');q=get(D/'external_queries.json');mat=get(D/'chemical_cost.json')
 assert all(set(z)=={'id','formula'} for z in refs+q)
 c={(a,b):d for a in mat for b,d in zip(mat,mat[a],strict=True)}
 si=defaultdict(list);qi=defaultdict(list)
 for t in refs:si[key(t['formula'])].append(t)
 for t in q:qi[key(t['formula'])].append(t)
 print('Target formulas with at least one coefficient-compatible source',sum(len(qi[k]) for k in qi if si[k]))
 t0=time.perf_counter()
 methods=['FL','Multi','Six','Free','Match'];ac={m:[] for m in methods};times=Counter();blocks=[]
 for k,qq in qi.items():
  src=si[k]
  blocks.append(dict(shape=k,queries=len(qq),sources=len(src)))
  if not src:continue
  g=np.empty((len(qq),len(src)));w=np.empty(g.shape+(len(k),))
  for i,v in enumerate(qq):
   for j,u in enumerate(src):g[i,j],w[i,j]=affinities(v['formula'],u['formula'],c)
  for m in methods:
   start=time.perf_counter()
   for gain,s in block(g,w,m):ac[m].append((gain,src[s]['id']))
   times[m]+=time.perf_counter()-start
 allids=[v['id'] for v in refs]
 train={};log=[]
 for m in methods:
  # Segment objectives are disjoint. Merge descending marginal lists. Keep local tie order.
  ranking=sorted(ac[m],key=lambda x:-x[0]);picked={a[1] for a in ranking}
  ranking.extend((0,x) for x in allids if x not in picked)
  train[m]=[s for g,s in ranking[:1000]]
  log.extend(dict(method=m,step=i+1,source=s,marginal=g) for i,(g,s) in enumerate(ranking[:1000]))
  print(m,len(ac[m]),'positive steps. objective',round(sum(t[0]for t in ranking[:1000]),3),'selection time',round(times[m],3))
 for i in range(8):
  train['Random'+str(i)]=list(map(int,np.random.default_rng(171215+i).choice(allids,1000,replace=False)))
 assert all(len(x)==len(set(x))==1000 for x in train.values())
 train['All']=allids
 save(R/'acquired.json',train);emit(R/'marginal.csv',log);emit(R/'external_shapes.csv',blocks)
 print('including score preparation',time.perf_counter()-t0)
if __name__=='__main__':main()
