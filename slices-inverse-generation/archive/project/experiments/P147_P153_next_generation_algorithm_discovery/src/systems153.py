"""Paired system endpoints for the two GPU pilots."""
from collections import defaultdict
from pathlib import Path
import csv
import math
import sys

import numpy as np
from core153 import *
from select111 import take

B=15320261202

def plain(a,b,mult=1,rel=False):
    a=np.asarray(a);b=np.asarray(b)
    rng=np.random.default_rng(B)
    ix=rng.integers(0,len(a),size=(20000,len(a)))
    delta=a-b
    out=delta[ix].mean(1)
    r=float(delta.mean())
    if rel:
        den=b[ix].mean(1);ok=den>0
        if not np.any(ok):return (None,None,None)
        out=out[ok]/den[ok];r/=float(b.mean())
    h=np.quantile(out,[.025/mult,1-.025/mult])
    return r,float(h[0]),float(h[1])


def calibrated_novelty(out,data):
    from edit153 import tg
    from voltage_graph import equivalent
    from reference65 import matcher,pair
    from pymatgen.core import Structure
    from codecs153 import raw
    manifest={r["id"]:r for r in authentic()}
    keys=read(MAN/"edit_panel.json")
    sorted_ids=defaultdict(dict)
    for v in keys:
        r=manifest[v["target_id"]]
        sorted_ids[r["source_cif_path"]][int(r["source_cif_row"])]=r
    reference={}
    for f,sheet in sorted_ids.items():
        with (EXP.parent/f).open() as csvf:
            for ix,a in enumerate(csv.DictReader(csvf)):
                if ix not in sheet:continue
                target=sheet[ix]
                assert identity(a["cif"])==target["cif_sha"]
                reference[target["id"]]=Structure.from_str(a["cif"],fmt="cif"),tg(raw(target["seq"]))
                if len(reference)==len(keys):break
    assert len(reference)==len(keys)
    match=matcher()
    records={r["record_id"]:r for r in read(data/"generated.json")}
    extra={}
    rawdata=[]
    pools=read(data/"pools.json")
    for x in pools:
        orig,graph=reference[x["target_id"]]
        rs=x["rows"]
        subset=[]
        for v in rs:
            r=records[v["id"]]
            equivalents=None
            e2=r.get("E2_relation")
            status="NO_VALID_CIF"
            if v["valid"]:
                try:
                    cif=Path(v["cif"])
                    assert sha(cif)==v["cif_sha"]
                    candidate=Structure.from_file(cif)
                    equivalents,ambig=pair(match,orig,candidate)
                    if e2 is None:e2=equivalent(graph,tg(raw(r["slices"]))).verdict
                    status="E3_EQUAL" if equivalents else "E3_DIFFERENT" if not ambig else "E3_UNKNOWN"
                except (ValueError,RuntimeError,TypeError,IndexError,ArithmeticError) as exc:
                    status="ERROR:"+repr(exc)
            qualified=bool(v["valid"] and v["joint"] and status=="E3_DIFFERENT" and e2=="DIFFERENT")
            subset.append(dict(id=r["record_id"],target=x["target_id"],arm=x["policy"],draw=v["draw"],valid=v["valid"],joint=v["joint"],
                               E2=e2,E3_vs_original=status,qualifies_new=qualified,within_pool_E3=v["e3"],cif=v["cif"]))
        rawdata+=subset
        keep,trace=take(rs,x["distance"],"D4",3,x["seed"],x["target_id"])
        for name,i0 in (("D4",keep),("RAW",list(range(8)))):
            capacity=len(i0)
            kept=[subset[j] for j in i0]
            qual={v["within_pool_E3"] for v in kept if v["qualifies_new"]}
            extra[x["policy"],name,x["target_id"]]=len(qual)/capacity
    table(out/"per_endpoint_novelty.csv",rawdata)
    return extra


def main(stage):
    seq=stage=="codec_pilot"
    out=SEC[7 if seq else 2]
    use=DATA/stage
    novelty=calibrated_novelty(out,use) if not seq else None
    r=list(csv_rows(use/"per_target_metrics.csv"))
    tt={p["target_id"]:p for p in read(MAN/("codec_panel.json" if seq else "edit_panel.json"))}
    assert len(set(x["composition"] for x in tt.values()))==len(tt)
    pools=defaultdict(dict)
    for row in r:
        a=row["arm"].split("__")[0]
        s=row["selection"]
        assert row["target"] not in pools[a,s]
        assert row["target"] in tt
        z=dict(row)
        if novelty is not None:z["qualified_new_unique"]=novelty.get((row["arm"],s,row["target"]))
        pools[a,s][row["target"]]=z
    for tag,rows0 in pools.items():
        assert set(rows0)==set(tt)
    metrics=("valid","joint","joint_unique","unique_ratio","eform_hit","gap_hit","geometry")
    if novelty is not None:metrics=("qualified_new_unique",)+metrics
    summ=[];stats=[]
    method="event" if seq else "periodic_neighborhood"
    ref=("native","bpe","CURRENT") if seq else ("ordinary_infill","random_edit","CURRENT")
    for (a,s),rows0 in sorted(pools.items()):
        if s not in ("RAW","D4"):continue
        u=dict(arm=a,selection=s,targets=len(tt),slots=sum(int(z["slots"]) for z in rows0.values()))
        for m in metrics:u[m]=float(np.mean([float(v[m]) for v in rows0.values()]))
        summ.append(u)
    for j in ref:
        for level in ("RAW","D4"):
            for m in metrics:
                a=np.array([float(pools[method,level][t][m]) for t in tt])
                b=np.array([float(pools[j,level][t][m]) for t in tt])
                d,lo,hi=plain(a,b)
                _,l2,h2=plain(a,b,3)
                rel,rl,rh=plain(a,b,6,True)
                stats.append(dict(arm=method,baseline=j,selection=level,metric=m,n=len(a),delta=d,lo=lo,hi=hi,
                    bonferroni_lo=l2,bonferroni_hi=h2,relative=rel,relative_guard_lo=rl,relative_guard_hi=rh,
                    win=int((a>b).sum()),tie=int((a==b).sum()),loss=int((a<b).sum())))
    table(out/"Strong_Baseline_Comparison.csv",summ)
    table(out/"paired_estimates.csv",stats)
    if seq:
        t=[]
        for arm in ("native","bpe","event"):
            us=list(csv_rows(out/f"{arm}_generation_profile.csv"))
            sec=[float(r["total_s"]) for r in us]
            t.append(dict(arm=arm,targets=len(us),wall_s=sum(sec),per_group_mean=np.mean(sec),per_group_p50=np.median(sec),per_group_p95=np.quantile(sec,.95),
                       backbone_prefill=sum(int(r["main_prefill"]) for r in us),backbone_suffix=sum(int(r["main_after_prefill"]) for r in us),
                       generated_expanded_raw_tokens=sum(int(r["raw_suffix_tokens"]) for r in us),
                       actual_suffix_units=sum(int(r["suffix_units_sum"]) for r in us),
                       raw_decode_time_per_group="same H20, group batch8 first call included"))
        table(out/"real_inference_compute.csv",t)
    assert not any(r["metric"]=="geometry" and r["relative_guard_lo"] is None for r in stats)
    print(stage,len(stats),flush=True)

if __name__=="__main__":main(sys.argv[1])
