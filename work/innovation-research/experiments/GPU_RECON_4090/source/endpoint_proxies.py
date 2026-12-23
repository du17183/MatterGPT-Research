"""Run frozen P0 and ALIGNN on candidate P96 CIFs, compare paired development proxies."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import csv
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess

p=argparse.ArgumentParser()
for name in ("experiment","reference","endpoints","out"):
    p.add_argument(name,type=Path)
a=p.parse_args()
a.out.mkdir(parents=True,exist_ok=False)
source=a.experiment/"stage6_heterogeneous_pipeline/g01-staged"
local=a.reference/".rebuild_local"
up=a.reference/"local_runs/run-fetch-resumed/assets/SLICES-v4.0.2"
force=next(a.reference.glob("recovery_assets/restored/experiments/P407_*/runtime/nequip/NequIP-OAM-L-*.pth"))
evals=next(a.reference.glob("recovery_assets/extracted/supplement/d4-alignn-*/experiments/P76_*/evaluators"))
script=local/"local-candidate-pool.py"
tmp=a.out/"evaluation/work"
tmp.mkdir(parents=True)
reference={}
p0={}
al={}
def jsonl(path):
    return [json.loads(x) for x in path.read_text().splitlines()]
for d in source.glob("pool_*"):
    w=d/"evaluation/work"
    for row in json.loads((w/"endpoint_records.json").read_bytes()):
        reference[row["request_id"]]=row
    for r in jsonl(w/"p0/predictions.jsonl"):
        p0[r["structure_sha256"]]=r
    for r in jsonl(w/"alignn/predictions.jsonl"):
        al[r["structure_sha256"]]=r
rows=[]
joined={}
for f in sorted(a.endpoints.glob("P481-*/receipt.json")):
    r=json.loads(f.read_bytes())
    if not r["stages"][0].get("gpu_endpoint_verified") or not r["result"]["cif"]:
        continue
    old=reference[r["case"]]
    data=r["result"]
    cif=Path(data["cif"])
    doc=cif.with_suffix(".json")
    new_hash=sha256(doc.read_bytes()).hexdigest()
    result=dict(old)
    result["geometry"]=dict(old["geometry"],cif=str(cif),cif_sha256=sha256(cif.read_bytes()).hexdigest(),
                            structure_json=str(doc),structure_sha256=new_hash, valid=data["status"]=="UNIQUE_CIF")
    rows.append(result)
    joined[r["case"]]=(old["geometry"]["structure_sha256"],new_hash,old["condition"]["formation_energy_per_atom"],
                       old["reference_gap"],bool(result["geometry"]["valid"]))
(tmp/"endpoint_records.json").write_text(json.dumps(rows,indent=2)+"\n")
if not rows:
    (a.out/"status.json").write_text(json.dumps(dict(status="NOT_RUN",reason="No substituted and readable P96 CIFs"))+"\n")
    raise SystemExit(0)
cmds={
    "p0":("bash","-c",'source "$1"; shift; exec python -B "$@"',"_",local/"activate-cpu.sh",
          script,"p0",a.out,"--upstream",up,"--model-l",force),
    "alignn":(a.reference/".venv-alignn/bin/python","-B",script,"alignn",a.out,"--evaluators",evals),
}
def call(item):
    name,command=item
    with (a.out/(name+".log")).open("w") as stream:
        subprocess.run(command,check=True,stdout=stream,stderr=subprocess.STDOUT,
                       env=dict(os.environ,CUDA_VISIBLE_DEVICES="",OPENBLAS_NUM_THREADS="1",OMP_NUM_THREADS="1"),
                       timeout=180)
with ThreadPoolExecutor(max_workers=2) as pool:
    list(pool.map(call,cmds.items()))
p1={r["structure_sha256"]:r for r in jsonl(tmp/"p0/predictions.jsonl")}
a1={r["structure_sha256"]:r for r in jsonl(tmp/"alignn/predictions.jsonl")}
output=[]
for case,(r0,r1,target,band,valid) in joined.items():
    if not valid:
        output.append(dict(case=case,status="INVALID"))
        continue
    row=dict(case=case,status="COMPLETE",p0_b3=p0[r0]["P0"],p0_gpu=p1[r1]["P0"],formation_target=target,
             eform_b3=al[r0]["eform"],eform_gpu=a1[r1]["eform"],gap_b3=al[r0]["gap"],gap_gpu=a1[r1]["gap"],
             gap_target=band)
    for suffix in ("b3","gpu"):
        row["eform_hit_"+suffix]=abs(row["eform_"+suffix]-target)<=.35
        row["gap_hit_"+suffix]=abs(row["gap_"+suffix]-band)<=.50
        row["joint_hit_"+suffix]=row["eform_hit_"+suffix] and row["gap_hit_"+suffix]
    output.append(row)
with (a.out/"paired_proxies.csv").open("w") as stream:
    writer=csv.DictWriter(stream,fieldnames=list(dict.fromkeys(k for r in output for k in r)))
    writer.writeheader()
    writer.writerows(output)
