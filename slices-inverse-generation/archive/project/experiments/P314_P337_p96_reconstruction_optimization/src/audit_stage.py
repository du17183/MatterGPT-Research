"""Aggregate the real P96 process receipts without running any solver."""
from collections import Counter,defaultdict
from pathlib import Path
from statistics import median,mean
import csv,json,math,sys
from hashlib import sha256

R=Path(__file__).resolve().parents[1]
A=R/"P314_p96_source_and_runtime_audit"
B=R/"P315_bottleneck_confirmation"

def read(path): return json.loads(path.read_text())
def files(name="discovery.json"):
    return read(R/"manifests"/name)
def csv_write(path,rows):
    keys=list(dict.fromkeys(k for r in rows for k in r))
    with path.open("w",newline="") as f:
        w=csv.DictWriter(f,keys);w.writeheader();w.writerows(rows)
def quantile(xs,p):
    a=sorted(xs)
    j=(len(a)-1)*p
    i=int(j)
    return a[i] if i==len(a)-1 else a[i]+(a[i+1]-a[i])*(j-i)
def comb(xs):
    return dict(p50=median(xs),p95=quantile(xs,.95),mean=mean(xs),n=len(xs))
def fmt(value):
    return "未测" if value is None else f"{value:.5g}"
def table(rs,keys):
    return "\n".join(["| "+" | ".join(t for k,t in keys)+" |",
                      "| "+" | ".join("---" for k,t in keys)+" |"]+
        ["| "+" | ".join(str(r.get(k,"")).replace("|","∣") for k,t in keys)+" |" for r in rs])

def profiled(panel="discovery"):
    base=A/"profile"/"cases" if panel=="discovery" else R/"P337_final_report"/"holdout_baseline"/"cases"
    for r in files("discovery.json" if panel=="discovery" else "heldout_roster.json"):
        d=base/r["case_id"]
        if (d/"deadline.json").is_file():
            t=read(d/"deadline.json")
            yield r,dict(result=t,stages={},rss_before_kib=None,rss_after_kib=None,rss_peak_process_kib=None),d
        elif (d/"timing_receipt.json").is_file():
            yield r,read(d/"timing_receipt.json"),d
        else:
            yield r,dict(result=dict(status="NOT_RUN"),stages={}),d

