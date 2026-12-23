"""List identity-population counts for the audited, nonmerging E3 groups."""
from collections import Counter,defaultdict
from geometry_data120 import H,emit,rows
groups={r["e2"]:r for r in rows(H/"data/e2_geometry_groups.csv")}
mode=Counter((r["e2"],r["label_sha"]) for r in rows(H/"data/roster.csv"))
groups_by=defaultdict(list)
for (g,h),cnt in mode.items():
    groups_by[g].append((h,cnt))
    assert h
pairs=[]
hist=defaultdict(Counter)
for g, entries in groups_by.items():
    group=groups[g];comp=group["composition"]
    assert len(entries)==int(group["geometry_clusters"])
    assert sum(n for h,n in entries)==int(group["cifs"])
    for j,(h,c) in enumerate(sorted(entries)):
        pairs.append(dict(e2=g,e3_mode=f"{g}/{j}",label_sha=h,source_rows=c,composition=comp,fold=group["fold"]))
    d=hist[comp];d["E2_classes"]+=1;d["E3_modes"]+=len(entries);d["rows"]+=sum(n for h,n in entries)
emit(H/"data/geometry_modes.csv",pairs)
emit(H/"data/composition_distribution.csv",[dict(composition=k,**v) for k,v in hist.items()])
