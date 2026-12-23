"""Additional frozen property-projection and evaluator repeatability checks."""
from collections import defaultdict
import json
import os
import sys
from time import monotonic
import numpy as np
from p146 import *

def audit_columns():
    import torch
    torch.set_num_threads(1)
    orig=torch.load(INIT["path"],map_location="cpu",weights_only=True)
    m=orig.get("model",orig)
    rows=[]
    for arm in sorted(HIST.glob("P14*/training/T*"))+sorted((DATA/"training").glob("*")):
        pos=sorted(arm.glob("step_*.pt"))
        if not pos:continue
        p=torch.load(pos[-1],map_location="cpu",weights_only=True)
        q=p["model"]
        for param in ("prop_nn.weight","prop_nn.bias","sym_nn.weight","type_emb.weight"):
            x=m[param].detach().double();y=q[param].detach().double()
            slices=(("formation_energy",x[:,0],y[:,0]),("band_gap",x[:,1],y[:,1])) if param=="prop_nn.weight" else (("all",x,y),)
            for name,a,b in slices:
                d=b-a
                rows.append(dict(arm=arm.name,scope="P145" if HIST in arm.parents else "P146",step=p["step"],parameter=param,
                  input_axis=name,total=a.numel(),updated=int(d.ne(0).sum()),absolute_l2=float(d.norm()),relative_l2=float(d.norm()/a.norm())))
    table(SEC["A"]/"per_projector_parameter_deltas.csv",rows)

def evaluator_jobs():
    from pymatgen.core import Structure
    q=next(ROOT.parent.glob("P76R_*"))/"provenance/evaluation_structures.jsonl"
    groups=defaultdict(list)
    from p141core import composition
    for a in map(json.loads,q.open()):
        if "D3" in a["cohort"]:groups[composition(a["formula"])].append(a)
    key=next(k for k in sorted(groups,key=lambda h:identity("P146 repeat|"+h)) if len(groups[k])>=2)
    folder=SEC["G"]/"replay2"
    folder.mkdir()
    records=[]
    for r in groups[key][:2]:
        p=folder/(r["material"]+".json");c=p.with_suffix(".cif")
        s=Structure.from_dict(r["structure"])
        save(p,r["structure"])
        s.to(filename=str(c))
        records.append(dict(material=r["material"],composition=key,source_identity=r["final_structure_sha256"],reference=r["recomputed_eform_eV_atom"],
             structure_json=str(p),structure_sha256=sha(p),cif=str(c),cif_sha256=sha(c)))
    save(folder/"jobs.json",records)

def repeat(kind):
    import torch
    assert os.environ["CUDA_VISIBLE_DEVICES"]==""
    folder=SEC["G"]/"replay2"
    rows=read(folder/"jobs.json")
    from property111 import init,p0
    import properties110
    start=monotonic()
    init(kind)
    z=[]
    for r in rows:
        for i in range(3):
            q=(p0 if kind=="p0" else properties110.job)(r)
            z.append(dict(material=r["material"],repeat=i,row=q))
    assert not torch.cuda.is_initialized()
    save(folder/f"{kind}_repeat.json",dict(sequence=z,wall_seconds=monotonic()-start))

if __name__=="__main__":
    locals()[sys.argv[1]](*sys.argv[2:])