def summarize():
    data=[]
    stage=[]
    memory=[]
    frows=[]
    rec={}
    for r,v,d in profiled():
        out=v["result"]
        status=out["status"]
        cid=r["case_id"]
        rr=dict(case_id=cid,stratum=r["stratum"],source_id=r["request"],n=r["n"],m=r["m"],
                rank=r["rank"],parallel_edges=r["adjacent_parallel"],status=status)
        reference=r["history_cif_sha"]
        eof=out.get("cif_sha256") or ""
        equality=bool(eof and eof==reference) if reference else ""
        if out.get("cif"):
            actual=sha256(Path(out["cif"]).read_bytes()).hexdigest()
            assert actual==eof
        diag=out.get("diagnostics",{})
        row=dict(**rr,expected_status=r["history_status"],expected_cif_sha256=reference,cif_sha256=eof,
              byte_match=equality,elapsed_s=out.get("wall_s"),objective_calls=(diag.get("L_BFGS_B") or {}).get("funcalls"),
              opt_nit=(diag.get("L_BFGS_B") or {}).get("nit"),converged=diag.get("relax_converged"),
              geometry_reason=out.get("reason"),structure_path=out.get("cif"))
        data.append(row)
        memory.append(dict(**rr,before_kib=v.get("rss_before_kib"),after_kib=v.get("rss_after_kib"),
                           peak_worker_kib=v.get("rss_peak_process_kib"),allocation_by_stage="未隔离"))
        if status!="UNIQUE_CIF" or str(diag.get("relax_converged"))=="False":
            frows.append(dict(**rr,history_failure_type=r["failure"],reason=out.get("reason"),
                 matched_history=status==r["history_status"],traceback=diag.get("legacy_traceback") or out.get("traceback"),
                 folder=str(d)))
        for k,(n,wall,cpu,exclusive,fail) in v["stages"].items():
            stage.append(dict(**rr,stage=k,calls=n,wall_s=wall/1e9,cpu_s=cpu/1e9,exclusive_s=exclusive/1e9,
                stage_exceptions=fail,gpu_s="not_applicable",size_unit="graph n,m; stored stage-specific arguments in tape"))
        if status=="NOT_RUN":raise RuntimeError(f"Profiling incomplete: {cid}")
        rec[cid]=v
    csv_write(A/"P314_Stage_Timing.csv",stage)
    csv_write(A/"P314_Endpoint_Profile.csv",data)
    csv_write(A/"P314_Memory_Profile.csv",memory)
    csv_write(A/"P314_Failure_Profile.csv",frows)
    bystage=defaultdict(list)
    for r in stage:bystage[r["stage"]].append(r)
    nonoverlap=("gfnff_target","lbfgsb","nequip_relax","nequip_relax_large","nequip_relax_large2",
        "p96_graph_construct_solve","p96_parse_normalize","p96_native_validate","p96_observation_family",
        "legacy_native_validate","legacy_parse_normalize","terminal_neighbor_guard","cif_serialize","cif_parse")
    denom=sum(v["elapsed_s"] or 0 for v in data)
    summary=[]
    for k,rs in sorted(bystage.items()):
        r=dict(stage=k,n=len(rs),total_s=sum(v["wall_s"] for v in rs),
             exclusive_total_s=sum(v["exclusive_s"] for v in rs),cpu_total_s=sum(v["cpu_s"] for v in rs),
             calls=sum(v["calls"] for v in rs), share=sum(v["wall_s"] for v in rs)/denom,
             **{z:y for z,y in comb([v["wall_s"] for v in rs]).items() if z!="n"})
        summary.append(r)
    csv_write(A/"P314_Stage_Summary.csv",summary)
    s3=sorted([k for k in summary if k["stage"] in nonoverlap],key=lambda r:-r["share"])[:3]
    aml=[]
    for r in sorted((r for r in summary if r["stage"] in nonoverlap),key=lambda r:-r["share"]):
        f=r["share"]
        aml.append(dict(stage=r["stage"],observed_share=f,seconds=r["total_s"],
                        S_2=1/(1-f+f/2),S_5=1/(1-f+f/5),S_10=1/(1-f+f/10),
                        S_infinite=1/(1-f),scope="P96 per-request wall, includes timeouts if present"))
    artifact=dict(requests=len(data),status_counts=dict(Counter(r["status"] for r in data)),stage_summary=summary,top3=s3,
        total_wall_s=denom,by_stratum={k:comb([r["elapsed_s"] for r in data if r["stratum"]==k and r["elapsed_s"] is not None])
                                     for k in ("fast","slow","failure")},
        byte_matched=sum(v["byte_match"] is True for v in data),
        original_cifs=sum(bool(v["expected_cif_sha256"]) for v in data),
        new_cifs=sum(v["status"]=="UNIQUE_CIF" for v in data))
    (A/"profile_receipt.json").write_text(json.dumps(artifact,indent=2)+"\n")
    csv_write(B/"P315_Amdahl_Analysis.csv",aml)
    stats=[{k:fmt(y) if isinstance(y,float) else y for k,y in r.items()} for r in sorted(summary,key=lambda z:-z["total_s"])]
    (A/"P314_CPU_Profile.md").write_text(
        f"# CPU Profile\n\n{len(data)} 份候选。状态 {artifact['status_counts']}。有历史 CIF 的 {artifact['original_cifs']} 份中，{artifact['byte_matched']} 份复核逐位。同步多 CPU worker 的阶段总和为 {denom:.3f} s；非批次实际墙钟。CPU time/Wall Clock 同时测已入表，stage 子计时含 Python 自己的探针开销。NequIP 内部的 native 算子作为计算器总项。峰值 RSS 是进程高水位。\n\n"
        +table(stats,[("stage","函数边界"),("calls","调用"),("n","结构"),("total_s","inclusive s"),("exclusive_total_s","exclusive s"),("cpu_total_s","CPU s"),("p50","P50 s"),("p95","P95 s")])
        +"\n\n[逐结构计时](P314_Stage_Timing.csv) · [端点](P314_Endpoint_Profile.csv) · [内存](P314_Memory_Profile.csv) · [失败](P314_Failure_Profile.csv)。\n")
    print(json.dumps({k:v for k,v in artifact.items() if k!="stage_summary"}),flush=True)
if __name__=="__main__":summarize()
