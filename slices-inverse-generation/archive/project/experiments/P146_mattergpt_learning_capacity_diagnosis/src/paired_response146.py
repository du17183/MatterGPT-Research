"""Hold candidate identities fixed across both decode modes and both property queries."""
from collections import defaultdict
import numpy as np
from p146 import *
from stats146 import simple_bootstrap

def main():
    ps=read(DATA/"response/pools.json")
    d={(a["policy"],a["target_id"]):a["rows"] for a in ps}
    pairs={a["policy"].split("__")[0] for a in ps}
    targets=sorted({a["target_id"] for a in ps})
    detail=[];result=[]
    for model in sorted(pairs):
        for axis,kind in (("E","eform"),("G","gap")):
            groups={}
            for target in targets:
                q=[d[model+"__"+dec+"__"+axis+"_"+level,target] for dec in ("C0","C2") for level in ("low","high")]
                q=len(q)==4 and list(zip(*q,strict=True))
                keep=[]
                for a,b,c,z in q:
                    if any(not r["valid"] or r[kind] is None for r in (a,b,c,z)):continue
                    assert a["draw"]==b["draw"]==c["draw"]==z["draw"]
                    dx=b[kind]-a[kind];dy=z[kind]-c[kind]
                    detail.append(dict(model=model,axis=kind,target=target,draw=a["draw"],C0_delta=dx,C2_delta=dy,
                         C2_minus_C0=dy-dx,cif_C0_low=a["cif_sha"],cif_C0_high=b["cif_sha"],cif_C2_low=c["cif_sha"],cif_C2_high=z["cif_sha"]))
                    keep.append((dx,dy))
                if keep:groups[target]=np.asarray(keep).mean(0)
            u,v=map(np.asarray,zip(*groups.values())) if groups else ([],[])
            w,lo,hi=simple_bootstrap(v,u)
            result.append(dict(model=model,axis=kind,quadruple_requests=sum(1 for x in detail if x["model"]==model and x["axis"]==kind),
                 composition_groups=len(groups),scheduled_pairs=len(targets)*8,C0_high_low=float(np.mean(u)) if len(u) else None,
                 C2_high_low=float(np.mean(v)) if len(v) else None,C2_minus_C0=w,CI95_low=lo,CI95_high=hi))
    table(SEC["E"]/"paired_four_endpoint_response.csv",result)
    table(SEC["E"]/"paired_four_endpoint_identity.csv",detail)
    print(result,flush=True)
if __name__=="__main__":main()
