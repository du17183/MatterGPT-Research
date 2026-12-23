"""Compare identical P96 requests and preserve incompatible outcomes."""
import csv
import json
from collections import Counter,defaultdict
from pathlib import Path
from statistics import median
import numpy as np
from report338 import compatibility
from study import R,D,C,A,B,jd,rows,out,md,sh,bootstrap

def pct(v):return f"{100*float(v):.2f}%"
def show(row):return f'{pct(row["reduction"])}（95% CI {pct(row["lo"])} 至 {pct(row["hi"])}）'
def q95(l):return float(np.quantile(l,.95))
def row(x,a,n,other):
    return dict(case_id=x["case_id"],stratum=x["stratum"],n=x["n"],edges=x["m"],rank=x["rank"],arm=a,**other)
def main():
    conf=jd(R/"manifests/p351_run_lock.json")
    lock=conf["roster"];arms=conf["arms"]
    order={k["case_id"]:k for k in lock}
    perf=[];geo=[];sol=[]
    for x in lock:
        p=D/"replays"/x["case_id"]
        vals={arm:jd(p/arm/"receipt.json") for arm in arms}
        for arm,v in vals.items():
            start=v.get("optimizer") or [{}]
            s=start[-1]
            if v.get("cif"):assert sh(Path(v["cif"]))==v["cif_sha"]
            actual=v.get("result") or {}
            dt=actual.get("diagnostics") or {}
            phases=dt.get("phase_seconds") or {}
            rr=row(x,arm,len(lock),dict(status=v["status"],wall_s=v["wall_s"],cpu_s=v.get("cpu_s"),peak_kib=v.get("peak_kib"),
                     order=v["order"],force_calls=v.get("force_calls"),force_s=v.get("force_s"),GFN_build_s=phases.get("get_inner_p_target"),
                     NequIP_s=phases.get("relax"),CIF_parse_s=dt.get("cif_parse_s"),CIF_sha=v.get("cif_sha"),
                     stage2_wall_s=s.get("stage2_wall_s"),CIF=v.get("cif"),source_request=x["request"],
                     matched_history_status=x["history_status"]==v["status"]))
            perf.append(rr)
            bg=(vals["B0"].get("optimizer") or [{}])[-1]
            identities=compatibility(v,vals["B0"])
            identities.update(same_logical_F=s.get("materialized_f_values")==bg.get("materialized_f_values"),
                 same_gradient_requests=s.get("n_gradient")==bg.get("n_gradient"),same_accepted_iterations=s.get("nit")==bg.get("nit"))
            geo.append(row(x,arm,len(lock),identities))
            srow=row(x,arm,len(lock),dict(solver_called=bool(s),outcome=v["status"],**s))
            sol.append(srow)
    out(D/"P351_Full_P96_Runtime.csv",perf)
    out(D/"P351_Geometry_Comparison.csv",geo)
    out(D/"P351_Solver_Comparison.csv",sol)
    out(D/"P351_Convergence_Results.csv",sol)
    out(D/"P351_Objective_Evaluation_Count.csv",[dict(case_id=r["case_id"],stratum=r["stratum"],arm=r["arm"],
       status=r["outcome"],FG=r.get("n_gradient"),F_raw=r.get("native_scalar_F"),F_scipy=r.get("nfev"),
       F_logical=r.get("materialized_f_values"),F_perturb=r.get("native_trial_f"),nonbonded_F=r.get("repulsion_block_calls",0),
       within_actual_f_budget=(float(r["materialized_f_values"])<=15000 if r.get("materialized_f_values") is not None else None),
       reason="Same native maxfun 15000; F/G combined interface counts FG in SciPy. Actual materialized F counts separately.") for r in sol])
    out(D/"P351_Gradient_Comparison.csv",rows(C/"P350_Gradient_Accuracy.csv"))
    out(D/"P351_Arm_Status.csv",[dict(arm=k,state=("NOT_APPLICABLE" if k=="B3" else "ALIAS_B6_NO_EXTRA_RUN" if k=="B8" else "MEASURED"),
           reason=conf.get(k,"Executed all frozen requests.")) for k in ("B0","B1","B2","B3","B4","B5","B6","B7","B8","B9")])
    m={(r["case_id"],r["arm"]):r for r in perf}
    cmp=[]
    for a,b in [("B6","B1"),("B6","B2"),("B6","B9"),("B6","B0"),("B1","B0"),("B2","B0"),("B4","B1"),("B5","B1"),("B7","B1"),("B9","B1")]:
        for endpoint in ("wall_s","stage2_wall_s"):
            for group in ("all","fast","slow","failure"):
                pp=[r for r in lock if group in ("all",r["stratum"])]
                x=[m[r["case_id"],a] for r in pp];y=[m[r["case_id"],b] for r in pp]
                pairs=[(v,w) for v,w in zip(x,y,strict=True) if v.get(endpoint) is not None and w.get(endpoint) is not None]
                if not pairs:continue
                u=[v[endpoint] for v,w in pairs];v=[w[endpoint] for v,w in pairs]
                wt=[z["stratum"] for z,w in pairs]
                assert sum(u)>0 and sum(v)>0
                candidate_unique=sum(z["status"]=="UNIQUE_CIF" for z,w in pairs)
                control_unique=sum(w["status"]=="UNIQUE_CIF" for z,w in pairs)
                cmp.append(dict(candidate=a,control=b,endpoint=endpoint,group=group,n=len(pairs),scheduled=len(pp),
                    total_candidate_s=sum(u),total_control_s=sum(v),p50_candidate_s=median(u),p50_control_s=median(v),p95_candidate_s=q95(u),p95_control_s=q95(v),
                    successful_candidate=candidate_unique,successful_control=control_unique,
                    candidate_s_per_unique=sum(u)/candidate_unique if candidate_unique else None,
                    control_s_per_unique=sum(v)/control_unique if control_unique else None,
                    **bootstrap(u,v,wt)))
    out(D/"P351_Paired_Effects.csv",cmp)
    def identity(a):
        z=[v for v in geo if v["arm"]==a]
        return dict(strict=sum(all(v[k] for k in ("same_status","same_x_end","same_cif_sha","same_logical_F","same_gradient_requests","same_accepted_iterations","same_geometry_diagnostics",
            "same_nequip_last")) for v in z),
            status=sum(v["same_status"] for v in z),CIF=sum(isinstance(v["symmetric_structure_match"],bool) and v["symmetric_structure_match"] for v in z),
            same_sha=sum(v["same_cif_sha"] for v in z),has_endpoint=sum(v["baseline_cif"] for v in z))
    quality={a:identity(a) for a in arms}
    out(D/"P351_Quality_Summary.csv",[dict(arm=a,**q) for a,q in quality.items()])
    s={a:sum(v.get("materialized_f_values",0) for v in sol if v["arm"]==a) for a in arms}
    ft=next(r for r in cmp if (r["candidate"],r["control"],r["endpoint"],r["group"])==("B6","B1","wall_s","all"))
    st=next(r for r in cmp if (r["candidate"],r["control"],r["endpoint"],r["group"])==("B6","B1","stage2_wall_s","all"))
    p6=next(r for r in cmp if (r["candidate"],r["control"],r["endpoint"],r["group"])==("B6","B2","wall_s","all"))
    sp=next(r for r in cmp if (r["candidate"],r["control"],r["endpoint"],r["group"])==("B6","B9","wall_s","all"))
    closest_rate = (ft["reduction"]>=.10 or st["reduction"]>=.15)
    quality_B6=quality["B6"]
    if quality_B6["status"]==len(lock) and quality_B6["CIF"]==quality_B6["has_endpoint"] and closest_rate:
        grade="ENGINEERING_ONLY"
    else:grade="STOP_CANDIDATE"
    md(D/"P351_GO_STOP_Decision.md",f"""
# P351 真实集成裁决

**有序批次 B6：{grade}。** 真 P96 八个实际臂，每臂同一 12 条。B3 因完全冲突图不适用，B8 和 B6 同一预先选定方案。五种导数均使用原生标量目标；B9 是已有 P6 解析梯度加原生 f 的强对照。B6 对 D01 的完整时间降 {show(ft)}，Stage2 降 {show(st)}。对 P6 稠密路径全程 {show(p6)}，对 P6 强解析全程 {show(sp)}。对照是否通过共同结构门和分层效应独立报告。B6 状态 {quality_B6['status']}/{len(lock)}，CIF strict SHA {quality_B6['same_sha']}/{len(lock)}，有原生端点记录的对称匹配 {quality_B6['CIF']}/{quality_B6['has_endpoint']}。B6 物化 F {s['B6']:,} 次，D01 {s['B1']:,} 次。

SciPy joint 签名始终以同一 p 向量计算 f/g，内部 nfev 是一次组合调用。原生前向基线已有基点缓存。逻辑 F 每扰动计一，完整统计不同于接口计数。各臂原盒、目标、maxiter、m、factr、pgtol、maxls、maxfun 预算配置和 90s 超时相同。实际如触发不同计费须独立失败，不计加速。本轮请求均保留。GPU 0。

普通解析、AD 与二次步长的数值正确性和几何差异分开。该有序批次的收益来自成熟批处理与保持原 FP 运算顺序，核心候选机制与 P337 D01/D02/D05 的组成及公开数值方法相近，因此没有独立第二点资格。64 条确认不启动。

[性能](P351_Paired_Effects.csv) · [质量](P351_Quality_Summary.csv) · [计数](P351_Objective_Evaluation_Count.csv) · [算法](../P350_derivative_implementations/P350_Vectorized_FD.md)
""")
    print(grade,quality,ft,st,p6,sp,s,flush=True)
if __name__=="__main__":main()
