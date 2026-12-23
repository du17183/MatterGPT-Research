from eval import *
from graph import parse
from collections import Counter
from hashlib import sha256
def key(body):
 a,e=parse(body)
 adj=[[] for i in a]
 for i,j in e[:,:2]:adj[i].append(j);adj[j].append(i)
 # discard translation and element identities. Equal keys possible even for unrelated graphs.
 colors=['x']*len(a)
 for _ in range(4):
  colors=[sha256((z+'#'+','.join(sorted(colors[j] for j in adj[i]))).encode()).hexdigest() for i,z in enumerate(colors)]
 return sha256(''.join(sorted(colors)).encode()).hexdigest()
a,b=[pd.read_csv('data/'+s+'.csv',index_col=0) for s in ('dev','external')]
seen=set(a.body.map(key));new=b.body.map(key);ids=b[~new.isin(seen)].index
x=pd.read_csv('results/external_base_pred.csv',index_col=0)
x['extra_avg']=pd.read_csv('results/external_extra_pred.csv',index_col=0).extra_avg
q=[]
for name,ix in [('wl_disjoint',ids),('one_per_cif',b.drop_duplicates('cif').index)]:
 d=x.loc[ix]
 for k in ['topo','base_avg','extra_avg']:
  q.append(dict(panel=name,model=k,**measure(d.y.values,d[k].values,d.chem.values)))
y=pd.DataFrame(q);y.to_csv('results/novel.csv',index=False)
pd.DataFrame(dict(key=new,absent=~new.isin(seen))).to_csv('results/external_wl.csv')
print(y.round(5).to_string(index=False))

