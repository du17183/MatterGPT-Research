"""Finalize P341 and the reproducible negative-results P342 handoff."""
from collections import Counter
from pathlib import Path
from statistics import median
import json
from hashlib import sha256
from report338 import R,read,tablewrite,bootstrap,compatibility,pct
from stage_reports import D,G,N,rd,wr,ci

P=R/"P341_new_algorithm_pilot"
F=R/"P342_independent_confirmation"
P6=Path("@EARLY_EXPERIMENTS_ROOT@/20261121_compute-1_sli2cry_p6")
def p(x):return pct(float(x))
def timings_csv():
    config=read(R/"manifests/pilot.json")
    arms=("B0","P6_path","P6_joint","D01","sparse","D01_sparse","D01_partition")
    history={}
    quality=[];runs=[]
    for q in config:
        id_=q["case_id"];dd=P/"cases"/id_
        values={a:read(dd/a/"receipt.json") for a in arms}
        for a,v in values.items():
            res=v.get("result") or {}
            stage=res.get("diagnostics",{}).get("phase_seconds",{})
            stats=(v.get("optimizer") or [{}])[-1]
            if v.get("cif"):
                assert sha256(Path(v["cif"]).read_bytes()).hexdigest()==v["cif_sha"]
            quality.append(dict(case_id=id_,arm=a,**compatibility(v,values["B0"])))
            row=dict(case_id=id_,stratum=q["stratum"],n=q["n"],m=q["m"],rank=q["rank"],arm=a,status=v["status"],order=v["round"],
                wall_s=v["wall_s"],cpu_s=v.get("cpu_s"),rss_peak_kib=v.get("rss_peak"),
                force_calls=v.get("force_calls"),gfn_s=stage.get("get_inner_p_target"),nequip_s=stage.get("relax"),
                cif=v.get("cif"),cif_sha=v.get("cif_sha"),**stats)
            history[id_,a]=row;runs.append(row)
    diff=[]
    for a,b in (("D01_partition","D01_sparse"),("D01_partition","D01"),("D01_partition","P6_path"),
                ("D01_partition","B0"),("D01_partition","P6_joint"),("D01_sparse","D01"),
                ("sparse","B0"),("D01","B0"),("D01","P6_path")):
        pairs=[(history[q["case_id"],a],history[q["case_id"],b],q["stratum"]) for q in config]
        for s in ("all","fast","slow","failure"):
            selected=[(x,y,k) for x,y,k in pairs if s in ("all",k)]
            A=sum(x["status"]=="UNIQUE_CIF" for x,_,_ in selected);B=sum(y["status"]=="UNIQUE_CIF" for _,y,_ in selected)
            row=bootstrap([(x["wall_s"],y["wall_s"],k) for x,y,k in selected])
            diff.append(dict(candidate=a,baseline=b,group=s,
                candidate_cifs=A,control_cifs=B,candidate_s_per_success=row["candidate_s"]/A if A else "",
                control_s_per_success=row["control_s"]/B if B else "",**row))
    tablewrite(P/"P341_Pilot_Results.csv",runs)
    tablewrite(P/"P341_Baseline_Results.csv",[r for r in runs if r["arm"] in ("B0","P6_path","P6_joint","D01")])
    tablewrite(P/"P341_Paired_Effects.csv",diff)
    tablewrite(P/"P341_Quality_Guardrails.csv",quality)
    return runs,diff,quality

def cost():
    rows=[]
    for f in sorted((R/"logs").glob("*.resources.txt")):
        fields={}
        for ln in f.read_text().splitlines():
            if ": " in ln:
                label,value=ln.strip().split(": ",1)
                fields[label]=value
        if not fields:continue
        rows.append(dict(stage=f.name.split(".resources",1)[0],wall=fields.get("Elapsed (wall clock) time (h:mm:ss or m:ss)"),
            cpu_user=fields.get("User time (seconds)"),cpu_sys=fields.get("System time (seconds)"),
            peak=fields.get("Maximum resident set size (kbytes)"),exit=fields.get("Exit status")))
    res="| 阶段 | 批墙钟 | CPU user s | CPU system s | 进程峰值 KiB | 退出 |\n|---|---:|---:|---:|---:|---:|\n"
    for row in rows:
        res+="| "+" | ".join(str(row[k]) for k in ("stage","wall","cpu_user","cpu_sys","peak","exit"))+" |\n"
    total=sum(float(x["cpu_user"] or 0)+float(x["cpu_sys"] or 0) for x in rows)
    return total,res

