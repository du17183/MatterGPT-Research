"""Report broader E3 tolerance sensitivity and geometric distances on known E2 pairs."""
from scipy.linalg import eigvalsh
from geometry_data120 import *
from pymatgen.util.coord import pbc_shortest_vectors

def closest(s):
    matrix=s.lattice.get_lll_reduced_lattice().matrix
    d=max(np.linalg.norm(x) for x in matrix)
    for x in itertools.product(range(-2,3),repeat=3):
        if any(x):d=min(d,np.linalg.norm(np.asarray(x)@matrix))
    if len(s)>1:
        d2=np.linalg.norm(pbc_shortest_vectors(s.lattice,s.frac_coords,s.frac_coords),axis=-1)
        d2[np.diag_indices(len(s))]=np.inf
        d=min(d,d2.min())
    return float(d)

def main():
    source,_=roster()
    index={r["label_sha"]:r["cif"] for r in source}
    pairs=rows(H/"data/e2_geometry_pairs.csv")
    m=StructureMatcher(ltol=.2,stol=.3,angle_tol=5,primitive_cell=True,scale=False,
                        attempt_supercell=False,comparator=ElementComparator())
    fitted=[]
    for p in pairs:
        a=Structure.from_str(index[p["a_label"]],fmt="cif")
        b=Structure.from_str(index[p["b_label"]],fmt="cif")
        aa=a.lattice.get_niggli_reduced_lattice().matrix
        bb=b.lattice.get_niggli_reduced_lattice().matrix
        da=sorted(np.linalg.norm(aa,axis=1))
        db=sorted(np.linalg.norm(bb,axis=1))
        va=a.volume/len(a);vb=b.volume/len(b)
        aaf=aa/(abs(np.linalg.det(aa))**(1/3));bbf=bb/(abs(np.linalg.det(bb))**(1/3))
        d=float(np.linalg.norm(np.log(eigvalsh(aaf@aaf.T,bbf@bbf.T))))
        match,asym=pair(a,b,m)
        fitted.append(dict(a=p["a"],b=p["b"],same_header=p["same_header"],
                           loose_match=match,loose_asym=asym,pbc_shortest_delta_A=abs(closest(a)-closest(b)),
                           log_volume_atom_delta=abs(math.log(va/vb)),reduced_basis_lengths_delta_A=float(np.linalg.norm(np.subtract(da,db))),
                           reduced_cell_shape_metric=d))
    emit(H/"data/e2_geometry_sensitivity.csv",fitted)
    save(H/"data/sensitivity.json",dict(pairs=len(fitted),loose_match=sum(r["loose_match"] for r in fitted),
       loose_same_header=sum(r["loose_match"] and r["same_header"]=="True" for r in fitted),
       reduced_metric_note="Niggli-coordinate diagnostic; unstable near degenerate reduced bases; not a quotient metric",
       medians={k:float(np.median([r[k] for r in fitted])) for k in fitted[0] if k.endswith("_A") or k.endswith("_delta") or k.endswith("_metric")}))
if __name__=="__main__":main()
