"""Trace eligibility and exact historical source rows without unsealing holdouts."""
import csv
from collections import Counter, defaultdict
import hashlib
from pathlib import Path
import numpy as np
from value_data153 import features
from core158 import EXP, P153, P, HD, SEC, csv_rows, gzip_rows, read, save, sha, table

s=SEC[154]
a=HD/"dataset_A_snapshot.jsonl.gz"
snap=list(gzip_rows(a))
n05=P153/"N05_identifiability_active_learning/Data_Manifest.csv"
hist=list(csv_rows(n05))
assert {x["id"] for x in hist}<={r["id"] for r in snap}
old={x["comp"] for x in hist}
anchor=defaultdict(set)
for row in hist:
    anchor[row["split"]].add(row["comp"])
paired=list(csv_rows(P153/"N05_identifiability_active_learning/paired_label_efficiency.csv"))
stats=[]
detail=[]
valid_path=EXP.parent
for name in ("SLICES","MatterGPT"):
    for split in ("train","val","test"):
        p=valid_path/f"repositories/{name}/data/mp20/{split}.csv"
        rows=list(csv_rows(p))
        rs={int(r["source_cif_row"]):r for r in snap if r["source_cif_path"]==f"repositories/SLICES/data/mp20/{split}.csv"}
        for j,r in rs.items():
            assert r["material"]==rows[j]["material_id"]
            assert r["cif_sha"]==hashlib.sha256(rows[j]["cif"].encode()).hexdigest()
        excluded=range(len(rows))
        residual=[j for j in excluded if j not in rs]
        stats.append(dict(path=str(p),sha256=sha(p),rows=len(rows),exact_rows_in_A=len(rs),not_in_A=len(residual)))
        if name=="SLICES":
            for j in residual:
                r=rows[j]
                detail.append(dict(split=split,source_row=j,material=r["material_id"],
                    cif_sha256=hashlib.sha256(r["cif"].encode()).hexdigest(),
                    admission="NO_NEW_CERTIFIED_ENDPOINT: frozen A exclusion"))
snapg=defaultdict(list)
for r in snap:
    if r["composition"] not in old:
        snapg[r["composition"]].append(r)
singles=[r for rs in snapg.values() for r in rs]

codec={x["id"]:x for x in gzip_rows(P153/"data/codec_rows.jsonl.gz")}
multi_groups=[]
uncounted=[]
for comp, rs in snapg.items():
    if len({r["cif_sha"] for r in rs})<2:continue
    subset=[codec[x["id"]] for x in rs]
    source=sorted(subset,key=lambda x:__import__("hashlib").sha256(("N05 anchor|"+x["cif_sha"]).encode()).hexdigest())
    pairs=[(u,v) for i,u in enumerate(source) for v in source[:i] if u["split"]==v["split"] and u["cif_sha"]!=v["cif_sha"]]
    usable=sum(np.linalg.norm(features(u)[1]-features(v)[1])>0 for u,v in pairs)
    if usable:uncounted.append(comp)
    multi_groups.append(dict(comp=comp,rows=len(rs),same_split_distinct_cif_pairs=len(pairs),
                             graph_feature_distinguishable_pairs=usable))

ext=P[116]/"data/source"
extra=[dict(path=str(p),sha256=sha(p),bytes=p.stat().st_size) for p in sorted(ext.glob("page_*.json"))]
assert len(stats)==6 and all(a["sha256"]==b["sha256"] for a,b in zip(stats[:3],stats[3:]))
assert not uncounted, uncounted
assert len({r["split"] for r in hist})==3
table(s/"Data_Manifest.csv",stats)
table(s/"Unadmitted_Raw_Rows.csv",detail)
table(s/"Alternative_Source_Identity.csv",extra)
table(s/"Unseen_Within_Release_Multicif_Screen.csv",multi_groups)
save(s/"eligibility.json",dict(known_label_source_tags=Counter(r["calculation"] for r in snap),
    cohort_count=Counter(r["split"] for r in snap),eligible_new_multirow_groups=len(uncounted),
    nonhistorical_groups=len(snapg),nonhistorical_rows=len(singles),excluded_multicif_groups=len(multi_groups),excluded_raw_rows=len(detail),
    historical_labeled_variants=len(hist),historical_groups={k:len(v) for k,v in anchor.items()},
    matching_release_files=3,alt_source_files=len(extra),
    historical_results=paired,author_dashboard="P146 Final roster intentionally unopened",status="DATA_BLOCKED"))
