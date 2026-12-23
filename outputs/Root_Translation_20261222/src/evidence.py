from bench import *
from collections import defaultdict
out=Path(sys.argv[1] if len(sys.argv)>1 else 'results');out.mkdir(exist_ok=True)
candidates=names|{'KeyJoin':(load('key'),4),'LocalKey':(load('local'),0),'LiftKey':(load('liftkey'),0),'LocalJoin':(load('localjoin'),0)}
def patterns(y,r):
 v=[]
 for a in y[r,:200].reshape(20,10):
  if a[0]>0:v.append(tuple(int(k)-1-r for k in a if k>0))
 return v
def audit():
 prev=set();rows=[]
 for panel,prefix in [('confirm',Path('.')),('independent',Path('replication'))]:
  test=pd.read_csv(prefix/'raw'/(panel+'_check.csv')).query('K==500 and U==20').set_index('id')
  for item in json.load(open(prefix/'config/admission.json')):
   if item['status']!='kept':continue
   uid=item['id'];b=np.fromfile(prefix/'data/abi'/(uid+'.bin'),np.int32);n,w,h=b[:3]
   assert item['slot'] not in prev;prev.add(item['slot'])
   raw=b[3+n:3+n+n*w].reshape(n,w);x=np.zeros((n,66),np.int32);x[:,:40]=raw[:,:40];x[:,64:]=raw[:,-2:]
   gold=b[3+n+n*w:].reshape(n,221)[:,1:];y=np.empty_like(gold)
   for key,(fn,j) in candidates.items():
    y.fill(-1);execute(x,(500,20),j,y,1,fn)
    assert np.array_equal(y,gold),(uid,key)
   if not test.loc[uid,'eligible']:continue
   z=defaultdict(set);seen=defaultdict(list);paths=[]
   p=n//27
   for r in range(n):
    v=patterns(gold,r)
    if v:paths.append((r%p,tuple(v)))
    for j,t in enumerate(v):
     k=r%p,tuple(sorted(t))
     z[k].add(t);seen[k].append(j)
   multi=sum(len(t)>1 for t in z.values())
   varied=sum(len(set(t))>1 for t in seen.values())
   within=sum(len(v)<27 for v in seen.values())
   assert sum(len(t) for t in seen.values())==test.loc[uid,'classes'] and len(z)==test.loc[uid,'keys']
   rows.append(dict(panel=panel,id=uid,nonempty=len(paths),whole=len(set(paths)),classes=len(z),variant=multi,index_diff=varied,partial=within))
 stats=pd.DataFrame(rows)
 stats.to_csv(out/'relative.csv',index=False)
 print(stats.groupby('panel').sum(numeric_only=True))
def witness():
 rows=[]
 for j in range(27):
  for adj in [[2,3],([3,4,2] if j%2==0 else [4,2]),[2,4,3],[1,4]]:rows.append([i+4*j for i in adj])
 x=table(rows);gold=reference(x,[(500,20)])[500,20];y=np.empty_like(gold)
 for key,(fn,i) in candidates.items():
  y.fill(-1);execute(x,(500,20),i,y,1,fn);assert np.array_equal(y,gold)
 d=execute(x,(500,20),0,y,1,cnt);assert d[2]==1
 a=[patterns(y,r) for r in [0,4]]
 assert [next(q for q in t if len(q)==4) for t in a]==[(1,2,3,0),(2,1,3,0)]
 print('two representatives',a)
 (out/'witness.json').write_text(json.dumps(dict(rows=rows,relative=a),indent=1))
audit();witness()

