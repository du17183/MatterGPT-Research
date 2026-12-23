"""Compare exact matching, local and graph distances on real endpoints and equivalence controls."""
from argparse import ArgumentParser
from collections import Counter, defaultdict
from itertools import combinations
import json
from pathlib import Path
from time import perf_counter

from ase.data import atomic_numbers
import networkx as nx
import numpy as np
from pymatgen.analysis.structure_matcher import StructureMatcher
from pymatgen.core import Structure
from pymatgen.io.ase import AseAtomsAdaptor
from scipy.optimize import linprog
from scipy.spatial.distance import cdist

from graph_and_decode_probes import write
from quality_reference import comp_key, descriptor


def contact_graph(s):
    nodes=[x.symbol for x in s.species]
    g=nx.Graph()
    g.add_nodes_from((i,{'element':el}) for i,el in enumerate(nodes))
    for i,neighbors in enumerate(s.get_all_neighbors(6.0)):
        n=sorted(neighbors,key=lambda x:x.nn_distance)
        if not n:
            continue
        reach=n[0].nn_distance*1.25
        for x in n:
            if x.nn_distance<=reach:
                g.add_edge(i,x.index)
    return g


def ged_label(graph):
    return nx.weisfeiler_lehman_graph_hash(graph,node_attr='element')


def collapse(s):
    g=contact_graph(s)
    paths=dict(nx.all_pairs_shortest_path_length(g))
    distances=np.full((len(s),len(s)),len(s),float)
    for i,r in paths.items():
        for j,val in r.items():
            distances[i,j]=val
    distances/=max(1,float(distances.max()))
    return ged_label(g),distances,np.asarray([atomic_numbers[x.symbol] for x in s.species])


def fgwd(a,b):
    ca,cb=a[1],b[1]
    m=(a[2][:,None]!=b[2][None,:]).astype(float)
    n,k=m.shape
    pa,pb=np.full(n,1/n),np.full(k,1/k)
    ap=np.concatenate((np.kron(np.eye(n),np.ones((1,k))),
                       np.kron(np.ones((1,n)),np.eye(k))))
    constraint=np.r_[pa,pb]
    const=(pa @ (ca**2) @ pa)+(pb @ (cb**2) @ pb)
    def objective(t):
        return .4*np.sum(t*m)+.6*(const-2*np.sum((ca @ t @ cb.T)*t))
    t=np.outer(pa,pb)
    for _ in range(100):
        grad=.4*m-2.4*(ca@t@cb.T)
        sol=linprog(grad.ravel(),A_eq=ap,b_eq=constraint,bounds=(0,None),method='highs')
        if not sol.success:
            raise RuntimeError(sol.message)
        d=sol.x.reshape(n,k)-t
        linear=float(np.sum(grad*d))
        quad=-1.2*np.sum((ca@d@cb.T)*d)
        step=float(np.clip(-linear/(2*quad),0,1)) if quad>0 else float(linear+quad<0)
        if abs(step*linear+step**2*quad)<1e-10:
            break
        t=t+step*d
    return float(max(0,objective(t)))


def endpoint_candidates(a):
    for folder in sorted(a.endpoints.glob("pool*")):
        n=0
        for receipt in sorted(folder.glob("draw*/receipt.json")):
            r=json.loads(receipt.read_bytes())
            p=receipt.parent/'before_relax.json'
            path=r['result']['cif']
            if r['result']['status']=='UNIQUE_CIF' and path and p.is_file():
                yield r['case'],Structure.from_dict(json.loads(p.read_bytes())),Structure.from_file(path)
                n+=1
            if n==3:
                break


def study(a,matcher):
    if not a.graph_only:
        from dscribe.descriptors import SOAP
        from dscribe.kernels import REMatchKernel
    samples=list(endpoint_candidates(a))
    if not a.graph_only:
        species=sorted({s.symbol for _,u,v in samples for s in v.species})
        soap=SOAP(species=species,periodic=True,r_cut=5,n_max=4,l_max=3,sigma=.45)
        kernel=REMatchKernel(metric='linear',alpha=.2,threshold=1e-7)
    cases=[]
    for cid,pre,post in samples:
        trans=post.copy()
        trans.translate_sites(list(range(len(post))),[.331,.07,-.18],frac_coords=True)
        cases.append((cid,'translated',post,trans))
        cases.append((cid,'before_after',pre,post))
    for (aid,_,x),(bid,_,y) in combinations(samples,2):
        if comp_key(x.composition)==comp_key(y.composition):
            cases.append((aid+';'+bid,'same_composition',x,y))
    outcomes=[]
    for cid,mode,x,y in cases:
        t=perf_counter()
        flag=matcher.fit(x,y) and matcher.fit(y,x)
        rematch=None
        if not a.graph_only:
            xsoap,ysoap=[soap.create(AseAtomsAdaptor.get_atoms(s)) for s in (x,y)]
            xsoap/=np.linalg.norm(xsoap,axis=1)[:,None].clip(1e-12)
            ysoap/=np.linalg.norm(ysoap,axis=1)[:,None].clip(1e-12)
            rematch=float(kernel.create([xsoap],[ysoap])[0,0])
        ga,gb=map(collapse,(x,y))
        outcomes.append(dict(case=cid,relation=mode,exact_match=flag,contact_signature_same=ga[0]==gb[0],
            rematch_similarity=rematch,fused_graph_ot=fgwd(ga,gb),seconds=perf_counter()-t))
    write(a.output/'034-036_metric_comparison.csv',outcomes)


def index_probe(a,matcher):
    groups=defaultdict(list)
    for r in json.loads(a.refs.read_bytes()):
        s=Structure.from_str(r['cif'],fmt='cif')
        groups[comp_key(s.composition)].append(s)
    output=[]
    for key,group in groups.items():
        if len(group)<2:
            continue
        profiles=np.asarray([descriptor(g) for g in group])
        for i,s in enumerate(group):
            shifted=s.copy()
            shifted.translate_sites(list(range(len(s))),[.317,-.21,.19],frac_coords=True)
            order=np.argsort(cdist(descriptor(shifted)[None],profiles)[0],kind='stable')
            baseline=np.arange(len(group))
            def search(indices):
                start=perf_counter()
                for l,k in enumerate(indices,start=1):
                    if matcher.fit(shifted,group[k]) and matcher.fit(group[k],shifted):
                        return l,perf_counter()-start
                raise AssertionError('translated original did not match')
            n,t=search(baseline)
            m,u=search(order)
            output.append(dict(composition=str(key),count=len(group),index=i,baseline_calls=n,ordered_calls=m,
                               baseline_s=t,ordered_s=u,top1_accepted=m==1))
    write(a.output/'033_index_positive_controls.csv',output)


if __name__=='__main__':
    p=ArgumentParser()
    for n in ('refs','endpoints','output'):
        p.add_argument(n,type=Path)
    p.add_argument('--graph-only',action='store_true')
    a=p.parse_args()
    a.output.mkdir(parents=True)
    match=StructureMatcher(ltol=.2,stol=.3,angle_tol=5,primitive_cell=True)
    study(a,match)
    index_probe(a,match)
    (a.output/'scope.json').write_text(json.dumps(dict(contact_graph='element-coloured 1st-shell contact adjacency, no integer voltage',
        soap=None if a.graph_only else 'DScribe periodic SOAP, unit vectors, linear REMatch',
        fgw='conditional gradient fused Gromov-Wasserstein with exact LP subproblems; local optimum',
        probe_33='shifted matched positive controls; descriptor can rank full exact comparison only'),indent=2)+'\n')
