"""Lock real natural failures and deterministic within-block reroll candidates."""
from collections import Counter,defaultdict
from pathlib import Path
from p400_common import EX,OUT,key,put,read,sha,table

C=OUT/"P398_counterexample_recovery_confirmation"
CRA=EX/"P387_P395_algorithm_combination_discovery"
LOCK={
 "P113_pra_k2_d4_triple_combination":("MLE","development"),
 "P116_independent_target_generalization":("C2","independent_for_recovery"),
}
FAMILIES={"INVALID_STRUCTURE":"A","EOS_MISSING":"A","PARAMETERIZED_FAMILY":"D","NUMERIC_FAILURE":"C_or_E_unknown",
          "GEOMETRY_REJECTED":"F","CELL_COLLAPSE":"D","OPTIMIZATION_FAILURE":"E",
          "CIF_PARSE_FAILED":"B","TIMEOUT":"G"}


def checked(p,root):
    sums={f.removeprefix("./"):h for h,f in (x.split("  ",1) for x in (root/"SHA256SUMS").read_text().splitlines())}
    assert sha(p)==sums[str(p.relative_to(root))],p
    return sums[str(p.relative_to(root))]


def main():
    inventory={}
    eligible=[]
    rows=[]
    for name,(policy,split) in LOCK.items():
        root=EX/name
        d=root/"data/test"
        assets={str(d/f):checked(d/f,root) for f in ("pools.json","generated.json")}
        manifest=root/"manifests/experiment_lock.json"
        assets[str(manifest)]=sha(manifest)
        inventory[name]=assets
        lm=read(manifest)["models"]
        model={m["training_seed"]:m for m in lm if m["method"]=="MLE"}
        observed={x["record_id"]:x for x in read(d/"generated.json") if x["policy"]==policy and x["method"]=="MLE"}
        blocks=[x for x in read(d/"pools.json") if x["policy"]==policy]
        for group in blocks:
            assert len(group["rows"])==8
            in_class=[observed[r["id"]] for r in group["rows"]]
            for qr,r in zip(group["rows"],in_class,strict=True):
                if qr["valid"]:
                    continue
                assert qr["id"]==r["record_id"] and qr["composition"]==r["composition"]
                status=qr["geometry_status"]
                geomfolder=d/"evaluation/work"
                x=dict(id=r["record_id"],request=r["request_id"],target=r["target_id"],cohort=name,
                    scope=split,composition=r["composition"],slices=r["slices"],raw_tokens=r["token_ids"],
                    trained=r["training_seed"],rng=r["rng"],reconstruction_seed=r["reconstruction_seed"],
                    checkpoint=model[r["training_seed"]]["sha256"],terminal=r["terminal"],readout=r["readout_status"],
                    archived_endpoint=qr.get("cif"),status=status,taxonomy=FAMILIES.get(status,"G"),
                    evidence_status="original raw and pool joined by record_id",
                    solver_evidence=str(geomfolder/"endpoint_records.json"),
                    condition=r["condition"]["formation_energy_per_atom"],gap_ref=r["reference_gap"])
                eligible_case=(r["terminal"]=="EOS_FINISHED" and status=="INVALID_STRUCTURE" and not qr["native"] and
                               r["readout_status"]=="OK" and bool(r["slices"]))
                x.update(actionable=eligible_case,reroll=True)
                rows.append(x)
                if eligible_case:
                    draws=sorted((j for j in in_class if j["record_id"]!=r["record_id"]),
                                 key=lambda z:key("p398 reroll:"+r["record_id"]+":"+z["record_id"]))[:3]
                    assert len({i["rng"] for i in draws+[r]})==4
                    eligible.append(x|dict(failure=r,rerolls=draws,weight=model[r["training_seed"]]))
    old=read(CRA/"manifests/panel.json")
    attempted={r["record_id"] for rr in old.values() for r in rr if r["natural_native_fail"]}
    w_old=read(CRA/"raw/repair_decisions.json")
    assert attempted=={t["request"] for t in w_old}
    oldcomp={r["composition"] for rr in old.values() for r in rr}
    oldcomp.update(x["composition"] for x in eligible if x["scope"]=="development")
    dev={}
    test={}
    for r in sorted(eligible,key=lambda d:key("P398/blocked/split/"+d["id"])):
        comp=r["composition"]
        if r["scope"]=="development":
            dev.setdefault(comp,r)
        elif comp not in oldcomp:
            test.setdefault(comp,r)
    split_by_id={r["id"]:"DEVELOPMENT" for r in dev.values()}|{r["id"]:"TEST_HELD_OUT_FOR_RECOVERY" for r in test.values()}
    allowed=list(dev.values())+list(test.values())
    table(C/"P398_Natural_Failure_Manifest.csv",[x|dict(repair_attempted_in_P395=x["id"] in attempted,
        split=split_by_id.get(x["id"],"RETAINED_NOT_IN_PRIMARY")) for x in rows])
    table(C/"P398_Independent_Failure_Split.csv",[dict(id=r["id"],target=r["target"],cohort=r["cohort"],
          composition=r["composition"],split=split_by_id[r["id"]],train_seed=r["trained"],scope=r["scope"],
          checkpoint=r["checkpoint"]) for r in allowed])
    put(OUT/"manifests/c_inputs.json",allowed)
    put(OUT/"manifests/c_source_lock.json",inventory)
    put(OUT/"manifests/c_natural_counts.json",dict(total=len(rows),
        taxonomy={str(k):v for k,v in Counter((r["scope"],r["status"]) for r in rows).items()},
        eligible=len(eligible),development=len(dev),test=len(test),excluded_test_overlap=sum(
        x["scope"]!="development" and x["composition"] in oldcomp for x in eligible)))
    print("natural unique by composition",len(dev),len(test),"raw",len(rows),"eligible",len(eligible))


if __name__=="__main__":
    main()
