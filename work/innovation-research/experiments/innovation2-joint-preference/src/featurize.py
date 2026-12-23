"""Exact mass on paths that return to a specified image in a periodic multigraph."""
from intake import *
import numpy as np,sys,functools,warnings
from pymatgen.core import Element
from concurrent.futures import ProcessPoolExecutor
warnings.filterwarnings('ignore')
def fold(el):return int(sh(('pg-v1/'+el).encode()),16)%5
def sets(n):
 suffix='_x' if n=='X' else ''
 rs={x['id']:x for x in map(json.loads,(A/('records'+suffix+'.jsonl')).open()) if x['domain']==n and not x['error']}
 pr=[r for r in rows(A/('match'+suffix+'.csv'))if r['domain']==n and r['outcome']!='input_excluded']
 lookup={frozenset([v['a'],v['b']]):v['outcome'] for v in pr}
 rejected={x['formula']for x in pr if x['outcome']in ['unknown','asymmetric']}
 adj={k:{k}for k in rs}
 for e,status in lookup.items():
  if status=='matched':
   a,b=e;adj[a].add(b);adj[b].add(a)
 for i,x in adj.items():
  if any(adj[j]!=x for j in x):rejected.add(rs[i]['formula'])
 keep={k for k,v in rs.items()if v['formula']not in rejected and k==min(adj[k],key=lambda t:sh(('repr/'+t).encode()))}
 p=[v for v in pr if v['a']in keep and v['b']in keep];assert all(v['outcome']=='different'for v in p)
 used={r[u] for r in p for u in ['a','b']};stack=[dict(v,fold=fold(v['el']))for k,v in rs.items()if k in used]
 idx={v['id']:i for i,v in enumerate(stack)}
 out=[]
 for v in p:
  a,b=idx[v['a']],idx[v['b']];x=stack[a];y=stack[b]
  assert x['el']==y['el'] and x['formula']==y['formula']
  out.append(dict(**v,i=a,j=b,fold=x['fold'],same=int(x['phase']==y['phase']),sg_equal=int(x['sg']==y['sg']),ext=int(x['external_el']),agreement=int(x['original_phase']==x['phase']and y['original_phase']==y['phase'])))
 save(A/f'clean_{n}.json',dict(ok=len(rs),rejected=sorted(rejected),reps=len(keep),records=len(stack),n=len(out),formulas=len({x['formula'] for x in out}),same=sum(v['same']for v in out)))
 return stack,out
@functools.lru_cache(None)
def chem(e):
 a=Element(e)
 return [a.Z,a.row,a.group,float(a.X)if math.isfinite(a.X)else 0.,float(a.atomic_radius or 0),float(a.is_metal)]
def parse(x):
 w=x['text'].split()
 l=next(i for i,t in enumerate(w) if t.isdecimal())
 atoms=w[l-x['n']:l]
 edges=[(int(w[k]),int(w[k+1]),tuple('-o+'.index(z)-1 for z in w[k+2])) for k in range(l,len(w),3)]
 return atoms,edges
def summarize(vals):
 return np.concatenate([f(vals,0) for f in (np.mean,np.std,np.min,np.max)])
def build(atoms,ed,sg,phase):
 n=len(atoms);m=len(ed);Z=np.array([chem(t)for t in atoms])
 links=[[]for _ in atoms];z=np.zeros((n,n),float)
 for i,j,d in ed:
  links[i].append((j,*d));links[j].append((i,*(-a for a in d)));z[i,j]+=1;z[j,i]+=1
 deg=z.sum(1);assert deg.min()>=1
 P=z/deg[:,None];base=np.r_[summarize(Z),len(set(atoms)),[float(phase==c) for c in ('cubic','tetragonal','trigonal','monoclinic','triclinic','orthorhombic','hexagonal')]]
 # Row offsets are never computed from a cell matrix.
 nd=np.c_[deg,(z>0).sum(1),z.max(1),z.diagonal()/2,(z*np.equal.outer(atoms,atoms)).sum(1)/deg,P@deg,
          abs(P@Z-Z),np.einsum('ij,ijd->id',P,abs(Z[:,None,:]-Z[None,:,:]))]
 simple=np.r_[n,m,m/n,sg,summarize(nd)]
 q=np.stack([np.diag(np.linalg.matrix_power(P,l))for l in range(1,7)],1)
 lifted=np.zeros_like(q)
 for i in range(n):
  cur={(i,0,0,0):1.0}
  for k in (1,2,3):
   nxt=collections.defaultdict(float)
   for (j,x,y,w),mass in cur.items():
    part=mass/deg[j]
    for b,u,v,h in links[j]:nxt[b,x+u,y+v,w+h]+=part
   # Detailed balance at the middle vertex. Query the same intermediate image on each side.
   lifted[i,2*k-2]=sum(mass*nxt.get(s,0)*deg[i]/deg[s[0]] for s,mass in cur.items())
   lifted[i,2*k-1]=sum(mass**2*deg[i]/deg[s[0]]for s,mass in nxt.items())
   cur=nxt
 assert np.min(q-lifted)>-1e-10 and lifted.max()<=1+1e-10
 def encode(r):
  return np.r_[summarize(r),((Z-Z.mean(0)).T@r/n).ravel()]
 return [np.round(v,10)for v in [base,simple,encode(q),encode(lifted),encode(q-lifted)]]
def one(task):
 i,x=task;atoms,ed=parse(x)
 def run(a,e):return build(a,e,x['sg'],x['phase'])
 v=run(atoms,ed)
 if i%37==0:
  rng=np.random.default_rng(i+45);p=rng.permutation(len(atoms));u=rng.integers(-2,3,(len(atoms),3))
  ea=[(p[b],p[a],tuple(-(np.roll(d,1)+u[b]-u[a])))for a,b,d in ed[::-1]]
  r=run([atoms[j]for j in np.argsort(p)],ea)
  assert all(np.max(abs(a-b))<2.e-9 for a,b in zip(v,r))
 return v
def run(n):
 stack,p=sets(n)
 emit(A/f'roster_{n}.csv',[{k:x[k]for k in ('id','formula','el','phase','sg','fold','text')}for x in stack])
 emit(A/f'pairs_{n}.csv',p)
 with ProcessPoolExecutor(10) as ex:v=list(ex.map(one,enumerate(stack),chunksize=10))
 arr={k:np.stack(w) for k,w in zip(['base','simple','quotient','zero','nonzero'],zip(*v))}
 np.savez_compressed(A/f'features_{n}.npz',**arr)
 print(n,read(A/f'clean_{n}.json'),{k:x.shape for k,x in arr.items()})
if __name__=='__main__':
 for n in sys.argv[1:]:run(n)
