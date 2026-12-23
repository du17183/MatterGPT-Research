from common import *
import itertools,random
rng=random.Random(26323)
tot={}
def check(t,tag,tests=cases):
 v=reference(t,tests)
 for q,g in v.items():
  y=np.empty_like(g)
  for j in range(len(arms)):
   y.fill(-1);execute(t,q,j,y);compare(t,q,j,y,g,tag)
 b=tot.setdefault(tag,[0,0,0]);b[0]+=1;b[1]+=len(t);b[2]+=len(t)*len(tests)*len(arms)
 return v
for n in range(1,5):
 edges=[(i,j+1) for i in range(n) for j in range(n) if i!=j]
 for code in range(1<<len(edges)):
  a=[[] for i in range(n)]
  for b,(i,j) in enumerate(edges):
   if (code>>b)&1:a[i].append(j)
  check(table(a),'directed')
x=[r for d in range(3) for r in itertools.product(range(1,4),repeat=d)]
for a in itertools.product(x,repeat=3):check(table(a),'ordered')
for j in range(640):
 n=rng.randint(3,16)
 t=table([[rng.randint(1,n) for __ in range(rng.randint(0,min(n,7)))] for _ in range(n)])
 if j%7==0:t[0,64]=1
 check(t,'random',cases+[(1,1),(rng.randint(1,2048),rng.randint(2,64))])
t=table([[2]*5+[3],[3]*5,[1]*5+[4],[1,2],[],[]])
tests=[(1,2),(5,4),(6,4),(500,20)]
g=check(t,'boundary',tests)
assert g[5,4][0,-1]==1 and g[6,4][0,-1]==2
for q in tests:print(q,g[q][0,-1],g[q][0,:6])
print(tot)
Path('results/check.json').write_text(json.dumps(tot,indent=1))

