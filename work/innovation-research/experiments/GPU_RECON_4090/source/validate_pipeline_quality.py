"""Check that scheduling reproduces the frozen geometry and D4 pool outcomes."""
import csv
import hashlib
import json
from pathlib import Path
import sys

root=Path(sys.argv[1])
p=root/"stage6_heterogeneous_pipeline"
reference=p/"staged"
def read(path):
    return json.loads(path.read_bytes())
rows=[]
for mode in ("best-barrier","overlap","bounded"):
    folder=p/mode
    for pool in sorted(folder.glob("pool_*")):
        if not (pool/"pipeline_result.json").exists():
            continue
        t=pool.name
        a,b=reference/t,pool
        probes=[read(x/"pipeline_result.json")["pools"][0] for x in (a,b)]
        gr=[]
        phases=[]
        for x in (a,b):
            case=read(x/"queue.json")
            phases.append([(r["request_id"],r["tape_sha"],r["status"],r["slices"]) for r in case])
            outputs=read(x/"evaluation/work/endpoint_records.json")
            for r in outputs:
                g=r["geometry"]
                if g["valid"]:
                    assert hashlib.sha256(Path(g["cif"]).read_bytes()).hexdigest()==g["cif_sha256"]
            gr.append({r["row_id"]:(r["geometry"]["status"],r["geometry"]["cif_sha256"]) for r in outputs})
        rows.append(dict(arm=mode,pool=t,target=probes[0]["target"],same_generation=phases[0]==phases[1],
                         same_p96_status=sum(gr[0][k][0]==gr[1][k][0] for k in gr[0]),
                         same_p96_cif_sha=sum(gr[0][k][1]==gr[1][k][1] for k in gr[0] if gr[0][k][1]),
                         reference_cif=sum(v[1] is not None for v in gr[0].values()),
                         identical_selected_ids=probes[0]["selected_ids"]==probes[1]["selected_ids"],
                         reference_unique=probes[0]["unique_reasonable"],candidate_unique=probes[1]["unique_reasonable"]))
if rows:
    with (root/"reports/pipeline_quality_pairs.csv").open("w") as stream:
        writer=csv.DictWriter(stream,fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
