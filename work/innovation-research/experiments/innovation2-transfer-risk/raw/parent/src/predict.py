"""Uses only archive geometries and query formulas. No target structure loader is called."""
from common import *
from pymatgen.core import Element
from concurrent.futures import ProcessPoolExecutor
check()
def elem(e):
 with warnings.catch_warnings():
  warnings.simplefilter('ignore')
  x=Element(e)
  return [x.group/17,x.row/6,x.X/3.5,math.log(float(x.atomic_radius))/2 if x.atomic_radius else None,x.mendeleev_no/103 if x.mendeleev_no else None]
def penalty(x,y):
 z=[abs(l-r) for l,r in zip(x,y) if l!=None and r!=None and math.isfinite(l+r)]
 return round(sum(z)*5/len(z)*1000000)
def source_info(t):
 original=t['symbols'];C=Counter(t['eq'])
 oo=sorted(C,key=lambda i:(-C[i],i))
 # orbit sizes, source atom occupying each orbit, orbit id of each site
 return (t['id'],len(original),tuple(C[i] for i in oo),tuple(original[i] for i in oo),tuple(oo.index(j) for j in t['eq']),tuple(t['wyckoff'][i] for i in oo),t['sg'],t['formula'])
@lru_cache(None)
def transitions(ws,caps):
 # Compile reachability by orbit partition and query capacities. Enumerate feasible suffixes only.
 @lru_cache(None)
 def solve(i,c):
  if i==len(ws):return () if not any(c) else None
  arcs=[]
  for j in range(len(c)):
   if c[j]<ws[i]:continue
   u=c[:j]+(c[j]-ws[i],)+c[j+1:]
   if solve(i+1,u)!=None:arcs.append((j,u))
  return tuple(arcs) or None
 if solve(0,caps)==None:return None
 g=[];front={caps}
 for i in range(len(ws)):
  node={c:solve(i,c) for c in front}
  g.append(node);front={u for row in node.values() for _,u in row}
 return g
def assign(ws,caps,cost):
 g=transitions(ws,caps)
 if g==None:return None
 states={caps:(0,())}
 for step,arcs in enumerate(g):
  nxt={}
  for c,(v,y) in states.items():
   for j,u in arcs[c]:
    p=(v+ws[step]*cost[step][j],y+(j,))
    if u not in nxt or p<nxt[u]:nxt[u]=p
  states=nxt
 return states[tuple(0 for _ in caps)]
def candidate(t,labels):
 idx,n,w,a,seq,wy,sg,f=t
 ds=[cost[x,y] for x,y in zip(a,labels)]
 signature=(sg,n,tuple(sorted(zip(w,wy,labels))))
 return (sum(i*j for i,j in zip(w,ds))/n/1e6,max(ds)/1e6,idx,labels,signature)
def ckey(o):return o[2],o[3]
def worst(o):return (o[1],o[0],o[2],o[3])
def select(seq,anchors=(),unique=True):
 out=list(anchors);ids=set(ckey(x) for x in out);seen=set(x[4] for x in out);extra=[]
 for o in seq:
  if len(out)>=6:break
  if ckey(o) in ids:continue
  ids.add(ckey(o))
  if unique and o[4] in seen:extra.append(o)
  else:out.append(o);seen.add(o[4])
 return (out+extra)[:6]
def vote(b):
 votes=defaultdict(float);ids=set()
 for o in b:
  k=(o[4],o[2])
  if k not in ids:votes[o[4]]+=math.exp(-o[0]/.20);ids.add(k)
 return select(sorted(b,key=lambda o:(-votes[o[4]],o)))
def direct(t,els,f):
 if key(f)!=key(t[-1]):return []
 orig=list(t[-1]);out=[]
 for y in permutations(els):
  sub=dict(zip(orig,y))
  if all(f[sub[x]]==t[-1][x] for x in orig):out.append(candidate(t,tuple(sub[x] for x in t[3])))
 return out
def lift(t,els,f):
 idx,n,w,a,seq,wy,sg,ff=t;s=sum(f.values())
 if n%s:return None
 caps=tuple(n//s*f[x] for x in els)
 if transitions(w,caps)==None:return None
 ans=assign(w,caps,[[cost[v,x] for x in els] for v in a])
 return candidate(t,tuple(els[j] for j in ans[1]))
def is_direct(o):
 t=byid[o[2]]
 return len(set(zip(t[3],o[3])))==len(set(o[3]))==len(set(t[3]))
def serialize(o):
 t=byid[o[2]]
 return dict(donor=o[2],labels=o[3],average=o[0],worst=o[1],direct=is_direct(o),signature=sha(str(o[4]).encode())[:20])
def job(q):
 f=q['formula'];els=tuple(sorted(f));out=[]
 for size in [1000,4000]:
  subset=T[:size];t0=time.perf_counter()
  b=sorted(o for t in subset for o in direct(t,els,f));t1=time.perf_counter()
  u=sorted(o for t in subset if (o:=lift(t,els,f))!=None);t2=time.perf_counter()
  base=select(b);seeds=base[:3];allm=b+u
  arms={'B0':select(b,unique=False),'B1':base,'B2':vote(b),
        'B3ref':select([o for o in u if not is_direct(o)],base),
        'U':select(u),'H':select(sorted(allm,key=worst),seeds),
        'Hmean':select(sorted(allm),seeds),'Hfixed':select(sorted(b,key=worst),seeds)}
  assert all(len(v)<=6 and len(v)==len(set(map(ckey,v))) for v in arms.values())
  for name in ['H','Hmean','Hfixed']:assert arms[name][:len(seeds)]==seeds
  for v in arms.values():
   for o in v:
    assert reduced([o[3][j] for j in byid[o[2]][4]])==f
  out.append(dict(id=q['id'],size=size,arity=len(f),unseen_chemical_system=not any(set(t[-1])==set(f) for t in subset),
                  available_bijections=len(b),eligible_sources=len({o[2] for o in b}),eligible_orbit_sources=len(u),new_support=len({o[2] for o in u}-{o[2] for o in b}),direct_ms=1000*(t1-t0),dp_ms=1000*(t2-t1),
                  arms={k:list(map(serialize,v)) for k,v in arms.items()}))
 return out
if __name__=='__main__':
 T=list(map(source_info,get(D/'templates.json')));byid={t[0]:t for t in T};Q=get(D/'queries.json')
 assert len(set(y['id'] for y in Q))==len(Q)==256 and len(byid)==4000
 assert all(set(q)=={'id','formula'} for q in Q)
 elements=sorted(set(x for t in T for x in t[-1])|{s for r in Q for s in r['formula']})
 feat={x:elem(x) for x in elements}
 cost={(x,y):penalty(feat[x],feat[y]) for x in elements for y in elements}
 save(D/'chemical_cost.json',dict(zip(elements,[[cost[x,y] for y in elements] for x in elements])))
 tick=time.perf_counter()
 with ProcessPoolExecutor(8) as pool:
  o=[q for v in pool.map(job,Q,chunksize=8) for q in v]
 save(R/'proposals.json',o);emit(R/'support.csv',[{k:v for k,v in y.items() if k!='arms'} for y in o])
 print('formula-only plans',len(o),'wall',time.perf_counter()-tick,flush=True)
 for size in (1000,4000):
  z=[v for v in o if v['size']==size]
  for arm in o[0]['arms']:
   print(size,arm,'slots',sum(len(q['arms'][arm]) for q in z),'new',sum(not x['direct'] for q in z for x in q['arms'][arm]))
