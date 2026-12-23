import pandas as pd,numpy as np,json
from pathlib import Path
import networkx as nx
print(nx.__version__)
def graph(a,b,n,common):
 z=nx.Graph()
 av=a.view('uint64');bv=b.view('uint64')
 for i in range(len(a)):
  z.add_node(i,label=(i<n,int(bv[i]),int(av[i,i]),tuple(sorted(map(int,av[i])))))
 for i,j in zip(*np.where(np.triu(av!=common,1))):z.add_edge(int(i),int(j),wt=int(av[i,j]))
 return z
out=[];maps={}
for r in pd.read_csv('results/quotient_pairs.csv').query('increment').itertuples():
 a,b=[np.load('data/systems/gen_'+k+'.npz') for k in [r.left,r.right]]
 n=int(a['n']);w,c=np.unique(a['a'].view('uint64'),return_counts=True);common=w[c.argmax()]
 g,h=[graph(v['a'],v['b'],n,common) for v in [a,b]]
 gm=nx.isomorphism.GraphMatcher(g,h,node_match=lambda x,y:x==y,edge_match=lambda x,y:x==y)
 assert gm.is_isomorphic()
 p=[gm.mapping[i] for i in range(len(g))];assert sorted(p)==list(range(len(g)))
 assert a['a'].tobytes()==b['a'][np.ix_(p,p)].tobytes() and a['b'].tobytes()==b['b'][p].tobytes()
 x=a['x'][:n];y=b['x'][p][:n];diff=int(np.count_nonzero(x.view('uint64')!=y.view('uint64')))
 # Even arbitrary other correspondences cannot repair dissimilar multisets.
 sorted_identical=np.sort(x).tobytes()==np.sort(y).tobytes()
 out.append(dict(left=r.left,right=r.right,n=n,raw_isomorphic=True,changed=diff,max_abs=max(abs(x-y)),sorted_charge_equal=sorted_identical))
 maps[r.left+' to '+r.right]=p
 print(out[-1],flush=True)
pd.DataFrame(out).to_csv('results/isomorphism.csv',index=False)
Path('results/mappings.json').write_text(json.dumps(maps,indent=2))

