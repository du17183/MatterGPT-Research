from bench import *
rng=random.Random(91572);r={}
def check(x,tag,options):
 gold=reference(x,options)
 for q,goldq in gold.items():
  y=np.empty_like(goldq)
  m=execute(x,q,0,y,1,cnt);assert np.array_equal(y,goldq),[tag,q,len(x)]
  for fn,j in [(names['Lift'][0],0),(names['Lane'][0],1),(key,4)]:
   y.fill(-1);execute(x,q,j,y,1,fn)
   assert np.array_equal(y,goldq),(tag,q,len(x),np.where(y!=goldq)[0][:4])
  b=r.setdefault(tag,[0,0,0,0]);b[0]+=1;b[1]+=int(m[2]);b[2]+=len(x);b[3]+=len(x)*len(goldq[0])
key=load('key')
for uid,x in olddata():check(x,'prior',cases)
for run in range(256):
 p=rng.choice([1,2,3,4,6,9,12,16,20,24,27,32]);n=27*p
 rules=[]
 for a in range(p):
  rules.append(rng.sample([(d,b) for d in [-4,-1,0,1,3] for b in range(p)],rng.randint(2,min(6,p*5))))
 rows=[]
 for j in range(27):
  for a in range(p):
   rows.append([(k+j)*p+b+1 for k,b in rules[a] if 0<=k+j<27 and rng.random()>.13])
 if run%11==0:rows[0]=[1,1,2]
 if run%7==0:rows[rng.randrange(n)].reverse()
 t=table(rows)
 if run%3==0:t[0,64]=1
 check(t,'mixed',[(500,20),(1,1),(rng.randint(1,120),rng.randint(2,64))])
for run in range(52):
 p=1+run%4;n=27*p
 perms=[]
 for a in range(p):
  z=[(i,j) for i in range(-1,2) for j in range(p) if i!=0 or j!=a]
  rng.shuffle(z);perms.append(z)
 rows=[[(v+j)*p+b+1 for j,b in perms[a] if 0<=v+j<27] for v in range(27) for a in range(p)]
 check(table(rows),'aligned',[(8,4),(500,20),(500,64)])
for t in [table([[2]*8+[4],[3]*8,[1]*8,[5,4],[1,5]]+[[]]*22),table([[3,2],[1,3],[1,2]]+[[]]*24),table([[i+1 for i in range(8) if i!=j] for j in range(8)]+[[]]*19)]:
 check(t,'witness',[(500,20),(513,20)])
Path('results/check.json').write_text(json.dumps(r,indent=2));print(r)

