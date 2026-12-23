"""Independence and locality screens with the real frozen cell states."""
from collections import Counter
from pathlib import Path
import re
from zipfile import ZipFile
import numpy as np
from matscipy.neighbours import neighbour_list
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import shortest_path
from common353 import A,B,D,ROOT,CASE_DIR,csvout,read,put
from probe354 import atoms_from

def main():
    p=next((ROOT/"runtime/cache/nequip").glob("NequIP-OAM-S-*.pth"))
    with ZipFile(p) as z:
        files=[k for k in z.namelist() if k.endswith(".py")]
        layers={str(m) for k in files for m in re.findall(r"layer(\d+)_convnet\s*:\s*.*ConvNetLayer",z.read(k).decode(errors="replace"))}
    assert len(layers)==2
    rows=[];cross=[]
    for pack in read(B/"paired_states.json"):
        r=pack["case"];case=r["case_id"]
        tape=read(CASE_DIR/case/"inputs.json.gz")
        # Both branches are timestamped captures. Graph induced force support is
        # a conservative 2L bound when there is no nonlocal term.
        for k in ("first","last"):
            a=atoms_from(pack[k])
            i,j,s=neighbour_list("ijS",positions=a.positions,cell=a.cell.array,pbc=a.pbc,cutoff=4.5)
            connected=(len(i)>0)
            x=coo_matrix((np.ones(len(i)),(i,j)),shape=(len(a),len(a))).tocsr()
            d=shortest_path(x,directed=False,unweighted=True)
            sizes=(d<=2*len(layers)).sum(axis=1)
            rows.append(dict(case_id=case,id="Q13",state=k,n=len(a),edges=len(i),conv_layers=len(layers),
                atomic_force_bound=2*len(layers),min_halo=int(sizes.min()),max_halo=int(sizes.max()),
                possible_speedup_nodes=int((sizes<len(a)).sum()),powered_scope="false if additional nonlocal terms"))
            if k!="first":continue
            direct=[tuple(p)+tuple(t) for p,t in zip(tape["edges"],tape["images"],strict=True)]
            coeffs=set(direct)|{(b,a,-x,-y,-z) for a,b,x,y,z in direct}
            topo=Counter((a,b) for a,b,*_ in coeffs)
            geo=Counter(zip(map(int,i),map(int,j),strict=True))
            cc=tuple(np.array_equal(a.numbers,tape["atom_types"]) for a in [a])[0]
            cross.append(dict(case_id=case,id="Q18",n=len(a),match_native_atomic_id=cc,gnn_graph_edges=len(i),quotient_edges=len(coeffs),
                pair_image_multiplicity_equal=(topo==geo if cc else None),mismatch_l1=sum((topo-geo).values())+sum((geo-topo).values()) if cc else None))
    csvout(D/"q13_actual_halo.csv",rows)
    csvout(D/"q18_gauge_invariant_multiplicity.csv",cross)
if __name__=="__main__":main()
