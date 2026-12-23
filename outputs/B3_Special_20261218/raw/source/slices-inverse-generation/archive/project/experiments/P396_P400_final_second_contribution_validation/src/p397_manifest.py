from collections import defaultdict
from pathlib import Path
import json
from p400_common import OUT,EX,key,put,read,sha

h=EX/"P348_P352_structure_aware_differentiation"
d=read(h/"manifests/reserved64.json")
w=read(h/"manifests/p351_run_lock.json")["roster"]
rows=[]
for phase,source in ("prior_dev",w),("historical64",d):
    for v in source:
        rows.append(dict(id=v["case_id"],raw=v["raw"],seed=v["seed"],index=v["index"],eligible=True,
                        stratum=v["stratum"],kind=phase,n=v["n"]))
by=defaultdict(list)
for r in rows:
    by[r["stratum"]].append(r)
sel=[]
for k in ("fast","slow","failure"):
    b=sorted((x for x in by[k] if x["kind"]=="prior_dev"),key=lambda y:key("p397:"+y["id"]))[:5]
    sel.extend(b)
put(OUT/"manifests/p397_jobs.json",sel)
put(OUT/"manifests/p397_historical64.json",[x for x in rows if x["kind"]=="historical64"])
