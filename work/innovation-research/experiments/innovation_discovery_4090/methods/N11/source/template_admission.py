"""Development-only structural template retrieval and native coverage admission."""
from collections import Counter,defaultdict
import csv
from itertools import permutations
import json
from pathlib import Path
import sys
from time import perf_counter
from pymatgen.core import Element

repo,e,up=map(Path,sys.argv[1:])
sys.path.insert(0,str(up/"src"))
from slices.core import SLICES
parser=SLICES(graph_method="econnn",relax_model="none")
numbers={str(a):a.Z for a in Element}
seen=list(csv.DictReader((e/"Data_Split_Overlap_Audit.csv").open()))
data=repo/"recovery_assets/restored/data/splits"
all_train=list(csv.DictReader((data/"train.csv").open()))
q=json.loads((e/"datasets/development_queue.local.json").read_text())

def split(raw):
    ts=raw.split()
    i=next(i for i,t in enumerate(ts) if t in numbers)
    j=next(j for j in range(i,len(ts)) if ts[j] not in numbers)
    return ts[:i],ts[i:j],ts[j:]
lookup=defaultdict(list)
for r in seen:
    if r["allow_retrieval"]!="True":
        continue
    s=all_train[int(r["index"])]
    hd, atoms, graph=split(s["SLICES"])
    c=Counter(atoms)
    if len(c)<=4 and len(atoms)<=12:
        lookup[tuple(sorted(c.values()))].append((r,c,atoms,graph))
rows=[]
for target in q:
    h,atoms,g=split(target["raw"])
    target_cnt=Counter(atoms)
    preferences=[[],[]]
    for donor,c,don_atoms,graph in lookup[tuple(sorted(target_cnt.values()))]:
        if donor["composition"]==target["composition"] or donor["screening_family"]==target["screening_family"]:
            continue
        map_candidates=[]
        for assignment in permutations(target_cnt):
            if any(c[s]!=target_cnt[t] for s,t in zip(c,assignment)):
                continue
            cost=sum(abs(numbers[s]-numbers[t])*c[s] for s,t in zip(c,assignment))/len(atoms)
            map_candidates.append((cost,dict(zip(c,assignment))))
        cost,mapping=min(map_candidates,key=lambda pair:pair[0])
        remap=" ".join(h+[mapping[i] for i in don_atoms]+graph)
        score=cost+3.*abs(float(donor["property"])-target["property"])+int(donor["phase"]!=target["phase"])
        preferences[0].append((cost,donor["structure_group"],remap))
        preferences[1].append((score,donor["structure_group"],remap))
    for name,pref in zip(("composition_cost","joint_property_cost"),preferences):
        tick=perf_counter()
        if pref:
            score,donor,template=min(pref)
            admit=bool(parser.check_SLICES(template,strategy=4,dupli_check=False))
        else:
            score=donor=None
            admit=False
        rows.append(dict(case=target["structure_group"],composition=target["composition"],arm=name,candidates=len(pref),
                         chosen_donor=donor,cost=score,native_admitted=admit,wall_s=perf_counter()-tick))
out=e/"pilot/n11"
out.mkdir(exist_ok=True)
with (out/"template_admission.csv").open("w") as fp:
    w=csv.DictWriter(fp,list(rows[0]))
    w.writeheader()
    w.writerows(rows)
