"""Use an exact rational fallback for ambiguous periodic cutoff comparisons."""
from argparse import ArgumentParser
from fractions import Fraction
import json
from pathlib import Path

import numpy as np
from pymatgen.core import Structure
from graph_and_decode_probes import write


def rational_decision(a,b,shift,cell,cutoff):
    f=[Fraction(float(y))-Fraction(float(x))+int(z) for x,y,z in zip(a,b,shift)]
    q=[sum(f[i]*Fraction(float(cell[i,j])) for i in range(3)) for j in range(3)]
    return sum(x*x for x in q)<Fraction(cutoff)**2


def adaptive_decision(a,b,shift,cell,cutoff):
    f=(b-a)+shift
    q=f@cell
    candidate=q@q-cutoff*cutoff
    # Conservative factor relative to standard double precision gamma bounds
    # for two additions, length-three products and sums, and subtraction.
    eps=np.finfo(np.float64).eps
    coeff=(np.abs(a)+np.abs(b)+np.abs(shift))@np.abs(cell)
    upper=64*eps*(float(coeff@coeff)+cutoff*cutoff)
    if abs(candidate)>upper:
        return candidate<0,False,candidate,upper
    return rational_decision(a,b,shift,cell,cutoff),True,candidate,upper


def main():
    p=ArgumentParser()
    p.add_argument('reconstruction',type=Path)
    p.add_argument('output',type=Path)
    a=p.parse_args()
    a.output.mkdir(parents=True)
    rows=[]
    for folder in sorted(a.reconstruction.glob('pool*')):
        p=next(iter(sorted(folder.glob('draw*/before_relax.json'))))
        s=Structure.from_dict(json.loads(p.read_bytes()))
        x=s.frac_coords
        cell=s.lattice.matrix
        cutoff=4.5
        i,j,image,dist=s.get_neighbor_list(cutoff+.2)
        nearest=np.argsort(abs(dist-cutoff),kind='stable')[:32]
        for k in nearest:
            u,v,t=i[k],j[k],image[k].astype(int)
            scales=[('recorded',1.)]
            if k==nearest[0]:
                center=cutoff/float(dist[k])
                near=center
                low=[center]
                high=[center]
                for _ in range(4):
                    low.append(np.nextafter(low[-1],-np.inf))
                    high.append(np.nextafter(high[-1],np.inf))
                scales+= [('boundary_replay',float(z)) for z in (*low,*high[1:])]
            for label,lamb in scales:
                metric=cell*lamb
                robust,fallback,delta,bound=adaptive_decision(x[u],x[v],t,metric,cutoff)
                truth=rational_decision(x[u],x[v],t,metric,cutoff)
                assert robust==truth
                rows.append(dict(case=f'{folder.name}-{p.parent.name}',test=label,i=u,j=v,
                     scaling=lamb,float_accept=delta<0,num_bound=bound,num_delta=delta,exact_fallback=fallback,verified=robust==truth))
    write(a.output/'046_cutoff_predicate.csv',rows)
    (a.output/'scope.json').write_text(json.dumps(dict(cutoff_A=4.5,comparison='strict less-than',
        domain='well-scaled reconstructed coordinates and cells; finite binary64 inputs',
        boundary='numerical stress from selected real periodic edges with rescaled cells; not a physical supercell generation run'),
        indent=2)+'\n')


if __name__=="__main__":
    main()
