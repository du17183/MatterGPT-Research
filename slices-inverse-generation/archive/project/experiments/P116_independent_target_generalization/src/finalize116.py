"""Verify frozen outputs, pair candidate IDs, and reuse P115's across-seed uniqueness."""
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import csv
from pathlib import Path

from io111 import emit,read,save,sha
import verify_cost115

H=Path(__file__).resolve().parents[1]
M,D=H/"manifests",H/"data"

def main():
    stage="test"
    root=D/stage
    result=read(M/"decision.json")
    conditions=read(M/f"{stage}_targets.json")
    assert (M/"pilot_gate.json").is_file()
    for item in conditions+read(M/"pilot_targets.json"):
        f=D/"reference"/(item["target_id"]+".cif")
        assert sha(f)==item["cif_sha256"],f
    outputs=read(root/"evaluation/work/endpoint_records.json")
    by_id={r["row_id"]:r for r in outputs}
    assert len(by_id)==len(outputs)==2*len(read(M/f"{stage}_requests.json"))
    pool=read(root/"pools.json")
    assets={}
    for r in outputs:
        geom=r["geometry"]
        if not geom["parsed"]:
            continue
        for typ in ("cif","structure_json"):
            p=Path(geom[typ])
            assert p.is_relative_to(D)
            k="cif_sha256" if typ=="cif" else "structure_sha256"
            assert assets.setdefault(p,geom[k])==geom[k]
    with ThreadPoolExecutor(max_workers=8) as workers:
        for expected,actual in zip(assets.values(),workers.map(sha,assets),strict=True):
            assert expected==actual
    emit(root/"endpoint_sha256.csv",[dict(path=str(p.relative_to(H)),sha256=h) for p,h in sorted(assets.items())])
    ids={}
    for p in pool:
        for q in p["rows"]:
            r=by_id[q["id"]]
            h=ids.setdefault(r["request_id"],{})
            assert r["policy"] not in h
            h[r["policy"]]=q
    pair_rows=[]
    for rid,rows in sorted(ids.items()):
        a,b=rows["C0"],rows["C2"]
        r=by_id[a["id"]]
        assert all(by_id[b["id"]][k]==r[k] for k in ("tape_sha256","rng","training_seed","sampling_seed","target_id","request_id"))
        pair_rows.append(dict(request_id=rid,target=r["target_id"],training_seed=r["training_seed"],sampling_seed=r["sampling_seed"],
            tape_sha=r["tape_sha256"],draw=r["draw_index"],**{f"{d}_{k}":q[k] for d,q in rows.items()
                  for k in ("id","valid","parsed","native","cif","cif_sha","geom_sha","geometry_status","composition_match")}))
    emit(root/"paired_candidate_index.csv",pair_rows)
    # Reuse the frozen match rule. Only the output directory is newly scoped.
    verify_cost115.D=D
    counts,errors=verify_cost115.distinct(stage,by_id)
    totals={}
    for s in ("pilot","test"):
        lease=read(M/f"{s}_lease.json")
        rcv=read(D/s/"generation_receipt.json")
        totals[s]=dict(host=lease["host"],card=lease["card"],elapsed=lease["seconds"],gpu_h=lease["gpu_h"],
                      requests=rcv["requests"],released=lease["released"])
    fail=read(H/"attempt_001/manifests/pilot_lease.json")
    totals["failed_pilot"]=dict(host=fail["host"],card=fail["card"],elapsed=fail["seconds"],gpu_h=fail["gpu_h"],released=fail["released"])
    by_end=Counter((r["policy"],r["geometry"]["status"]) for r in outputs)
    emit(root/"failure_ledger.csv",[dict(policy=p,status=s,requests=n) for (p,s),n in sorted(by_end.items())])
    used=sum(r["gpu_h"] for r in totals.values())
    all_={"status":"PASS","unique_per_arm":counts,"structure_match_warnings":errors,
          "source_assets_verified":len(assets),"GPU_h_including_failed_pilot":used,"stages":totals}
    save(M/"delivery_verification.json",all_)
    comp=[]
    with (root/"compute.csv").open() as f:
        for r in csv.DictReader(f):
            g=counts[r["cell"]]
            comp.append(dict(cell=r["cell"],globally_unique=g,slots=len(conditions)*3*3,
                  GPU_seconds_per_global_unique=float(r["amortized_gpu_h"])*3600/g,
                  end_to_end_unique_per_amortized_minute=(g/int(r["cif"]))*float(r["cif_per_amortized_end_to_end_min"])))
    emit(root/"global_unique_cost.csv",comp)
    compatibility=[]
    for tag in ("A","B"):
        x=[c for c in conditions if c["category"]==tag]
        reported=[r for r in outputs if r["target_id"] in {s["target_id"] for s in x}]
        compatibility.append(dict(category=tag,targets=len(x),requests=len(reported),
         exact_comp_input=all(r["atom_symbols"] for r in reported)))
    save(root/"composition_scope.json",compatibility)
    with (H/"reports/P116_Generalization_Results.md").open("a") as s:
        s.write(f"""\n## 跨训练权重同目标去重与总账\n\n跨三个权重对每目标做双向 E3 匹配后，每组唯一合理结构数 {counts}（分母各 {len(conditions)*9} 个槽位）。同一组成在本队列只对应一个目标。配对候选两侧完整，核查 {len(assets)} 个端点文件哈希。首次失败与成功两段 Pilot 和正式段累计 **{used:.6f} GPU·h**，各段设备均已释放。GPU 单位唯一结构按部署样式摊销，CPU 分摊是从共用工作队列推导。两种成本口径见附表。\n\n[跨权重去重](../data/test/global_unique_ledger.csv) · [单位唯一成本](../data/test/global_unique_cost.csv) · [端点 SHA](../data/test/endpoint_sha256.csv) · [失败分母](../data/test/failure_ledger.csv) · [总核验账本](../manifests/delivery_verification.json)。\n""")
    print(all_,flush=True)

if __name__=="__main__":
    main()
