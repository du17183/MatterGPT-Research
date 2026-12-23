"""Measure batch-one controller cost, including transfers and scalar decision."""
import csv
import json
from pathlib import Path
import sys
from time import perf_counter,process_time

import numpy as np
import torch
from policy import load_policy

p=Path(sys.argv[1])
assert torch.cuda.is_available()
torch.set_num_threads(1)
states=[]
for doc in sorted((p/"datasets/counterfactual").glob("c*.json")):
    states.extend([x for x in json.loads(doc.read_text()) if x["split"]=="D_cal"])
assert states
feat=[np.asarray(r["features"][-r["history_len"]:]) for r in states[:128]]
rows=[]
for model in ("MLP","GRU","Transformer"):
    ref=[]
    for device in ("cpu","cuda"):
        file=p/"models"/"portable"/f"{model}_46602.pt"
        if not file.exists():
            file=p/"models"/f"{model}_46602.pt"
        fn=load_policy(file,device)
        for x in feat[:5]:
            fn(x)
        t0,c0=perf_counter(),process_time()
        vals=[]
        times=[]
        for x in feat:
            tick=perf_counter()
            vals.append(fn(x))
            times.append(perf_counter()-tick)
        if device=="cpu":
            ref=vals.copy()
        result=dict(model=model,device=device,queries=len(feat),wall_s=perf_counter()-t0,
                    cpu_s=process_time()-c0,median_s=float(np.median(times)),p95_s=float(np.quantile(times,.95)),
                    same_decisions_as_cpu=sum(a==b for a,b in zip(vals,ref)))
        rows.append(result)
        print(json.dumps(result),flush=True)
with (p/"models/inference_devices.csv").open("w") as f:
    writer=csv.DictWriter(f,list(rows[0]))
    writer.writeheader()
    writer.writerows(rows)
