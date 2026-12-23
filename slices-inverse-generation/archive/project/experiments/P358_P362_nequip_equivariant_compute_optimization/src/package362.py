"""Build final P362 deliverables without running new physical inputs."""
from collections import Counter,defaultdict
from pathlib import Path
from shutil import copyfile
from statistics import median
import json
from common358 import A,B,C,D,E,PREV,ROOT,ROSTER,read,read_csv,write_csv,put,file_sha

def heldout():
    paths=[
        (ROOT.parent/"P338_P342_p96_dependency_solver_optimization/manifests/sealed.json",
         ROOT.parent/"P338_P342_p96_dependency_solver_optimization/P342_independent_confirmation/P342_Independent_Results.csv","generated_or_reconstructed"),
        (ROOT.parent/"P343_P347_gfnff_gradient_solver_discovery/manifests/independent_roster_from_P342.json",
         ROOT.parent/"P343_P347_gfnff_gradient_solver_discovery/P347_final_confirmation/P347_Independent_Confirmation.csv","executed"),
        (ROOT.parent/"P348_P352_structure_aware_differentiation/manifests/reserved64.json",
         ROOT.parent/"P348_P352_structure_aware_differentiation/P352_independent_confirmation/P352_Independent_Confirmation.csv","executed"),
        (ROOT.parent/"P348_P352_structure_aware_differentiation/manifests/reserved64.json",
         PREV/"P357_independent_confirmation/P357_Independent_Confirmation.csv","executed")]
    matches=[]
    for n,(p,q,k) in zip((342,347,352,357),paths,strict=True):
        x=read(p);new=read(ROSTER)
        old=[v for v in read_csv(q) if n!=357 or v["stage"]=="P357"][0]
        assert len(x)==64 and old[k]=="0"
        overlaps={w:len({str(r[w]) for r in x if r.get(w)}&{str(r[w]) for r in new if r.get(w)}) for w in ("request","input_sha","graph_sha","e2")}
        assert not any(overlaps.values())
        matches.append(dict(phase=n,roster_sha256=file_sha(p),roster_n=len(x),executed=0,state="SEALED",historical_source=q,**overlaps))
    assert len({v["roster_sha256"] for v in matches})==1
    matches.append(dict(phase=362,roster_sha256=matches[0]["roster_sha256"],roster_n=64,executed=0,state="NOT_RUN_NO_ELIGIBLE_NEW_METHOD",
                        note="Only old roster identities audited. P146 Final not accessed."))
    write_csv(E/"P362_Independent_Confirmation.csv",matches)

def resources():
    acc=[];total=0.
    for p in sorted((ROOT/"logs").glob("*.resources.txt")):
        m={}
        for line in p.read_text().splitlines():
            if ": " in line:
                x,y=line.strip().split(": ",1);m[x]=y
        if not m:continue
        u=float(m.get("User time (seconds)",0));s=float(m.get("System time (seconds)",0))
        total+=u+s
        acc.append((p.name.split(".")[0],m.get("Elapsed (wall clock) time (h:mm:ss or m:ss)",""),str(u),str(s),
               m.get("Maximum resident set size (kbytes)",""),m.get("Exit status","")))
    return total/3600,acc

def delta(row):
    return 1-sum(int(v["candidate_ns"]) for v in row)/sum(int(v["baseline_ns"]) for v in row)

def effect(z):
    return f"{float(z['reduction']):+.2%}（95% CI {float(z['lo']):+.2%} 至 {float(z['hi']):+.2%}）"

