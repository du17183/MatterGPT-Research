"""Sample fixed P113 candidate pools once, before any new P96 results."""
from collections import Counter
from pathlib import Path

from shared import OUT, P113, csvrows, key, put, read, sha, table


def main():
    path=P113/"data/test"
    checks={}
    expected={"generated.json":"2221b99c49dd82de5f6d182ca1c18e204e625384de2a95676310d6cbf91a1a89",
              "pools.json":"8ab670835fde8ddc66ffca1a7965d0cc0ae4db0fb05b7f931a411b1b5405def9"}
    for f,h in expected.items():
        assert sha(path/f)==h
        checks[str(path/f)]=h
    checkpoint=next(r for r in csvrows(P113/"manifests/checkpoint_audit.csv")
                    if r["method"]=="MLE" and r["training_seed"]=="9301")
    assert sha(checkpoint["path"])==checkpoint["sha256"]
    checks[checkpoint["path"]]=checkpoint["sha256"]
    original={r["record_id"]:r for r in read(path/"generated.json") if r["training_seed"]==9301 and r["method"]=="MLE"}
    pools=[g for g in read(path/"pools.json") if g["policy"]=="MLE" and g["seed"]==9301]
    assert len(original)==832 and len(pools)==104
    choose=[]
    rows=[]
    alias={}
    for g in pools:
        v=[]
        for d,r in enumerate(g["rows"]):
            h=original[r["id"]]
            assert h["draw_index"]==d and r["draw"]==d and g["target_id"]==h["target_id"]
            assert r["composition"]==h["composition"]
            eligible=h["terminal"]=="EOS_FINISHED" and h["readout_status"]=="OK" and bool(h["slices"])
            failed=eligible and not r["native"]
            v.append(h|dict(natural_native_fail=failed, archived_native=r["native"],
                    archive_status=r["geometry_status"],eligible=eligible))
        assert len(v)==8 and len({r["composition"] for r in v})==1
        alias[g["target_id"]]=v
        enrich=any(h["natural_native_fail"] for h in v[:5])
        rows.append(dict(target=g["target_id"],composition=v[0]["composition"],priority=key("P387/dev/"+g["target_id"]),
                         enriched=enrich,initial_eos_native_fail=sum(h["natural_native_fail"] for h in v[:5])))
    used=set()
    for enrich in (True,False):
        count=0
        for x in sorted((w for w in rows if w["enriched"]==enrich),key=lambda z:z["priority"]):
            if x["composition"] in used:continue
            choose.append(x)
            used.add(x["composition"])
            count+=1
            if count==6:break
    panel={q["target"]:alias[q["target"]] for q in choose}
    assert len(panel)==12
    source_counts=Counter((x["terminal"],x["natural_native_fail"]) for g in alias.values() for x in g)
    put(OUT/"manifests/panel.json",panel)
    put(OUT/"manifests/panel_sources.json",dict(checks=checks,checkpoint=checkpoint,cohort_size=len(original),
        request_counts={str(k):v for k,v in source_counts.items()},groups=choose))
    table(OUT/"P388_BC_combination/P388_Independent_Failure_Manifest.csv",
          [dict(request=x["record_id"],target=target,draw=x["draw_index"],composition=x["composition"],
                failure=x["archive_status"],scope="P113 development, not P394",raw_sha=key(x["slices"]))
           for target, rr in panel.items() for x in rr if x["natural_native_fail"]])
    jobs=[dict(id=x["record_id"],raw=x["slices"],seed=x["reconstruction_seed"],target=target,eligible=x["eligible"])
          for target, rr in panel.items() for x in rr]
    put(OUT/"manifests/base_jobs.json",jobs)
    print(len(pools),len(original),len(panel),len(jobs),source_counts,
          "panel EOS native failures",sum(x["natural_native_fail"] for rr in panel.values() for x in rr))


if __name__=="__main__":
    main()
