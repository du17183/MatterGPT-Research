"""Independent I15 same-pair and same-MLIP-call controls."""
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from time import perf_counter
import json

import numpy as np
import torch

from common import HOME, dump, receipt, journal, append, write_csv
from network import Spec
from campaign import setup, fit_many
import fit


def main():
    torch.set_num_threads(1)
    p=setup("I15")
    start=perf_counter()
    points={r["id"]:r for r in journal(p/"singlepoints.jsonl") if r["status"]=="OK"}
    selected=[r for r in journal(HOME/"data/B_pairs.jsonl") if r["id"] in points]
    fit.RAW={k:sorted([r for r in selected if r["fold"]==k],key=lambda x:x["id"])
             for k in ("train","validation","discovery")}
    if len(fit.RAW["discovery"])<72 or len(fit.RAW["train"])<96:
        dump(p/"result.json",dict(direction="I15",status="STOP",test="NOT_RUN",gate1=False,gate2=False,
             reason="冻结的完整势输入面板不足",wall_s=perf_counter()-start))
        return
    fit.DATASETS={k:fit.float_pack(v) for k,v in fit.RAW.items()}
    fit.FRACTIONS={1.:np.arange(len(fit.RAW["train"]))}
    stress=all(r.get("stress") is not None for r in points.values())
    for k, rows in fit.RAW.items():
        data=np.zeros((len(rows),20,10),np.float32)
        for i,r in enumerate(rows):
            v=points[r["id"]]
            assert r["raw_sha"]==v["raw_sha"] and r["fold"]==v["fold"]
            n=len(r["symbols"])
            data[i,:n,:3]=np.clip(v["force"],-5,5)/5
            data[i,:n,3]=np.clip(v["energy_atom"],-12,8)/6
            if stress:
                data[i,:n,4:]=np.clip(v["stress"],-.2,.2)*5
        fit.DATASETS[k]["physical"]=torch.from_numpy(data)
    specs={"Geom":Spec(route="force_geom"),"ForceEnergy":Spec(route="force_only")}
    if stress:
        specs["ForceEnergyStress"]=Spec(route="force_stress")
    costs=fit_many(p,specs)
    pred=[]
    for name,v in specs.items():
        model=fit.build_load(p/name,v)
        pred.extend(x | {"arm":name} for x in fit.predict(model,"discovery"))
    for r in fit.RAW["discovery"]:
        f,h=np.array(r["F0"]),np.array(r["H0"])
        field=points[r["id"]]
        start_gd=perf_counter()
        d=.02*np.array(field["force"])
        d=d*np.minimum(1,.15/np.maximum(np.linalg.norm(d,axis=1),1e-12))[:,None]
        mov=f+(d-d.mean(0))@np.linalg.inv(h)
        gd_s=perf_counter()-start_gd
        pred.extend([dict(id=r["id"],arm="ForceGD",F=mov.tolist(),H=h.tolist(),model_s=gd_s+field["wall_s"]),
                     dict(id=r["id"],arm="Stage1",F=r["F0"],H=r["H0"],recorded_native_s=r["stage1_s"]),
                     dict(id=r["id"],arm="Stage2",F=r["F1"],H=r["H1"],recorded_native_s=r["stage12_s"])])
    with (p/"predictions.jsonl").open("x") as f:
        for r in pred:append(f,r)
    by=fit.evaluate_preds(pred)
    out=fit.primary_gate(by["ForceEnergy"],by["Geom"],by["Stage1"])
    budget=fit.compare_budget(p/"ForceEnergy",specs["ForceEnergy"],p/"Geom",specs["Geom"])
    out["equal_arithmetic"]=budget
    if budget["fractional_cost_mismatch"]>.05 or (out["gate1"] and budget["discovery_rms"][0]>budget["discovery_rms"][1]):
        out.update(gate1=False,status="STOP",reason="匹配算术的公平对照未支持实际增量")
    out["force_vs_gradient"]=fit.comparisons(by["ForceEnergy"],by["ForceGD"])
    out["stress_increment"] = fit.comparisons(by["ForceEnergyStress"],by["ForceEnergy"]) if stress else "NOT_RUN"
    out["potential_cost_s"]=sum(points[r["id"]]["wall_s"] for r in fit.RAW["discovery"])/len(fit.RAW["discovery"])
    out["same_potential_structures"]=len(fit.RAW["discovery"])
    out["physical_claim"]="independent geometric labels only"
    summary={a:fit.panel_stats(v) for a,v in by.items()}
    with (p/"endpoint_metrics.jsonl").open("x") as f:
        for rows in by.values():
            for r in rows:append(f,r)
    write_csv(p/"cost.csv",costs)
    dump(p/"result.json",out | dict(direction="I15", primary=["ForceEnergy","Geom"],summary=summary,wall_s=perf_counter()-start))
    print("RESULT I15",out["status"],flush=True)


if __name__=="__main__":
    main()
