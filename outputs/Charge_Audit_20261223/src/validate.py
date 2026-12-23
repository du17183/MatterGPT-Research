from pathlib import Path
import pandas as pd,numpy as np,os,json,hashlib,sys,collections
def sha(x):return hashlib.sha256(x).hexdigest()
p=Path(os.environ['P'])
db=pd.DataFrame(json.load(open('config/roster.json'))).set_index('id')
transfer=pd.read_csv(p/'raw/transfer.csv').query("arm=='Ref'").set_index('id')
hist=json.load(open(p/'raw/generated.json'))
print('historical',len(hist),collections.Counter(r['status'] for r in hist))
recs=[];nodes=[];out=Path('data/systems');out.mkdir(exist_ok=True)
for label in ['dev','hold','gen']:
 t=pd.read_csv('results/capture_'+label+'.csv')
 if label=='gen':
  assert set(t.id)==set(transfer.index)
  h={q['id']:q['original'] for q in hist if q['status']=='EXACT'}
  assert all(row.target==transfer.loc[row.id,'checks'] and row.nbf==h[row.id] for row in t.itertuples())
 if label=='hold':
  assert set(t.id)==set(db.index) and all(row.nbf==db.loc[row.id,'nbf'] for row in t.itertuples())
 for uid,g in t.groupby('id'):
  assert list(g.step)==list(range(1,len(g)+1))
  key=label+'_'+uid
  bline=[]
  for row in g.itertuples():
   raw=Path('raw')/label/(uid+'_'+str(row.step)+'.npz')
   dst=out/(key+'.npz')
   path=dst if '--compact' in sys.argv else raw
   with np.load(path) as z:
    n=int(z['n']);a=z['a'];b=z['b'];x=z['x']
   bb=tuple(q.tobytes() for q in (a,b,x))
   assert sha(bb[0])==row.a and sha(bb[1])==row.b and n==row.n
   if row.step==1:
    bline=bb
    if '--compact' not in sys.argv:dst.write_bytes(raw.read_bytes())
    r=np.max(abs(a@x-b));assert r<1e-8
    assert np.isfinite(x).all() and np.array_equal(a,a.T)
    assert np.isin(a[:n,n:],[0.,1.]).all() and (a[:n,n:].sum(axis=1)==1).all()
    assert not a[n:,n:].any()
    assert not np.any(b[n:].view(np.uint64))
   assert bline==bb
   recs.append(dict(panel=label,id=uid,step=row.step,x_digest=sha(bb[2]),system=dst.name,blob_sha=sha(dst.read_bytes())))
  dbname='dev' if label=='dev' else (db.loc[uid,'db'] if label=='hold' else transfer.loc[uid,'group'])
  comp=transfer.loc[uid,'composition'] if label=='gen' else uid
  nodes.append(dict(panel=label,id=uid,db=dbname,comp=comp,n=n,frag=len(x)-n,max_residual=r,calls=len(g),pi=len(g)-2,unique=1,nontrivial=0,
                  fac=(g.factor_ns+g.solve_ns).sum()/1e6,extra=(g.factor_ns+g.solve_ns).iloc[2:].sum()/1e6,total=g.total_ns.iloc[0]/1e6))
 if '--compact' not in sys.argv:
  assert len(t)==len(list((Path('raw')/label).glob('*.npz')))
q=pd.DataFrame(nodes)
print(q.groupby('panel').agg({'id':'size','comp':'nunique','calls':'sum','frag':'max','max_residual':'max','pi':['sum',lambda x: (x>0).sum()],'extra':'sum','fac':'sum','total':'sum'}).to_string())
print(q.groupby(['panel','db']).pi.agg(['sum','size','max']).to_string())
q.to_csv('results/systems.csv',index=False)
mapfile=pd.DataFrame(recs).to_csv(index=False)
if '--compact' in sys.argv:assert mapfile==Path('results/solve_index.csv').read_text()
else:Path('results/solve_index.csv').write_text(mapfile)