def main():
    mapping=[
       (A,"P358_NequIP_Model_Audit.md","P362_NequIP_Model_Audit.md"),(A,"P358_Computation_Graph.md","P362_Computation_Graph.md"),
       (A,"P358_Irrep_Configuration.csv","P362_Irrep_Configuration.csv"),(A,"P358_Tensor_Product_Profile.csv","P362_Tensor_Product_Profile.csv"),
       (A,"P358_Force_Autograd_Profile.csv","P362_Force_Autograd_Profile.csv"),(A,"P358_GPU_Profile.md","P362_GPU_Profile.md"),
       (B,"P359_20_Directions_Registry.csv","P362_20_Directions_Registry.csv"),(B,"P359_Literature_Audit.md","P362_Literature_Novelty_Audit.md"),
       (B,"P359_Algorithm_Definitions.md","P362_Algorithm_Definitions.md"),(C,"combined_correctness.csv","P362_Correctness_Results.csv"),
       (C,"combined_force.csv","P362_Force_Accuracy.csv"),(C,"combined_equivariance.csv","P362_Equivariance_Results.csv"),
       (D,"P361_Full_P96_Results.csv","P362_Full_P96_Runtime.csv"),(D,"P361_Geometry_Quality.csv","P362_Geometry_Quality.csv"),
       (D,"P361_Paired_Effects.csv","P362_Paired_Effects.csv")]
    for parent,src,dst in mapping:
        p=parent/src
        if p.suffix==".md":
            art=p.read_text()
            for f in parent.iterdir():
                if f.is_file():art=art.replace(f"]({f.name}",f"](../{parent.name}/{f.name}")
            put(E/dst,art)
        else:copyfile(p,E/dst)
    d=read(A/"details_summary.json")
    x=read(A/"profile_summary.json")
    u=d["part"]["joint_ase_s"]
    raw=read_csv(C/"k11_frozen_pairs.csv")
    mode=read_csv(C/"k11_mode_comparison.csv")
    orig=[r for r in raw if r["variant"]=="original_pullback"]
    closed=[r for r in raw if r["variant"]=="closed_form"]
    ref0=[r for r in mode if r["variant"]=="archive_edge_pullback"]
    fmax=max(float(z["force_max"]) for z in orig);smax=max(float(z["stress_max"]) for z in orig)
    count0=sum(r["bitwise"]=="True" for r in ref0)
    byte=read_csv(A/"exact_ieee_value_replay.csv")
    byte0=sum(r["bitwise_bytes"]=="True" for r in byte if r["mode"]=="archive_edge_pullback")
    byte1=sum(r["bitwise_bytes"]=="True" for r in byte if r["mode"]=="explicit_split")
    train=read_csv(C/"student_teacher.csv")
    s1=median(float(v["force_mae"]) for v in train if v["id"]=="K18" and v["executed"]=="True")
    s2=median(float(v["force_mae"]) for v in train if v["id"]=="K19" and v["executed"]=="True")
    trust=read_csv(C/"trust_region_trace.csv")
    eligible=sum(r["guard"]=="LOCAL_RADIUS" for r in trust)
    reg=read_csv(B/"P359_20_Directions_Registry.csv")
    counts=Counter(r["decision"] for r in reg)
    side=read_csv(C/"combined_correctness.csv")
    gpu=[dict(id=r["id"],stage="P360",device="cpu_only",gpu_state="HARDWARE_BLOCKED" if r["id"]=="K08" else "NOT_RUN_ON_GPU",
              kernel_count="",gpu_latency="",allocated_GPUh=0, reason="no NVIDIA device nodes in current execution context") for r in reg]
    write_csv(E/"P362_GPU_Performance.csv",gpu)
    write_csv(E/"P362_20_Directions_Comparison.csv",[
        {k:r[k] for k in ("id","title","baseline","cpu_scope","decision","rows","n_model_force_checks","n_eq_checks","local_reduction_median_DIAGNOSTIC","why","artifacts")}
        for r in reg])
    add=f"""
## 关键参照

K11 冻结 runtime 同源配对 90 帧。直接边力矩拉回降时 {delta(closed):+.2%}，原几何 VJP 顺序拉回降时 {delta(orig):+.2%}。后者最大力分量差 {fmax:.3g} eV/Å，应力分量差 {smax:.3g} eV/Å³。直接加载相同归档而使用未作 loader freeze 的边图在一轮常规数值配对中与原生输出相等 {count0}/90，单次新进程检验逐字节相等 {byte0}/90，但累计耗时降幅为 {delta(ref0):+.2%}。结论限于实际选择的执行图；差异机制未按运行时算子完全定位。较快路径的局部降时按 {u:.2%} 联合模型份额外推到完整 P96 仍小于 1%。 [冻结运行本体](../P360_twenty_direction_pilots/k11_frozen_pairs.csv) · [模式定位](../P360_twenty_direction_pilots/k11_mode_comparison.csv)

K18/K19 在同 13 个开发留出结构和 3 个 CPU 种子上，以结构/seed 行计的中位力 MAE 分别为 {s1:.3f}/{s2:.3f} eV/Å。Student 只拟合能量，力是其能量导数，不暗示全部蒸馏方式都无效。K20 在 {len(trust)} 个真实相邻三帧窗口中仅 {eligible} 个满足小范围代理条件。保证几何质量的精确验证仍需要模型，安全跳过次数为 0。 [Student](../P360_twenty_direction_pilots/student_teacher.csv) · [代理筛查](../P360_twenty_direction_pilots/trust_region_trace.csv)
"""
    put(E/"P362_20_Directions_Results.md",(C/"P360_20_Directions_Results.md").read_text()+add)
    heldout()
    cc,rs=resources()
    t="\n".join("| "+" | ".join(row)+" |" for row in rs)
    put(E/"P362_Compute_Cost_Summary.md",f"""
# 资源台账

compute-1 实际 CPU 执行，总计 96 次完整 P96（60 条审计加 36 次强基线重放）。GPU **0 GPU·h**。已计量 user+system 共 {cc:.3f} CPU·h，表内包含失败加载与候选测试。并行 wall 按各阶段输出保留。GPU forward/backward、Hz、SM、访存和 Nsight 数据未取得。CPU 峰值记录为进程高水位，无单方法产线内存实测时明确标缺。

| 阶段 | wall | CPU user s | CPU sys s | 峰值 KiB | 退出 |
|---|---:|---:|---:|---:|---:|
{t}

保留初版切分探针无法直接访问 freeze 消除的子模块，以及最初手写通道对照漏掉 layer1 的 self connection 的日志和 CSV。实际科学数据使用保留同一权重的修正代码；K11 专门比较真实 loader 已 freeze 与直接加载相同归档。 [环境探针](../logs/gpu_visibility.log) · [阶段原始计时](../P358_nequip_source_and_runtime_audit/P358_Stage_Timing.csv)
""")
    tb=read_csv(D/"P361_Paired_Effects.csv")
    base=next(i for i in tb if i["reference"]=="B0" and i["candidate"]=="B2" and i["metric"]=="wall_s")
    nb=next(i for i in tb if i["reference"]=="B1" and i["candidate"]=="B2" and i["metric"]=="wall_s")
    put(E/"P362_Claim_Evidence_Matrix.md",f"""
# 可以报告的实测发现
 
| 结论 | 已核对证据 | 使用边界 |
|---|---|---|
| 原生 OAM-S 两层、lmax=1、四条消息路径 | [配置与路径](P362_Irrep_Configuration.csv) | 截止 4.5 Å，内部标签和 FP32；训练精度未核查 |
| 单能量前向加单联合反向 | 初轮切分计时 90/90 帧数值一致，单次新进程比较 {byte1}/90 帧逐字节一致；正向中位 {d['forward_ns']/1e6:.3f} ms、反向 {d['backward_ns']/1e6:.3f} ms | 冻结模型 eval；读取力和应力由原生共享 |
| 当前端到端受益上限 | 本次联合模型占 P96 {u:.2%}；全程 3% 需减少此成本 {0.03/u:.2%} | 60 条当前 CPU开发请求，假设其他阶段固定 |
| 精确边变量实现具有速度权衡 | K11 未 freeze 分支逐字节 {byte0}/90，累计时耗增加；初轮数值配对 {count0}/90；快路径力分量差最高 {fmax:.3g} eV/Å | 现有接口路径，完整新法未验证 |
| B2 历史工程复现 | B2 对 B0 {effect(base)}；对 D01 {effect(nb)} | 仅同一 12 请求历史工程对照；不计本轮新增 |
| 仍无法安全减少实际模型评估 | K20 同状态信赖域仅 {eligible}/{len(trust)}，0 次可证跳过 | 刚性 fmax 与能量均需真实验收 |
| 无新独立第二点 | 逐项结果及完整新方法未入场 | GPU 核效果尚不可核查，64 结构未启动 |

[逐项数据](P362_20_Directions_Results.md) · [强参照](P362_Paired_Effects.csv) · [封存](P362_Independent_Confirmation.csv)
""")
    put(E/"P362_Top5_Ranking.md","""
# P362 按机制证据排序

1. K11 边变量 VJP，已有原生分支，两种拉回数值与时间分别核对；工程范畴。
2. K05 共享范数切空间 VJP，核对力、应力和 E(3)，没有端到端收益。
3. K01 低阶显式收缩，局部代码生成和硬件比较的工程参照。
4. K13 固定邻接 HVP，可做局部曲率诊断；比反向多工作。
5. K20 信赖域的实证覆盖小；目前不可能按验收合同省完整评估。
""")
    put(E/"P362_Second_Contribution_Ranking.md","""
# 第二贡献资格

当前所有方法排除正式提名。确切可解释机制以已有 e3nn、边 VJP、经典二阶和纯工程手段为主，开发阶段没有达到速度及几何合取门。缺可见独占设备的 CUDA 计划保持 HARDWARE_BLOCKED。通过无损且完整 P96 算法增益与独立结构验证后才可重新提名。 
""")
    put(E/"P362_Thesis_Recommendation.md","""
# 论文定位

第一核心算法是 C2。D4 为候选选择模块。D01 和保序 FP64 批量差分为既有工程实现，不计本轮新增收益。P358–P362 可写 CPU 数值路径、共享联合梯度和真实覆盖分析，配与原 e3nn、HVP、BFGS 的边界。端到端未找到独立第二方法，留出请求及 P146 Final 保持封存。 
""")
    put(E/"P362_GO_STOP_Decision.md",f"""
# 最终裁决

**SECOND_CONTRIBUTION_NOT_FOUND。** 20 项按 CPU 或硬件可行性首检，{counts["STOP"]} 项停止，{counts["ENGINEERING_ONLY"]} 项工程归档，{counts["HARDWARE_BLOCKED"]} 项 GPU 硬件阻塞。当前联合模型的完整 P96 实测份额 {u:.2%}。边 VJP 替代先有正式原生接口，准确和加速的运行模式存在权衡。本轮完成三个强参照，没有新方案达到 P361 入场。P362 64 结构保持封存，没有启动。GPU 0。 [模型](P362_NequIP_Model_Audit.md) · [20 项](P362_20_Directions_Results.md) · [统计](P362_Paired_Effects.csv)
""")
    put(E/"P362_README.md",f"""
# P358–P362 研究交付

**第二创新点未找到。** 60 个重建开发请求的真实联合模型占 P96 **{u:.2%}**，44/44 份 CIF 与历史档案逐字节一致。90 帧拆分证实一轮能量图和一轮联合反向，分别中位 **{d['forward_ns']/1e6:.3f} ms / {d['backward_ns']/1e6:.3f} ms**，常规分解计时 90 帧结果数值相等，单次新进程重复时 {byte1}/90 帧逐字节一致，首态出现非零的末位差异。 [模型](P362_NequIP_Model_Audit.md) · [实际耗时分解](../P358_nequip_source_and_runtime_audit/P358_Bottleneck_Analysis.md)

20 项首检，{counts["STOP"]} 项停止、{counts["ENGINEERING_ONLY"]} 项工程归档、{counts["HARDWARE_BLOCKED"]} 项 GPU 路径受不可见设备阻塞。P361 完成三条旧强基线各 12 次。P362 封存结构未进入新实验。使用 0 GPU·h。 
   
- [20 项对照](P362_20_Directions_Comparison.csv) · [真实场逐项结果](P362_20_Directions_Results.md)
- [复跑几何](P362_Geometry_Quality.csv) · [配对效应](P362_Paired_Effects.csv) · [正式裁决](P362_GO_STOP_Decision.md)
- [资源](P362_Compute_Cost_Summary.md) · [可写结论](P362_Claim_Evidence_Matrix.md) · [SHA256](SHA256SUMS)
""")
    ideas=[
        ("保守力的可执行 rounding 传播证书","独立判定不同编译 lowering 的力误差上界"),
        ("邻接谱条件与力梯度 Lipschitz 界","区间真实晶胞参数并纳入 cutoff 临界"),
        ("差分解算稳定性与端点敏感度","对过早结束的优化严格构建退化反例"),
        ("等变表示中的输出舍入证书","固定算子收缩图与梯度同核 IEEE 语义"),
        ("联合应变下的离散规约一致性","证明变胞邻接的原布置和测得受影响范围"),
        ("局部势深度的可证分叉区域","先在独立更大 graph 证明影响域不为全图"),
        ("势场稳定性的固定条件压力测试","分开力/应力方向与基准一致范围"),
        ("线上精修故障的归因回放","验证不同失败的因果局部条件"),
        ("错位轨迹的近似准则误差预算","旧结果可保留原结构标签"),
        ("邻居截止函数的梯度界推导","先测出现频次、真实计算设备"),
        ("局部单精度误差的解算后放大","推导幅度瓶颈后与原始 CIF 比较"),
        ("势模型物化后的程序级可迁移分析","查证同源 GPU 权重资产"),
        ("模型中归约路径的原生证据","确定 Python、JIT 和 C++ 算法实际各自的低位"),
        ("更多独立势下的数值质量门","各前向路径检查单位和输出共同定义"),
        ("等价模型权重的可验证导出","证明 dtype 与显示应力一致"),
        ("对重建结构族的边际计算调度方法","先独立估计接受建议计算的价值"),
        ("稳定终态的计算预算与真实选择对照","同时考虑失败和 P95，验证有效 CIF 下界"),
        ("周期多重边唯一性修复的跨后端界","真实不同图不当作相同结构"),
        ("Compiler IR 变换的回退证据","精度或假设破裂时可验证地拒绝变化"),
        ("可核验 end-to-end 系统量化模型","分冷启动、共享波动与单次 CPU/GPU")]
    write_csv(E/"P362_Next_20_Directions_Registry.csv",[dict(id=f"N{i:02d}",proposal=n,gating_test=g,status="DESIGN_ONLY_UNVALIDATED",
           novelty="REQUIRES_DEDUPLICATION",gpu_hours=0) for i,(n,g) in enumerate(ideas,1)])
    print(counts,"final files",len(list(E.glob("P362_*"))))
if __name__=="__main__":main()
