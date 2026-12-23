"""Use the unchanged P410 CPU driver to measure locked independent strategy inputs."""
from pathlib import Path
from time import monotonic
from common import ARCHIVE, DIR, M, P410, R, ROOT, key, read, rows, save, sha, table, verify
from campaign import ARMS, base, cpu_map, exact_pair, paired
import os

def main():
    lock=DIR[414]/"P414_Frozen_Algorithm_Config.json"
    config=read(lock)
    assert config["admitted"],"Development gate closed before holdout reads"
    expected=(M/"holdout_gate.sha256").read_text().split()[0]
    verify(lock,expected)
    for name in ("objective_budget.py","p96_worker_audited.py","staged400.py","kernel.py","P403_Budget_Controller.py"):
        verify(ROOT/"src"/name,sha(P410/"src"/name))
    input_stage=DIR[414]/"P414_Independent_Test_Manifest.csv"
    roster={r["target"] for r in rows(input_stage)}
    assert len(roster)==32
    with (M/"policy_holdout_targets.sha256").open() as f:
        verify(input_stage,f.read().split()[0])
    allg=[r for r in read(ARCHIVE/"generated.json") if r["target_id"] in roster]
    assert len(allg)==1536
    pairs={}
    for q in allg:
        g=pairs.setdefault(q["request_id"],{})
        assert q["policy"] not in g
        g[q["policy"]]=q
    for g in pairs.values():
        assert set(g)=={"C0","C2"}
        assert all(g["C0"][k]==g["C2"][k] for k in ("tape_sha256","prompt_sha256","reconstruction_seed","sampling_seed","training_seed"))
    pre=[];treatment=[]
    for q in allg:
        j=dict(id=q["record_id"],raw=q["slices"],seed=q["reconstruction_seed"],index=0,
            eligible=q["terminal"]=="EOS_FINISHED" and q["readout_status"]=="OK" and bool(q["slices"]),
            target=q["target_id"],ckpt=int(q["training_seed"]),draw=int(q["draw_index"]),decoder=q["policy"])
        (pre if q["policy"]=="C0" else treatment).append(j)
    save(M/"holdout_requests.json",pre+treatment)
    cpu=cpu_map(10)
    os.sched_setaffinity(0,{cpu[-1]})
    begin=monotonic()
    workers=base.Pool(ROOT/"runtime/p414",cpu[:-1],10)
    save(M/"P414_resources.json",dict(cpu=cpu,startup_s=monotonic()-begin,regime="frozen P410 warm paired",gpu_h=0))
    try:
        paired(workers,"holdout_C2",[q for q in treatment if q["eligible"]],ARMS)
        paired(workers,"holdout_C0",[q for q in pre if q["eligible"]],("native_serial",))
    finally:
        workers.close()
    baseline={(r["record_id"]):r["geometry"] for r in read(ARCHIVE/"evaluation/work/endpoint_records.json") if r["target_id"] in roster}
    out=[]
    parity=[]
    for j in pre+treatment:
        dec=j["decoder"]
        folder=R/("holdout_"+dec)/key(j["id"])
        members=("native_serial",) if dec=="C0" else ARMS
        found=[]
        for arm in members:
            k="A0" if dec=="C0" else "A1" if arm=="native_serial" else "A3"
            p=folder/arm/"receipt.json"
            receipt=read(p) if j["eligible"] else {"status":baseline[j["id"]]["status"],"cif_sha":None}
            hist=baseline[j["id"]]
            result=receipt.get("result",{})
            exact=((receipt["status"]==hist["status"]) and
                   (not hist.get("cif") or receipt["cif_sha"]==hist["cif_sha256"]) and
                   bool(result.get("cif"))==bool(hist.get("cif")))
            stages=receipt.get("optimizer",[])
            out.append(dict(target=j["target"],record_id=j["id"],ckpt=j["ckpt"],draw=j["draw"],arm=k,eligible=j["eligible"],
                       status=receipt["status"],historical_status=hist["status"],endpoint_sha=receipt["cif_sha"],comparable=exact,
                       wall_s=receipt.get("wall_s",0.),process_cpu_s=receipt.get("cpu_s",0.),
                       physical=sum(s["physical_scalar_evaluations"] for s in stages),solver_calls=len(stages),
                       stage2_s=sum(s["stage2_wall_s"] for s in stages),
                       receipt=str(p.relative_to(ROOT)) if j["eligible"] else ""))
            found.append(receipt)
        if j["eligible"] and dec=="C2":
            parity.append(dict(record_id=j["id"],target=j["target"],same=exact_pair(*found),
                               cif_if_written=bool(found[0]["cif_sha"]),physical=[
                               sum(o["physical_scalar_evaluations"] for o in r["optimizer"]) for r in found]))
    table(R/"holdout_historical_bridge.csv",out)
    table(DIR[414]/"P414_Numerical_Parity.csv",parity)
    save(M/"holdout_measurement_receipt.json",dict(pairs=len(parity),all_exact=all(q["same"] for q in parity),
        archive_bridge_mismatch=sum(not q["comparable"] for q in out), wall_s=monotonic()-begin,gpu_h=0))
    print("P414 measurement closed",len(out),flush=True)

if __name__=="__main__":main()
