"""Single additional I07 audit on a previously unscored panel."""
from collections import defaultdict,Counter
from concurrent.futures import ProcessPoolExecutor
from time import perf_counter

import numpy as np
import torch

from common import HOME, P125, P127, read_csv, write_csv, append, journal, receipt, dump, roster, certify, init_native,rng_key
from network import Spec
import fit

P=HOME/"I07/independent_first_step"


def main():
    start=perf_counter()
    torch.set_num_threads(1)
    already=[]
    for pid in ("train","validation","discovery","sealed_final","A_train"):
        p=HOME/"data"/f"{pid}_panel.csv"
        already.extend(read_csv(p))
    already.extend(read_csv(P127/"data/panel.tsv",delimiter="\t"))
    h={k:{r[k] for r in already} for k in ("comp","cif_sha","raw_sha","e2")}
    base=read_csv(P125/"data/roster_audit.csv")
    pools=defaultdict(list)
    for r in base:
        if r["status"]=="AVAILABLE" and all(r[k] not in v for k,v in h.items()):
            pools[r["bucket"]].append(r)
    choice=[r for b,v in sorted(pools.items()) for r in sorted(v,key=lambda r:rng_key("P129.first-step.retest|"+r["e2"]))[:48]]
    assert len(choice)==192
    write_csv(P/"panel.csv",choice)
    (P/"panel.sha256").write_text(receipt(P/"panel.csv")+"  panel.csv\n")
    whole,_=roster()
    key={(r["id"],r["raw_sha"]):r for r in whole}
    rows=[]
    failures=Counter()
    with ProcessPoolExecutor(max_workers=14,initializer=init_native) as pool,(P/"admission.jsonl").open("x",buffering=1) as f:
        for item,r in pool.map(certify,((v|{"fold":"discovery"},key[v["id"],v["raw_sha"]]) for v in choice),chunksize=2):
            append(f,item)
            failures[item["admission"]]+=1
            if r:rows.append(r)
    with (P/"pairs.jsonl").open("x") as f:
        for row in rows:append(f,row)
    if len(rows)<140:
        dump(P/"result.json",dict(status="STOP",reason="认证对低于 140",count=len(rows)))
        return
    fit.RAW={"discovery":rows}
    fit.DATASETS={"discovery":fit.float_pack(rows)}
    prods=[("MonotoneFirst",HOME/"I07/Monotonic2",Spec(loss_mode="monotonic"),4000),
           ("OrdinaryFirst",HOME/"I07/Shared2",Spec(),4000),
           ("Transformer",HOME/"shared/Transformer",Spec(),None),
           ("EquivGNN",HOME/"I06/EquivGNN",Spec(route="equiv_gnn"),None)]
    preds=[]
    for arm,path,spec,step in prods:
        model=fit.build_load(path,spec,step)
        preds.extend(r|{"arm":arm} for r in fit.predict(model,"discovery"))
    for row in rows:
        for a,f,h in (("Stage1","F0","H0"),("Stage2","F1","H1")):
            preds.append(dict(id=row["id"],arm=a,F=row[f],H=row[h]))
    all_=fit.evaluate_preds(preds)
    with (P/"predictions.jsonl").open("x") as f:
        for row in preds:append(f,row)
    with (P/"endpoint_metrics.jsonl").open("x") as f:
        for group in all_.values():
            for row in group:append(f,row)
    main="MonotoneFirst"
    results={a:fit.comparisons(all_[main],v) for a,v in all_.items() if a!=main}
    def pass_(r):
        return (r["match"]["delta"]>=.05 and r["match"]["ci"][0]>0 and
                r["fractional_rms"]["relative"]>=-.05 and r["cell_metric"]["relative"]>=-.05 and r["legality"]["delta"]>=-.03)
    first=bool(pass_(results["OrdinaryFirst"]))
    native=bool(pass_(results["Stage1"]))
    dump(P/"result.json",dict(status="GO" if first and native else "STOP",gate1=first,gate2=native,
         independent_n=len(rows),admission=failures,summary={a:fit.panel_stats(v) for a,v in all_.items()},
         comparisons=results,gpu_h=0,wall_s=perf_counter()-start))
    print("I07 independent first step",len(rows),first,native)


if __name__=="__main__":main()
