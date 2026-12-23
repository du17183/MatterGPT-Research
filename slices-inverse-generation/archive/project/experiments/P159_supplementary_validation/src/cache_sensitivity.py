"""Same-H20, same-wrapper performance with explicit target memo warmth."""
from types import SimpleNamespace
import hashlib
import json
import sys
import numpy as np

from core159 import ROOT, MAN, read, save, table, sha
from dec import arm_resources
from run import locks, panel, gen, release_model
from codecs153 import C2
from mask30 import Masks
from resources import guard

assert sha(MAN/"s4_cache_sensitivity.md")==((MAN/"s4_cache_sensitivity.sha256").read_text().split()[0])
dest=ROOT/"S4_h20_inference"
g=guard(sys.argv[1])
m=locks()
targets=read(MAN/"S4_panel.json")
dummy=panel()[8]
assert dummy["target_id"] not in {t["target_id"] for t in targets}
rng=np.random.default_rng(1595408)
result=[]
for trial in range(5):
    for arm in rng.permutation(("E1C","BWC","E2")):
        obj=arm_resources(arm,m[arm],"cuda")
        gen(obj,m[arm],arm,dummy,8,"P159S scoped preload",g)
        if obj[1] is None:
            obj=(obj[0],SimpleNamespace(masks=Masks(C2)),*obj[2:])
        else:
            obj[1].memo.clear()
            obj[1].masks.cache.clear()
        reference={}
        for state in ("cold_support","hot_exact_support"):
            for t in targets:
                g.check()
                rows,timing=gen(obj,m[arm],arm,t,8,"P159S S4 fixed tape",g,compact=False)
                key=t["target_id"]
                code=hashlib.sha256(json.dumps([(x["token_ids"],x["terminal"],x["tape_sha256"]) for x in rows]).encode()).hexdigest()
                if state=="cold_support":
                    reference[key]=code
                else:
                    assert code==reference[key], (arm,key,trial)
                result.append(dict(arm=arm,trial=trial,support_state=state,target=key,output_sha256=code,**timing))
        release_model(obj)
    table(dest/f"Cache_Sensitivity_Round_{trial+1}.csv",[r for r in result if r["trial"]==trial])
    print("S4 support-cache rounds",trial+1,flush=True)
table(dest/"S4_Support_Cache_Sensitivity.csv",result)
save(MAN/"s4_cache_done.json",dict(status="PASS",rows=len(result),repeats=5,arms=["E1C","BWC","E2"],own_repeat_identity=True))
