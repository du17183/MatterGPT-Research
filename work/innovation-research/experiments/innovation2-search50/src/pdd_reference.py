"""PDD/earth mover's distance ranking on composition-filtered real CIF references."""
from argparse import ArgumentParser
from collections import defaultdict
import json
from pathlib import Path
from time import perf_counter
import warnings

import numpy as np
from pymatgen.analysis.structure_matcher import StructureMatcher
from pymatgen.core import Structure
from scipy.optimize import linprog
from scipy.spatial.distance import cdist
from graph_and_decode_probes import write
from quality_reference import comp_key


def pdd(s,k):
    radius=4.
    while radius<=32:
        nbrs=s.get_all_neighbors(radius)
        if min(map(len,nbrs))>=k:
            return np.asarray([sorted(x.nn_distance for x in line)[:k] for line in nbrs])
        radius*=2
    raise ValueError('neighbor shell bound unavailable')


def emd(a,b):
    order_a=np.lexsort(a.T)
    order_b=np.lexsort(b.T)
    if a.shape==b.shape and np.max(abs(a[order_a]-b[order_b]))<1e-8:
        return 0.
    cost=cdist(a,b,metric='chebyshev')
    n,m=cost.shape
    constraints=np.concatenate((np.kron(np.eye(n),np.ones((1,m))),np.kron(np.ones((1,n)),np.eye(m))))
    result=linprog(cost.ravel(),A_eq=constraints,b_eq=np.r_[np.full(n,1/n),np.full(m,1/m)],bounds=(0,None),method='highs')
    if not result.success:
        raise RuntimeError(result.message)
    return float(result.fun)


def candidate_search(s,pool,order,sm):
    start=perf_counter()
    for n,i in enumerate(order,start=1):
        r=pool[i]
        if sm.fit(s,r) and sm.fit(r,s):
            return n,i,perf_counter()-start
    return len(pool),None,perf_counter()-start


def main():
    p=ArgumentParser()
    p.add_argument('reference',type=Path)
    p.add_argument('output',type=Path)
    a=p.parse_args()
    a.output.mkdir(parents=True)
    warnings.filterwarnings('ignore',message='Issues encountered while parsing CIF')
    groups=defaultdict(list)
    for raw in json.loads(a.reference.read_bytes()):
        s=Structure.from_str(raw['cif'],fmt='cif')
        groups[comp_key(s.composition)].append(s)
    sm=StructureMatcher(primitive_cell=True,attempt_supercell=False)
    rows=[]
    rng=np.random.default_rng(48099035)
    for key,group in groups.items():
        if len(group)<2:
            continue
        warm=perf_counter()
        dist_ref=[pdd(s,16) for s in group]
        build=perf_counter()-warm
        for j,s in enumerate(group):
            for variant in ('repeat_cell','small_perturbation'):
                alt=s.copy()
                if variant=='repeat_cell':
                    alt.make_supercell([2,1,1])
                else:
                    delta=rng.normal(0,.02,size=(len(alt),3))
                    for idx,d in enumerate(delta):
                        alt.translate_sites([idx],d,frac_coords=False,to_unit_cell=True)
                t=perf_counter()
                d=pdd(alt,16)
                ranked=np.argsort([emd(d,r) for r in dist_ref],kind='stable')
                ranking=perf_counter()-t
                n,found,base_time=candidate_search(alt,group,range(len(group)),sm)
                m,nf,pt=candidate_search(alt,group,ranked,sm)
                assert (found is None)==(nf is None)
                rows.append(dict(composition=str(key),size=len(group),index=j,variant=variant,matched=found is not None,
                    first_pdd_confirmed=m==1 and nf is not None,checks_exhaustive=n,checks_pdd=m,
                    index_start_s=build,ranking_s=ranking,matching_s=pt,total_pdd_s=ranking+pt,total_linear_s=base_time))
    write(a.output/'033_pdd_ranking.csv',rows)
    (a.output/'scope.json').write_text(json.dumps(dict(cutoff='radius adapted to include 16 closest periodic images per site',
        distance='Chebyshev per row, LP optimal transport between uniform motif weights',strict='PDD orders calls to exact two-way structure matcher, no candidate pruned',
        queries=len(rows)),indent=2)+'\n')


if __name__=="__main__":
    main()
