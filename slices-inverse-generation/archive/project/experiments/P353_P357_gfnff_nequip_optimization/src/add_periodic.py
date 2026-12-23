"""Supplement the periodic probes with exact incidence invariants and boundary cases."""
from collections import Counter
import numpy as np
from ase import Atoms
from matscipy.neighbours import neighbour_list
from common353 import A,B,D,bench,captured,csvout
from pilot_nequip import eligible_graph

def main():
    out=[]
    inputs=[
        ("skew-beyond-one",[[0.,0.,0.],[.1,.2,.3]],[[5,0,0],[4.975,.8,0],[.2,.1,6]],(1,1,1)),
        ("large-shift",[[30.,0.,0.],[-32.3,1.2,.3]],[[5,0,0],[1,7,0],[.8,.1,6]],(1,1,1)),
        ("edge-inside",[[0.,0.,0.],[4.5-1e-13,0,0]],[[12,0,0],[0,12,0],[0,0,12]],(1,1,1)),
        ("on-cut",[[0.,0.,0.],[4.5,0,0]],[[12,0,0],[0,12,0],[0,0,12]],(1,1,1)),
        ("edge-out",[[0.,0.,0.],[4.5+1e-13,0,0]],[[12,0,0],[0,12,0],[0,0,12]],(1,1,1)),
    ]
    for name,pos,cell,pbc in inputs:
        a=Atoms("Si2",positions=pos,cell=cell,pbc=pbc)
        i,j,s=neighbour_list("ijS",pbc=a.pbc,cell=a.cell.array,positions=a.positions,cutoff=4.5)
        base=set(map(tuple,np.c_[i,j,s]))
        vals,amb=eligible_graph(a,4.5)
        cand=set(map(tuple,vals))
        out.append(dict(case_id=name,id="Q09",baseline_edges=len(base),candidate_edges=len(cand),set_equal=base==cand,
            max_native_shift=int(np.max(abs(s),initial=0)),cutoff_ambiguous=amb,
            fallback_required=amb>0,synthetic_only=True))
    csvout(D/"q09_periodic_boundary.csv",out)
    state_records=[]
    for c,t in captured("states"):
        pairs=0; pure=0;same=0
        for x,y in zip(t["states"],t["states"][1:]):
            pairs+=1
            p=np.asarray(x["positions"]);q=np.asarray(y["positions"])
            a=np.asarray(x["cell"]);b=np.asarray(y["cell"])
            if not np.array_equal(a,b):continue
            dz=(q-p)@np.linalg.inv(a);u=np.rint(dz)
            if np.array_equal(p,q):same+=1
            if np.max(np.abs(dz-u),initial=0.)<=2e-14 and np.any(u!=0):pure+=1
        state_records.append(dict(id="Q10",case_id=c["case_id"],stratum=c["stratum"],consecutive_pairs=pairs,
                            pure_nontrivial_periodic_wrap=pure,identical_position_and_cell=same,defined_pos_tolerance_frac=2e-14))
    csvout(D/"q10_native_wrap_opportunity.csv",state_records)
if __name__=="__main__":main()