def main():
    runs,dt,q=timings_csv()
    dat={(r["candidate"],r["baseline"]):r for r in dt if r["group"]=="all"}
    main=dat["D01_partition","D01_sparse"];second=dat["D01_partition","D01"];strong=dat["D01_partition","P6_path"]
    guard=[r for r in q if r["arm"]=="D01_partition"]
    strict=sum(r["same_status"] and r["same_cif_sha"] and r["same_x_end"] and r["same_lbfgs_task"] and r["same_nequip_last"] for r in guard)
    reach=sum(r["baseline_cif"] for r in guard)
    partition=[r for r in runs if r["arm"]=="D01_partition"]
    coords=sum(int(r.get("coords_reused") or 0) for r in partition)
    dist=sum(int(r.get("distances_reused") or 0) for r in partition)
    nd=sum(int(r.get("distance_calls") or 0) for r in partition)
    s={k:sum(float(r.get("solver_s") or 0) for r in runs if r["arm"]==k) for k in ("B0","D01","D01_sparse","D01_partition")}
    assert len(guard)==9 and not (strong["reduction"]>=.05 and strong["lo"]>0)
    rank=[("1","D01 保序路径","ENGINEERING_ONLY","P338 对 P6 路径时间近似，冻结端点保持"),
          ("2","阶段2需求槽与依赖复用","STOP","完整重建差异达不到放行阈值，成熟同依赖缓存解释"),
          ("3","版本依赖图","ENGINEERING_ONLY","与普通节点精确记忆命中完全相同"),
          ("4","P6 joint / 历史预条件","ENGINEERING_ONLY","预先已有并改变求解轨迹"),
          ("5","替代求解器和 GFN 新目标","STOP","当前诊断的可验证目标或额外收益未过门")]
    wr(P/"P341_Algorithm_Definitions.md",f"""
# Stage2 需求槽和 cocycle 依赖复用

P340 测得目标反复算完整 n² 距离矩阵，冻结 LJ 只读固定未覆盖对 U。设 x=(m,z)，A=A(z)、p=RootLift(A)、Q=pL₀，距离 dᵢⱼ=(Σₖ(Qᵢₖ−Qⱼₖ)²)^0.5。L₀ 是冻结阶段的固定 scaled cell。动态 metric m 影响 Gram 和目标，但不影响 Q、d。可在同一求解器实例内按 z 精确字节复用，unknown 计算和首次不等价都退回。输出物化保持原平方、三项求和、幂、cutoff 与最终加法顺序。

执行顺序为构造 U、锁定求解上下文、每个 x 核对 z、命中 p 则用原坐标、按 U 算未命中的距离、按原槽顺序让原生目标读取、最后清空实例。每次距离成本由 O(n²) 到 O(|U|)，最多缓存 8 个上下文，空间 O(8(n+|U|))。原生 Gram 和差分调用数未减。字节不匹配、上下文改变、非有限输入或未知消费者进入相应原始计算。D01 可选，单独的 D01+sparse 消融接管相同接口，确保不能把 D01 已有收益算给缓存。 [源码](../src/stencil_share.py) · [试跑门](../manifests/p341_gate.md)
""")
    wr(P/"P341_Implementation_Report.md",f"""
# 实现与验证

仅在隔离 CPU worker 的活跃求解器入口安装替换，退出即恢复。需求槽精确性、未知消费者、metric 不变项、cocycle 失效和坐标防错的 2 个 CPU 测试通过。候选 9 个全流程保持 {strict} 条严格原生结果和 {reach} 个成功 CIF。实现调用 {coords} 次坐标命中、{dist} 次距离命中，完整距离调用 {nd}。P6 joint 是历史完整解析目标，保留其可能变化的 CIF 与优化轨迹。原生序、警告和资源日志入档。 [工程测试](../logs/p341_cpu_unit.log) · [逐结构](P341_Quality_Guardrails.csv) 
""")
    wr(P/"P341_Compute_Cost.md",f"""
# 审核时间

63 次 P96，9 个固定开发结构以及 7 种配置，在同一宿主机使用多个 CPU lane。阶段2累计原生 {s["B0"]:.3f}s，D01 {s["D01"]:.3f}s，D01+sparse {s["D01_sparse"]:.3f}s，D01+partition {s["D01_partition"]:.3f}s。已记录完整壁钟、CPU 与 RSS。距离复用局部变化不足以得到端到端收益。批墙钟 3:36，0 GPU·h。 [资源](../logs/p341_live.resources.txt)
""")
    wr(P/"P341_GO_STOP_Decision.md",f"""
# P341 裁决

**STOP 独立增量。** 相对 D01+sparse 的完整重建降时 {ci(main)}；相对 D01 为 {ci(second)}；相对 P6 稠密路径为 {ci(strong)}。同样产出 {reach} 份成功 CIF。未达到预先约定的收益和区间门，已有稀疏评价和精确缓存也覆盖主要机制。

9 条只用于开发 pilot，保留快、慢和失败。数据规模只能证实这次精确性和范围，不能证明所有形态下均无收益。**P342 独立确认不放行。**
""")
    old=rd(D/"P338_Paired_Effects.csv")
    fair=next(x for x in old if (x["candidate"],x["baseline"],x["regime"],x["group"])==("B2","B1","cold","all"))
    df=json.loads((R/"manifests/sealed.json").read_text())
    tablewrite(F/"P342_Independent_Results.csv",[dict(state="NOT_RUN_P341_GATE",sealed_structures=len(df),
        generated_or_reconstructed=0,reason="没有候选通过独立效应、强基线与实用性门")])
    tablewrite(F/"P342_Paired_Effects.csv",[dict(scope="P338_development",**x) for x in old if x["group"]=="all"]+
        [dict(scope="P341_development_not_independent",**x) for x in dt if x["group"]=="all"]+
        [dict(scope="P342",status="NOT_RUN_P341_GATE")])
    tablewrite(F/"P342_Geometry_Quality.csv",[dict(scope="P341_development",**r) for r in q]+[dict(scope="P342",status="NOT_RUN_P341_GATE")])
    cost_secs,table=cost()
    wr(F/"P342_Compute_Cost_Summary.md",
      "# 资源记录\n\n"+f"运行记录 CPU user+system 约 {cost_secs/3600:.3f} CPU·h，含并行进程、模块和对应冷启动。实际 GPU·h 0，GPU 与 host/device 传输 0。并发批 wall 不应相加。NequIP 在冻结 CPU 模型执行。\n\n"+table)
    wr(F/"P342_D01_P6_Final_Comparison.md",f"""
# D01 / P6 最终判断

24 个新开发结构，D01 对历史 P6 稠密路径的完全配对冷结果降时 {ci(fair)}。D01 输出严格一致，稠密算术重排的少数结构与输出发生变化。上一轮 36 条实测 20.11% 属于对原生、采用原范围的结果。P6 完整解析不是稠密路径消融，P341 单列，Stage2 很快但产生不一致 CIF。D01 保留为可复现工程入口。 [P338 主结果](../P338_d01_p6_fair_comparison/P338_GO_STOP_Decision.md) · [P6 历史]({P6}/README.md)
""")
    for file,title,link,body in [
      ("P342_P96_Dependency_Analysis.md","计算依赖裁决","../P339_computation_dependency_reuse/P339_GO_STOP_Decision.md","正确依赖键能保留可复用节点，严格节点缓存与版本 DAG 命中相同。全状态沿用 GFN 目标只在相同数值依赖边界成立。"),
      ("P342_LBFGSB_Algorithm_Analysis.md","Stage2 数值结论","../P340_lbfgsb_gfnff_algorithm_analysis/P340_Convergence_Analysis.md","真梯度请求和相对目标停止揭示候选开销；没有异常行搜索主导的证据。历史 P6 与替代求解器的质量旁路不能作为生产收益。"),
      ("P342_GFNFF_Optimization_Analysis.md","GFN-FF 优化边界","../P340_lbfgsb_gfnff_algorithm_analysis/P340_Objective_Gradient_Analysis.md","真实瓶颈是一次性有限拓扑原生参数构建。重复精确键和因素失效已定位，尚无独立的等价 native 加速机制。"),
      ("P342_New_Algorithm_Definitions.md","新实现与范围","../P341_new_algorithm_pilot/P341_Algorithm_Definitions.md","唯一实测候选为保序需求槽和 cocycle 精确依赖，另有仅取槽和 D01 组合以检验增量。没有通过 P341 门。")]:
        wr(F/file,f"# {title}\n\n{body}\n\n[原始阶段证据]({link})")
    lines=["| 排名 | 方向 | 等级 | 理由 |","|---|---|---|---|"]+["| "+" | ".join(x)+" |" for x in rank]
    wr(F/"P342_Second_Contribution_Ranking.md","# 第二贡献排序\n\n"+"\n".join(lines)+"\n\n均未放行第二创新点。P342 未对 64 个封存候选执行 P96。")
    wr(F/"P342_Literature_Novelty_Audit.md","""
# 文献与异同

查证日期为 2026-12-08。公开论文与冻结实现分开。现有结果提供工程优化和适用条件，未执行穷尽式查新。

- 树公共前缀复用是成熟算法。D01 保持原生左结合这一数值合同，路径矩阵及稀疏角键目标在历史 P6 已有。 [Blelloch prefix sums](https://www.cs.cmu.edu/afs/cs.cmu.edu/project/scandal/public/papers/CMU-CS-90-190.html) · [Higham 浮点求和](https://doi.org/10.1137/0914050)
- 精确依赖跟踪、细粒度失效与按需重算有成熟先例。P339 的状态版本减无效重算仅超过粗粒度记忆。 [Build Systems à la Carte](https://doi.org/10.1145/3236774)
- 盒约束 L-BFGS-B、数值停止与投影梯度是既有求解机理。冻结方程的保序需求裁剪与目标的数学梯度联合表达分开核对。 [Byrd 等](https://doi.org/10.1137/0916069) · [SciPy L-BFGS-B](https://docs.scipy.org/doc/scipy/reference/generated/scipy.optimize.fmin_l_bfgs_b.html)
- P96 活跃 GFN 边界为有限拓扑目标，中间未使用 GFN 力；原 SLICES 的其他阶段评估器和本地 OAM-S 不混同。 [GFN-FF](https://doi.org/10.1002/anie.202004239) · [SLICES](https://www.nature.com/articles/s41467-023-42870-7) · [NequIP](https://arxiv.org/abs/2101.03164)
""")
    wr(F/"P342_Claim_Evidence_Matrix.md","""
# 可审计声明边界

| 可写 | 证据 | 限定 |
|---|---|---|
| D01 可以保持 CPU P96 的位级端点，且在 P337 对原生累计降时 | [P338](../P338_d01_p6_fair_comparison/P338_Geometry_Consistency.csv) | P338 对 P6 速度区间跨零 |
| 细粒度依赖复用实测减少同图状态重复计算 | [P339](../P339_computation_dependency_reuse/P339_Strong_Plain_Node_Memo.csv) | 普通节点缓存同命中，新结构的命中率未测 |
| 原生 Stage2 多次有限差分实际访问少部分距离槽 | [P340](../P340_lbfgsb_gfnff_algorithm_analysis/P340_Numerical_Condition.csv) | 局部稀疏不等价于端到端收益 |
| 新组合在开发 test 保持结果，未通过速度门 | [P341](../P341_new_algorithm_pilot/P341_Paired_Effects.csv) | 9 个开发样本，64 个独立样本未运行 |
| 几何诊断可复现 | [几何表](P342_Geometry_Quality.csv) | 没有新增 DFT 或模型质量证据 |
""")
    wr(F/"P342_Thesis_Recommendation.md","""
# 论文定位

题目建议《基于周期拓扑约束解码的材料逆向生成与可复现晶体重建》。C2 动态周期拓扑约束解码保持第一贡献。D4 作为候选过滤与多样性选择模块。D01 写入 P96 的重建性能与复现方法小节。正式论文可并列 P337 相对原生的降时、P338 对 P6 的置信区间以及跨样本复杂度的不确定性。

当前没有符合独立算法机制及实用增量两道门的第二创新点。后续如寻找新方向，先核对是否能获得 GFN 原生阶段更细的可观测结果、可认证的独立输入和强对照。冻结 P96 的 CPU 加速不能延伸成整个生成系统加速。
""")
    wr(F/"P342_GO_STOP_Decision.md",f"""
# 最终裁决

**STOP · SECOND_CONTRIBUTION_NOT_FOUND。** D01 保留为 ENGINEERING_ONLY。P339 确立有约束的节点级安全复用，独立 DAG 增量未成立。P341 的新精确原型对 D01+sparse 降时 {ci(main)}，相对 P6 路径 {ci(strong)}，未达到收益门槛，故 P342 的 {len(df)} 个确认结构未执行。冻结第一创新点 C2，D4 保留为系统模块。

本结论限于所测数据、CPU 流水线和预先定义的强对照。未检查 P146 Final。生产权重、缓存和历史状态以原档案为准。 [P341 裁决](../P341_new_algorithm_pilot/P341_GO_STOP_Decision.md)
""")
    wr(F/"P342_README.md",f"""
# P338–P342 · P96 重建与第二创新点

**第二创新点未放行。** P338 24 个开发结构，以及 12 个同请求 warm 复跑。D01 严格复现，冷请求相对 P6 同边界降时 {ci(fair)}。1 条历史挂起请求的 5 个实验臂均达到 90 秒时限。P339 的 DAG 与普通节点缓存同命中。P340 观测 50,953 次 Stage2 目标调用。P341 63 次重建，候选 9/9 保持原生状态、优化和 CIF。相对 D01+sparse 的累计降时 {ci(main)}，P342 的 64 个独立结构按门槛保持封存。整个实验 **0 GPU·h**。

- [最终裁决](P342_GO_STOP_Decision.md) · [D01/P6](P342_D01_P6_Final_Comparison.md) · [P341 效果](../P341_new_algorithm_pilot/P341_Paired_Effects.csv)
- [计算依赖](P342_P96_Dependency_Analysis.md) · [数值求解](P342_LBFGSB_Algorithm_Analysis.md) · [成本](P342_Compute_Cost_Summary.md)
- [论文建议](P342_Thesis_Recommendation.md) · [证据边界](P342_Claim_Evidence_Matrix.md) · [独立未执行说明](P342_Independent_Results.csv) · [摘要](SHA256SUMS)
""")
if __name__=="__main__":main()
