"""Re-run the entire frozen P96 path with audited, per-case GPU Stage 2 terminal points."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import csv
import json
import os
from pathlib import Path
import subprocess
from time import perf_counter
from pymatgen.analysis.structure_matcher import StructureMatcher
from pymatgen.core import Structure

p=argparse.ArgumentParser()
for name in ("baseline","candidate","out","runner"):
    p.add_argument(name,type=Path)
p.add_argument("--limit",type=int,default=16)
a=p.parse_args()
a.out.mkdir(parents=True,exist_ok=False)
points=json.loads(a.candidate.read_bytes())
m=StructureMatcher(ltol=.2,stol=.3,angle_tol=5)
paths={}
for file in sorted(a.baseline.glob("pool_*/draw-*/receipt.json")):
    r=json.loads(file.read_bytes())
    if r.get("case") in points and r.get("result",{}).get("cif"):
        paths[r["case"]]=(file,r)
items=sorted(paths.items(),key=lambda pair:(not points[pair[0]]["internal_stop"],pair[0]))[:a.limit]

def evaluate(item):
    case,(file,raw)=item
    index=int(file.parent.name.split("-")[-1])
    pool=file.parent.parent
    out=a.out/case
    start=perf_counter()
    with (a.out/(case+".log")).open("w") as stream:
        proc=subprocess.run((a.runner,pool/"queue.json",out,"gpu_endpoint",str(index)),
            env=dict(os.environ,N14_PRE_RELAX="1",P96_GPU_STAGE2_POINTS=str(a.candidate)),
            check=False,stdout=stream,stderr=subprocess.STDOUT,timeout=180)
    elapsed=perf_counter()-start
    endpoint=out/"receipt.json"
    if proc.returncode or not endpoint.exists():
        return case,raw,None,elapsed
    return case,raw,json.loads(endpoint.read_bytes()),elapsed

def struct(filename):
    return Structure.from_dict(json.loads(Path(filename).read_bytes()))

with ThreadPoolExecutor(max_workers=4) as executor:
    samples=list(executor.map(evaluate,items))
rows=[]
for case,baseline,result,proc in samples:
    a0=baseline["result"]
    r=dict(case=case,baseline_wall_s=a0["wall_s"],process_probe_s=proc,
           baseline_cif=a0["cif"],baseline_objective=baseline["stages"][0]["f_end"])
    if result is None:
        r.update(outcome="PROCESS_FAILURE")
    else:
        z=result["result"]
        a1=result["stages"][0]
        r.update(outcome=z["status"],fallback=a1.get("fallback"),gpu_identity_verified=a1.get("gpu_fingerprint_verified"),
                 gpu_candidate_applied=a1.get("gpu_endpoint_verified"),candidate_wall_s=z["wall_s"],
                 candidate_cif=z["cif"],candidate_objective=a1.get("f_end"),native_pass=z["native_pass"],
                 graph_certificate_same=z["graph_cert_sha256"]==a0["graph_cert_sha256"],
                 topology_residual=z["diagnostics"].get("system_residual"),
                 collision=z["diagnostics"].get("geometry",{}).get("collision"),
                 relax_converged=z["diagnostics"].get("relax_converged"))
        if z["cif"]:
            r["cif_sha_same"]=z["cif_sha256"]==a0["cif_sha256"]
            r["structure_match"]=m.fit(Structure.from_file(a0["cif"]),Structure.from_file(z["cif"]))
            before=(Path(a0["cif"]).parents[2]/"before_relax.json")
            after=Path(z["cif"]).parents[2]/"before_relax.json"
            if before.exists() and after.exists():
                r["pre_relax_match"]=m.fit(struct(before),struct(after))
    rows.append(r)
with (a.out/"endpoint_comparison.csv").open("w") as stream:
    writer=csv.DictWriter(stream,fieldnames=list(dict.fromkeys(k for row in rows for k in row)))
    writer.writeheader()
    writer.writerows(rows)
