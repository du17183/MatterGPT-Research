"""Document CIF coordinate and lattice differences without a new energy call."""
from functools import lru_cache
import numpy as np
from pymatgen.core import Structure
from pathlib import Path
from p400_common import OUT,csvrows,read,table

@lru_cache(maxsize=256)
def cif(path):
    return Structure.from_file(path)

def audit(which,results_name,output_name):
    root=next(OUT.glob(f"P{which}_*"))
    out=[]
    for r in csvrows(root/f"P{which}_{results_name}.csv"):
        path=r["receipt"]
        y=read(path)
        ref=Path(path).parents[1]/r["reference"]/"receipt.json"
        if not ref.exists() and "p402_micro_corrected" in ref.parts:
            ref=Path(str(ref).replace("/raw/p402_micro_corrected/","/raw/p402/"))
        x=read(ref)
        if x["status"]!="UNIQUE_CIF" or y["status"]!="UNIQUE_CIF":
            out.append(dict(case=r["case"],arm=r["arm"],ref=r["reference"],status="PAIR_WITHOUT_TWO_CIFS"))
            continue
        a,b=cif(x["cif"]),cif(y["cif"])
        l1,l2=a.lattice.matrix,b.lattice.matrix
        order=[s.species for s in a]==[s.species for s in b]
        d=None
        if order:
            f=b.frac_coords-a.frac_coords
            # Input order difference with a componentwise wrap. Only an audit
            # of representation; the strict matcher accounts for symmetry.
            d=(f-np.rint(f))@l1
        out.append(dict(case=r["case"],arm=r["arm"],ref=r["reference"],status="TWO_CIFS",
            ordered_species_same=order,
            lattice_component_frobenius_A=float(np.linalg.norm(l2-l1)),
            max_registered_coordinate_delta_A=float(np.linalg.norm(d,axis=1).max(initial=0.)) if d is not None else None,
            rms_registered_coordinate_delta_A=float(np.sqrt(np.sum(d*d)/len(d))) if d is not None and len(d) else None,
            cif_ref=x["cif"],cif_candidate=y["cif"],match=r.get("match"),matched_normalized_rms=r.get("normalized_rms"),
            force_delta_eV_A=r.get("force_difference"),shas_equal=x["cif_sha"]==y["cif_sha"]))
    table(root/f"P{which}_{output_name}.csv",out)

audit(402,"Final_Geometry_Results","CIF_Coordinate_And_Lattice_Deltas")
audit(405,"Geometry_Results","CIF_Coordinate_And_Lattice_Deltas")
