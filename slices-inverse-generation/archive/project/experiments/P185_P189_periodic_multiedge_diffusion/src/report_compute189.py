"""Training curves and device-time ledger, independent of experimental outcomes."""
import csv
import json
from pathlib import Path
import re
from data189 import ROOT,OLD,write_csv,sha
import numpy as np
from scipy.stats import norm

arms=("M0","C1","C2_random","C3_periodic")
p=ROOT/"P186_structured_corruption"
whole=[]
judge=[]
for arm in arms:
    home=ROOT/"data"/"training"/f"{arm}_18501"
    cfg=json.loads((home/"config.json").read_text())
    for raw in (home/"updates.jsonl").open():
        r=json.loads(raw)
        if r["checkpoint"]:
            assert Path(r["checkpoint"]).is_file()
        common=dict(arm=arm,seed=cfg["seed"],stage=r["stage"],step=r["step"],loss=r["optim_loss"],
            seen_in_phase=r["seen_in_phase"],params=cfg["params"],wall_s=r["wall_s"],gradient_norm=r["gradient_norm"],
            peak_allocated_bytes=r["gpu_allocated"],checkpoint=r["checkpoint"],
            checkpoint_sha256=sha(Path(r["checkpoint"])) if r["checkpoint"] else "")
        whole.append(common|r["metrics"])
        for corr,metrics in r["common_corruption"].items():
            judge.append(common|dict(corruption=corr)|metrics)
write_csv(p/"P186_Training_Curves.csv",whole)
write_csv(p/"P186_Denoising_Results.csv",judge)
write_csv(ROOT/"P189_Training_Learning_Curves.csv",whole)
series=[]
for q in sorted((ROOT/"logs").glob("*.host.log")):
    s=q.read_text()
    p0=re.search(r"(?m)^hold_start=([0-9.]+)$",s)
    if not p0:
        continue
    p1=re.search(r"(?m)^hold_end=([0-9.]+)$",s)
    if not p1:
        raise RuntimeError(f"ongoing lease: {q}")
    card=re.findall(r"(?m)^(GPU-[-0-9a-f]+), 4 MiB",s)
    if len(card)!=1:
        matches=re.findall(r"(?m)^(GPU-[-0-9a-f]+), \d+ MiB",s)
        assert len(matches)==1, q
        card=matches
    uuid=card[0]
    index=re.search(rf"(?m)^(\d+), {uuid},",s)[1]
    elapsed=float(p1[1])-float(p0[1])
    phase=q.name.removesuffix(".host.log")
    series.append(dict(stage=phase,host="compute-1",GPU=int(index),UUID=uuid,held_seconds=elapsed,GPU_hours=elapsed/3600))
write_csv(ROOT/"data"/"GPU_Ledger.csv",series)
previous=list(csv.DictReader((OLD/"P184_Independent_Generation_Results.csv").open()))
by={(r["arm"],r["target"]):float(r["unique"]) for r in previous}
z=np.array([by["B6",t]-by["B1",t] for a,t in by if a=="B1"])
sd=z.std(ddof=1)
pwr=[]
for n in (64,128,256,512):
    for delta in (.03,.05,.10):
        for name,alpha in (("unadjusted",.05),("four_comparisons",.05/4)):
            q=norm.ppf(1-alpha/2)
            needed=int(np.ceil(((q+norm.ppf(.8))*sd/delta)**2))
            m=delta*np.sqrt(n)/sd
            power=1-norm.cdf(q-m)+norm.cdf(-q-m)
            pwr.append(dict(n=n,delta=delta,historical_SD=sd,alpha_rule=name,alpha=alpha,power=power,needed_80=needed,
                         assumption="P184 B6/B1 paired routing variance transfers approximately; normal planning only"))
write_csv(ROOT/"P189_independent_validation/P189_Planning_Power.csv",pwr)
