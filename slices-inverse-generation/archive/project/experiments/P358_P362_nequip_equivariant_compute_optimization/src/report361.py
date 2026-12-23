"""Independent checks for this run's P96 strong baselines and its unopened candidate arms."""
from collections import defaultdict
from statistics import median
from pathlib import Path
import json
import numpy as np
from common358 import ROOT,C,D,read,read_csv,write_csv,file_sha,put

def paired(a,b,g):
    groups=defaultdict(list)
    for x,y,z in zip(a,b,g,strict=True):groups[z].append((x,y))
    rng=np.random.default_rng(358362)
    total=np.zeros((20000,2))
    for q in groups.values():
        p=np.array(q); inds=rng.integers(0,len(p),size=(len(total),len(p)))
        total+=p[inds].sum(1)
    good=total[:,0]>0
    dif=1-total[good,1]/total[good,0]
    return dict(reduction=1-sum(b)/sum(a),lo=float(np.quantile(dif,.025)),hi=float(np.quantile(dif,.975)),
               n=len(a),reference_total=sum(a),candidate_total=sum(b),reference_p50=median(a),candidate_p50=median(b),
               reference_p95=float(np.quantile(a,.95)),candidate_p95=float(np.quantile(b,.95)))

def main():
    from report338 import compatibility
    ds=read(ROOT/"manifests/p361_reference_roster.json")["roster"]
    performance=[];geo=[];effects=[]; by={}
    arms={"B0":"B0","B1":"B1","B2":"B6"}
    for r in ds:
        key=r["case_id"]
        v={}
        for k,path in arms.items():
            x=read(D/"strong_reference/replays"/key/path/"receipt.json")
            if x.get("cif"):assert file_sha(x["cif"])==x["cif_sha"]
            opt=(x.get("optimizer") or [{}])[-1]
            phases=((x.get("result") or {}).get("diagnostics") or {}).get("phase_seconds") or {}
            row=dict(case_id=key,stratum=r["stratum"],arm=k,wire_label=path,status=x["status"],phase="DEVELOPMENT_REFERENCE_REPLAY",
                 wall_s=x["wall_s"],cpu_s=x.get("cpu_s"),materialized_F=opt.get("materialized_f_values"),model_force_calls=x.get("force_calls",0),
                 force_byproduct_energy=x.get("native_forces",{}).get("last_calculator_energy_eV"),joint_s=x.get("force_s",0),
                 peak_rss_kib=x.get("peak_kib"),stage2_s=opt.get("stage2_wall_s"),gfn_s=phases.get("get_inner_p_target"),
                 cif=x.get("cif"),cif_sha=x.get("cif_sha"))
            performance.append(row);v[k]=(row,x)
        by[key]=v
        for k in ("B1","B2"):
            ans=compatibility(v[k][1],v["B0"][1])
            geo.append(dict(case_id=key,stratum=r["stratum"],arm=k,scope="frozen reference comparisons only",**ans))
    for bas,can in (("B0","B1"),("B0","B2"),("B1","B2")):
        for metric in ("wall_s","cpu_s","joint_s","stage2_s","gfn_s"):
            a=[];b=[];g=[]
            for r in ds:
                z=by[r["case_id"]]
                u=z[bas][0].get(metric);v=z[can][0].get(metric)
                if u is None or v is None or ((u<=0 or v<=0) and metric in ("joint_s","stage2_s","gfn_s")):continue
                a.append(u);b.append(v);g.append(r["stratum"])
            effects.append(dict(reference=bas,candidate=can,metric=metric,scheduled=len(ds),partition="native selected development",
                                **paired(a,b,g)))
    performance.extend(dict(case_id="NOT_RUN",arm=k,status="NOT_RUN_NO_P360_CANDIDATE",phase="NO_CANDIDATE_MODEL") for k in ("B3","B4"))
    write_csv(D/"P361_Full_P96_Results.csv",performance)
    write_csv(D/"P361_Geometry_Quality.csv",geo)
    write_csv(D/"P361_Paired_Effects.csv",effects)
    write_csv(D/"P361_Force_Accuracy.csv",[{k:v for k,v in x.items() if k in ("case_id","stratum","arm","same_nequip_last",
        "force_norm_ours","force_norm_ref","same_geometry_diagnostics")} for x in geo])
    write_csv(D/"P361_Equivariance_Results.csv",[dict(arm="B3/B4",status="NOT_RUN_NO_CANDIDATE",
        note="model-state E(3) tests are in P360, absent end-to-end candidate")])
    write_csv(D/"P361_Compute_Cost.csv",[{k:v for k,v in x.items() if k in ("case_id","stratum","arm","phase","wall_s","cpu_s",
        "joint_s","peak_rss_kib","model_force_calls")} for x in performance])
    put(D/"P361_Top3_Selection.md","""
# P361 完整对照入场

0 个候选通过入场条件。K11 是最接近原模型输出的边 VJP 对照，但边导数是原生接口，且有限的局部改善经当前 P96 占比换算低于 1%。较快的冻结运行边路径在部分状态产生了不同的力和应力。K05 基于显式切空间 VJP 的局部替代也没有到达收益门。候选 B3/B4 正式均为 NOT_RUN。

仍完成 B0/B1/B2 的同一面板三层参照，每臂 12 请求，保留全部成功与失败状态。B2 的底层日志 B6 是来自之前的有序 FP64 版本，归因继续沿用历史工程。CIF 和 native 力、应力 hash 均作为基线质量记录。 [结果](P361_Full_P96_Results.csv) · [误差](P361_Geometry_Quality.csv)
""")
    put(D/"P361_GO_STOP_Decision.md","""
# P361 裁决

未放行实际新方法。B0、D01、D01 加保序 FP64 批量差分均完成，采用 20,000 次结构级分层配对 bootstrap。新 NequIP 方法的模型耗时不会被记进历史 P96 基线或包装为全程收益。
""")
    print("P361",len(performance),len(geo),len(effects),flush=True)
if __name__=="__main__":main()
