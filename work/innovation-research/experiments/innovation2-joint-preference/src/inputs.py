"""Build all prediction features without opening any endpoint label."""
from base import *
from featurize import build,parse
from pool_selection import structure,choose
from canonical_voltage import canonical
from diverse_subset import select,dissimilarity
from pymatgen.core import Element
from pymatgen.symmetry.groups import SpaceGroup
from concurrent.futures import ProcessPoolExecutor
from sklearn.ensemble import ExtraTreesRegressor
import warnings
warnings.filterwarnings('ignore')
sgd=read(A/'sg_header.json')
six=set(range(6));T=list(combinations(range(6),3))
acts=[(h,T.index(tuple(sorted((set(t)-{i})|{j}))),i,j,*sorted(set(t)-{i}))for h,t in enumerate(T)for i in t for j in sorted(six-set(t))]
H,K,I,J,L,M=np.array(acts).T
assert len(acts)==180
def graph(row):
 w=row['slices'].split();q=next(i for i,v in enumerate(w)if v.isdecimal());l=q
 while l and Element.is_valid_symbol(w[l-1]):l-=1
 sg=sgd[''.join(w[:l])]
 atoms,ed=parse({'text':row['slices'],'n':q-l})
 phase=SpaceGroup.from_int_number(sg).crystal_system
 k,c,r=structure(w);ok=row['native_parse']and c==1 and r==3
 key=canonical(k) if row['native_parse']and c else k
 n=len(atoms);deg=np.zeros(n);links=Counter();hom=0;selfloop=0
 for i,j,d in ed:
  deg[i]+=1;deg[j]+=1;links[min(i,j),max(i,j)]+=1
  hom+=atoms[i]==atoms[j];selfloop+=i==j
 m=max(1,len(ed))
 full=np.concatenate(build(atoms,ed,sg,phase))if deg.min()>0 else np.zeros(288)
 assert len(full)==288
 local=np.r_[ok,row['native_parse'],c,r,n,m/n,deg.min(),deg.max(),deg.std(),hom/m,selfloop/m,1-len(links)/m,sg,
   full[108+2],full[108+3],full[168+2],full[168+3]]
 return key,ok,local,full,chem(atoms),phase
def describe(d):
 it=d['samples'];gr=[graph(v)for v in it]
 assert len({x[4] for x in gr})==1 and gr[0][4][1]==d['el']
 kval=[t[0]for t in gr];ok=np.array([t[1]for t in gr]);na=np.array([r['native_parse']for r in it])
 z=np.stack([v[2]for v in gr]);f=np.stack([v[3]for v in gr])
 details=[(i,*structure(x['slices'].split()),bool(ok[i]))for i,x in enumerate(it)]
 b=T.index(tuple(select(details,it,3)))
 assert all(x['status']=='EOS' or not x['native_parse'] for x in it)
 prof=[Counter(k[1])for k in kval]
 distance=np.zeros((6,6));chemD=np.zeros_like(distance);keq=np.zeros_like(distance)
 for i,j in combinations(range(6),2):
  distance[i,j]=distance[j,i]=dissimilarity(prof[i],prof[j])if ok[i]and ok[j]else 0
  chemD[i,j]=chemD[j,i]=np.mean(abs(f[i]-f[j])/(1+abs(f[i])+abs(f[j])))
  keq[i,j]=keq[j,i]=kval[i]==kval[j]
 gate=np.array([[sum(ok[list(t)]),sum(na[list(t)]),len({kval[i]for i in t if na[i]})]for t in T])
 div=np.array([sum(distance[i,j] for i,j in combinations(t,2))for t in T])
 switches=np.flatnonzero(H==b)
 allowed=np.all(gate[K[switches]]==gate[b],axis=1)
 assert np.all(na[J[switches][allowed]])or na.sum()<3
 goals=np.array([d['ef'],d['gap']])
 def repeat(v,n):return np.repeat(v[None,:],n,axis=0)
 def ctx(u):
  return np.column_stack([a for y in [distance,chemD,keq]for a in [np.minimum(y[u,L],y[u,M]),np.maximum(y[u,L],y[u,M])]])
 def edge(u,v):
  return np.column_stack([distance[u,v],chemD[u,v],keq[u,v]])
 pair=np.c_[repeat(goals,180),z[J]-z[I],(z[I]+z[J])/2,edge(I,J)]
 full=np.c_[pair,ctx(I),ctx(J),edge(L,M),div[K]-div[H]]
 cs=np.c_[repeat(goals,6),z,f,keq.sum(1),distance.sum(1),chemD.sum(1)]
 sets=np.c_[repeat(goals,20),gate,div,z[np.array(T)].mean(1),z[np.array(T)].std(1),np.array([sum(chemD[i,j] for i,j in combinations(t,2))for t in T])]
 desc=dict(name=d['name'],a5=sub(T[b]),formula=gr[0][4][0],phase_match=sum(y[5]==d['phase'] for y in gr),native=sum(na),qualified=sum(ok),
   swaps=[dict(out=int(I[h]),add=int(J[h]),subset=sub(T[K[h]]),allowed=bool(a),eligible_add=bool(ok[J[h]]),native_add=bool(na[J[h]]),distance=div[K[h]],same_key=bool(keq[I[h],J[h]]))for h,a in zip(switches,allowed)])
 return desc,dict(action=full,local=pair,candidates=cs,sets=sets,raw=f,swap=switches)
def reference(data,mat):
 ban={x['el']for x in data}|set(read(A/'reserved_elements.json'))
 pairs=[x for x in rows(A/'pairs_J.csv')if int(x['strict']) and x['el']not in ban]
 ids={v[k]for v in pairs for k in ['a','b']};ref=read(A/'catalog_J.json')
 U=[];Y=[]
 for x in rows(A/'roster_J.csv'):
  t=x['id']
  if t not in ids:continue
  assert x['el']not in ban
  a=dict(text=x['text']);w=a['text'].split();l=next(i for i,v in enumerate(w)if v.isdecimal());h=l
  while h and Element.is_valid_symbol(w[h-1]):h-=1
  a['n']=l-h
  U.append(np.concatenate(build(*parse(a),int(x['sg']),x['phase'])))
  Y.append([ref[t]['formation'],ref[t]['gap']])
 assert len(Y)==len(ids)
 vals=[]
 for seed in read(C/'plan.json')['seeds']:
  m=ExtraTreesRegressor(n_estimators=128,max_features=.5,min_samples_leaf=3,random_state=seed,n_jobs=1).fit(U,Y)
  a=m.predict(mat.reshape((-1,288))).reshape((len(data),6,2))
  vals.append(a)
 print('DFT-only source',len(Y),len(pairs))
 return np.array(vals)
if __name__=='__main__':
 data=read(A/'pre.json')
 with ProcessPoolExecutor(10)as e:s=list(e.map(describe,data,chunksize=3))
 save(A/'route.json',[v[0]for v in s])
 arrays={k:np.stack([r[1][k]for r in s])for k in s[0][1]}
 arrays['reference']=reference(data,arrays['raw'])
 np.savez_compressed(A/'inputs.npz',**arrays)
 print({k:v.shape for k,v in arrays.items()})
