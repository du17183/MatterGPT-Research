from inputs import *
from time import perf_counter
diag=read(C/'diagnosis.json')
def initialize():
 global X,Y,mat,groups,aim,eligible,indices,penalty
 D=read(A/'pre.json');ban={x['el']for x in D}|set(read(A/'reserved_elements.json'))
 pairs=[x for x in rows(A/'pairs_J.csv')if int(x['strict'])and x['el']not in ban]
 edges={frozenset((x['a'],x['b']))for x in pairs}
 keep=set.union(*(set(e)for e in edges));u=read(A/'catalog_J.json')
 by=defaultdict(list);U=[];ys=[];ids=[]
 for r in rows(A/'roster_J.csv'):
  if r['id']not in keep:continue
  x=u[r['id']];a=dict(text=r['text']);w=a['text'].split();l=next(i for i,v in enumerate(w)if v.isdecimal());h=l
  while h and Element.is_valid_symbol(w[h-1]):h-=1
  a['n']=l-h
  by[x['formula'],x['cut'],x['klen']].append(len(ys));ids.append(r['id'])
  ys.append([x['formation'],x['gap']]);U.append(np.concatenate(build(*parse(a),int(r['sg']),r['phase'])))
 X=np.asarray(U);Y=np.asarray(ys)
 groups=[ix for ix in by.values()if all(frozenset((ids[i],ids[j]))in edges for i,j in combinations(ix,2))]
 print('matched groups/records',len(groups),sum(map(len,groups)),flush=True)
 inp=dict(np.load(A/'inputs.npz'))
 mat=inp['raw'][:64].reshape(-1,288)
 aim=np.array([[x['ef'],x['gap']]for x in D[:64]])[:,None,:]
 eligible=np.asarray([[s['allowed']for s in d['swaps']]for d in read(A/'route.json')[:64]])
 indices=inp['swap'][:64]
 penalty=np.asarray([[int(v['joint_unique']),int(v['kind']=='loss'),int(v['kind']=='win'),int(v['gap_hit']),float(v['diff_s'])]for v in rows(A/'actions.csv')]).reshape(64,9,5)
def run(n):
 rng=np.random.default_rng(diag['seed']+n)
 y=Y.copy()
 if n:
  for ix in groups:y[ix]=Y[rng.permutation(ix)]
 scores=[];ii=np.arange(64)[:,None]
 for s in read(C/'plan.json')['seeds']:
  pred=ExtraTreesRegressor(n_estimators=128,max_features=.5,min_samples_leaf=3,random_state=s,n_jobs=1).fit(X,y).predict(mat).reshape(64,6,2)
  val=-np.max(abs(pred-aim)/[.35,.5],axis=2)
  scores.append(val[ii,J[indices]]-val[ii,I[indices]])
 avg=np.mean(scores,axis=0)
 if n==0:assert np.allclose(avg,np.load(R/'predictions.npz')['catalog'],rtol=0,atol=1e-12)
 picked=[]
 for a,b,c in zip(avg,eligible,indices):
  ix=[j for j in range(9)if b[j]and a[j]>1e-12]
  picked.append(min(ix,key=lambda j:(-a[j],K[c[j]]))if ix else -1)
 taken=np.array(picked)>=0;v=penalty[np.arange(64),picked][taken].sum(0)
 return dict(index=n,swaps=int(sum(taken)),net=int(v[0]),harm=int(v[1]),wins=int(v[2]),gap=int(v[3]),delta_secs=v[4])
if __name__=='__main__':
 t=perf_counter();initialize();base=run(0);print('refit',base,flush=True)
 with ProcessPoolExecutor(12)as pool:data=list(pool.map(run,range(1,diag['shuffles']+1),chunksize=4))
 put(R/'placebo.csv',[base]+data)
 perm=[x['net']for x in data]
 ans=dict(original=base['net'],replicates=len(perm),net_mean=np.mean(perm),quantile=np.quantile(perm,[.025,.5,.975]).tolist(),ge=sum(n>=base['net'] for n in perm),plusone=(1+sum(n>=base['net']for n in perm))/(len(perm)+1))
 save(R/'placebo.json',ans);print(ans,round(perf_counter()-t,2))
