"""P124 read-only provenance and shared mathematical utilities."""
from pathlib import Path
import gzip
import json
import sys
import time

import numpy as np

ROOT=Path(__file__).resolve().parents[1]
P123=ROOT.parent/"P123_periodic_multi_edge_audit"
sys.path.insert(0,str(P123/"src"))
from edges123 import AMFR,DXL,I01,NATIVE,Graph,composition,digest,effective,emit,equivalent,native_unique,normalized,parse_raw,records,reverse,sha_file
sys.path.insert(0,str(ROOT.parent/"P121_periodic_geometry_pilots/src"))
SIX=DXL/"experiments/20261121_compute-1_sli2cry_p6"
INPUT=SIX/"profiling/solver_inputs.jsonl.gz"
sys.path.insert(0,str(SIX/"src"))
from geometry import GeometryObjective

def journal(p):
    opener=gzip.open if p.suffix==".gz" else open
    with opener(p,"rt") as f:return [json.loads(x) for x in f if x.strip()]

def save(p,obj):
    p.write_text(json.dumps(obj,ensure_ascii=False,allow_nan=False,indent=2)+"\n")

def load(p):return json.loads(p.read_text())

def split_edges(edges):
    ep=np.array([(i,j) for i,j,t in edges],dtype=int).reshape(-1,2)
    t=np.array([t for i,j,t in edges],dtype=int).reshape(-1,3)
    return ep,t

def geom(f,e,t):
    return f[e[:,1]]-f[e[:,0]]+t

def sw(f,e,t,k):
    return f+k,t+k[e[:,0]]-k[e[:,1]]

def scale_quantiles(vals):
    return np.quantile(vals,[0.,.25,.5,.75,1.]).tolist() if len(vals) else []

def spd(h):
    return h@h.T

def reference_chart(source,row,graph):
    from pymatgen.core import Structure
    from structure121 import extract,transfer
    crystal=Structure.from_str(source["ref_cif"],fmt="cif",primitive=False)
    g=extract(crystal)
    proof=equivalent(g,graph,candidate_cap=20000,map_cap=3000)
    if proof.verdict!="EQUAL":raise ValueError(f"frozen chart cannot rebind {row['id']}: {proof.verdict}")
    f,h=transfer(crystal.frac_coords,crystal.lattice.matrix,g,graph,proof)
    if not np.allclose(spd(h),spd(np.asarray(row["HY"])),atol=1e-8,rtol=0):
        raise ValueError(f"reference metric changed: {row['id']}")
    return f,h,crystal
