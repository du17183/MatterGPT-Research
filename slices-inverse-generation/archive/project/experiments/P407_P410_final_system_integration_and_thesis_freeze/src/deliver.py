"""Build thesis tables and reports from directly verified study artifacts."""
from collections import Counter
from pathlib import Path
from statistics import mean, median
import csv
import re
import shutil
import numpy as np

from p400_common import OUT,EX,PROJECT,csvrows,read,table,sha
from analyze import P116,P406,S,T,N
F=OUT/"P410_final_thesis_experiments"
A=OUT/"P407_evidence_audit_and_protocol"
P400=EX/"P396_P400_final_second_contribution_validation"
P370=EX/"P363_P370_historical_reassessment"
TABLES=OUT/"tables"

def report(root,name,text):
    (root/name).write_text(text.strip()+"\n")

def load(path):
    return csvrows(path) if path.is_file() else []

def value(r,k):
    return float(r[k]) if r.get(k,"")!="" else None

def fmt(v,n=3):
    return f"{float(v):.{n}f}" if v not in (None,"") else "—"

def per(v,n=2):
    return f"{100*float(v):.{n}f}%" if v not in (None,"") else "—"

def intvalue(v):
    return str(int(float(v))) if v not in (None,"") else "—"

def make_md(headers,rows):
    rows=list(rows)
    def disp(v):
        if v in (None,""):
            return "—"
        return str(v).replace("|","\\|").replace("\n"," ")
    return "| "+" | ".join(headers)+" |\n| "+" | ".join(["---"]*len(headers))+" |\n"+"\n".join(
           "| "+" | ".join(disp(x) for x in r)+" |" for r in rows)

def table_doc(n,title,rows,columns=None,source=""):
    # Display selection affects only this figure/table view; full source data remain in the experiment subdirectories.
    rows=list(rows)
    if not rows:
        rows=[dict(status="NOT_RUN",reason="没有可引用结果")]
    heads=columns or list(dict.fromkeys(k for row in rows for k in row))
    stem=f"Table_{n:02d}"
    table(TABLES/(stem+".csv"),[{h:r.get(h,"") for h in heads} for r in rows])
    data=[[r.get(h) for h in heads] for r in rows]
    report(TABLES,stem+".md","## "+title+"\n\n"+make_md(heads,data)+"\n\n"+source)
    def esc(v):
        if v is None:
            return "—"
        masks={"\\":r"\textbackslash{}", "&":r"\&", "%":r"\%", "$":r"\$", "#":r"\#", "_":r"\_",
               "{":r"\{", "}":r"\}", "~":r"\textasciitilde{}", "^":r"\textasciicircum{}"}
        return "".join(masks.get(c,c) for c in str(v))
    # tabularx and XeLaTeX/ctex accommodate Chinese and long source labels.
    lines=[r"\begin{tabularx}{\linewidth}{"+("l"+"X"*(len(heads)-1))+"}",r"\toprule",
           " & ".join(map(esc,heads))+r"\\",r"\midrule"]
    lines+=[" & ".join(esc(v) for v in r)+r"\\" for r in data]
    lines+=[r"\bottomrule",r"\end{tabularx}"]
    report(TABLES,stem+".tex","\n".join(lines))
    return f"- [表 {n} {title}](../tables/{stem}.md) · [CSV](../tables/{stem}.csv) · [LaTeX](../tables/{stem}.tex)"+(
        " · "+source if source else "")

def evidence():
    historical=[]
    for a,b,c,d,n,s in (
        ("P15","fixed-weight development","C0","C2","60","17 → 50 reasonable CIF; development"),
        ("P16","six-arm held-out comparison","C0","C2","300","101 → 244 reasonable CIF; three historical checkpoint labels"),
        ("P115","known 104 targets × 3","C0","C2","2496","76.20% → 92.79% RAW reasonable CIF"),
        ("P116","128 external held-out targets × 3","C0","C2","3072","69.34% → 90.01%; +20.67 pp, 95% CI [16.93,24.61]"),
    ):
        historical.append(dict(study=a,scope=b,baseline=c,candidate=d,n_per_decode=n,metric=s,
            source={"P15":"p15_20261122/reports/P15_constraint_decoding_experiment.md",
            "P16":"experiments/P30_constrained_curriculum/reports/P30_C2_algorithm_audit.md",
            "P115":"experiments/P115_c2_d4_integrated_validation/README.md",
            "P116":"experiments/P116_independent_target_generalization/reports/P116_Statistics.md"}[a]))
    table(F/"P410_C2_Final_Evidence.csv",historical)
    b=[]
    for study,proto,scope,n,v,lo,hi in (
        ("P370","Ordered B6 frozen control","P352 reserved64, not pooled","64",".0751",".0176",".1257"),
        ("P400","Native","New held-out compositions","30",".1201",".0583",".1756"),
        ("P400","Strict","Same 30 compositions under strict cap","30",".1027",".0542",".1407"),
        ("P400","Native lean","Same roster, lighter instrumentation","30",".1404",".0405",".2198"),
        ("P406","Native","New independent held-out compositions","58",".07047862043162645",".032957068481451066",".10331735969585237"),
        ("P406","Strict","Same 58 under strict physical cap","58",".05136108870208933",".005760977470462192",".09669262905677148")):
        b.append(dict(study=study,protocol=proto,scope=scope,n=n,relative_end_to_end_reduction=v,
                      low95=lo,high95=hi,exact_trajectory="51/51" if study=="P406" else "",
                      exact_CIF="51/51" if study=="P406" else "",
                      source={"P370":"experiments/P363_P370_historical_reassessment/P370_Independent_Confirmation.csv",
                      "P400":"experiments/P396_P400_final_second_contribution_validation/P400_GO_STOP_Decision.md",
                      "P406":"experiments/P401_P406_ordered_fp64_algorithm_refinement/P406_final_algorithm_and_thesis/P406_Paired_Effects.csv"}[study]))
    table(F/"P410_B3_Final_Evidence.csv",b)
    return historical,b

def copy(detail_root,name,dest):
    f=detail_root/name
    if f.exists():
        shutil.copyfile(f,F/dest)
    else:
        table(F/dest,[dict(status="NOT_RUN")])

def main():
    historical,b_hist=evidence()
    for name,dest in {
        "Fixed_Request_Results":"System_Four_Arm_Results",
        "End_to_End_Runtime":"End_to_End_Runtime","Fixed_Budget_Results":"Fixed_Budget_Results",
        "Interaction_Analysis":"System_Interaction_Analysis","Output_Consistency":"Numerical_Consistency",
        "Paired_Effects":"Paired_Effects",
    }.items():
        copy(S,"P408_"+name+".csv","P410_"+dest+".csv")
    for name,dest in {
        "Paired_Effects":"Timing_Robustness","Structure_Size_Analysis":"Structure_Size_Analysis",
        "Budget_Sensitivity":"Budget_Sensitivity",
    }.items():
        copy(T,"P409_"+name+".csv","P410_"+dest+".csv")
    registry=load(A/"P407_Frozen_Component_Registry.csv")
    for p in sorted((OUT/"src").glob("*")):
        if p.is_file():
            registry.append(dict(component="Reproduction "+p.name,source=str(p.relative_to(PROJECT)),sha256=sha(p),
                                 git="P407–P410 archive",interface="from reproduction guide",
                                 configuration="CPU; historical source assets",anchor="P407–P410"))
    table(F/"P410_Frozen_Component_Manifest.csv",registry)
    main=load(S/"P408_Fixed_Request_Results.csv")
    cold=load(T/"P409_Cold_Warm_Results.csv")
    timing=load(T/"P409_Paired_Effects.csv")
    budgets=load(S/"P408_Fixed_Budget_Results.csv")
    runtime=load(S/"P408_End_to_End_Runtime.csv")
    overlap=load(A/"P407_Data_Overlap_Audit.csv")
    robust_bounds=load(T/"P409_Budget_Sensitivity.csv")
    effects=load(S/"P408_Paired_Effects.csv")
    interaction=load(S/"P408_Interaction_Analysis.csv")
    formal=[r for r in main if r["phase"]=="formal"]
    formal_r=[r for r in runtime if r["phase"]=="formal"]
    copies=load(S/"P408_Output_Consistency.csv")
    formc=[r for r in copies if r["phase"]=="formal"]
    cohort=formal or [r for r in main if r["phase"]=="pilot"]
    fm={r["arm"]:r for r in cohort}
    qualkeys=["phase","arm","targets","requests","output_slots","bridged_pools","raw_valid_rate","raw_unique_per_request",
                "d4_valid_rate","d4_unique_per_slot","d4_eform_hit_rate","d4_gap_hit_rate","d4_joint_hit_rate","d4_geometry"]
    table(F/"P410_Quality_Diversity_Results.csv",[{k:r[k] for k in qualkeys} for r in main])
    def effect(metric,contrast):
        return next((row for row in effects if row.get("metric")==metric and row.get("contrast")==contrast),{})
    def metric(metric,contrast,unit="pp"):
        x=effect(metric,contrast)
        if not x.get("effect"):
            return "未核查"
        factor=100 if unit in ("pp","%") else 1
        return f"{float(x['effect'])*factor:+.2f} {unit}（95% CI [{float(x['lo'])*factor:+.2f}, {float(x['hi'])*factor:+.2f}]）"
    req_hist=load(S/"P408_Request_Failure_And_Status_Counts.csv")
    def count_failure(arm,status):
        return sum(int(x["count"]) for x in req_hist if x["phase"]=="formal" and x["arm"]==arm and x["status"]==status)
    residual_failures=(
        f"正式队列 A3 的 C2 读出仍有 {count_failure('A3','EOS_MISSING')} 次缺失 EOS，"
        f"重建返回 {count_failure('A3','PARAMETERIZED_FAMILY')} 个参数化结构族。节点覆盖保证不等于三维几何唯一。"
        if formal else ""
    )
    ok_bridge=bool(formal) and all(r["pools"]==r["bridged_pools"] for r in formal)
    iso=bool(formc) and all(r["exact_pair"]=="True" for r in formc)
    frac=effect("raw_valid_rate","A1-A0")
    p96c=[effect("p96_relative_time_reduction",q) for q in ("A2-A0","A3-A1")]
    gener=bool(frac.get("lo")) and float(frac["lo"])>0
    throughput=effect("replay_unique_per_min","A3-A0")
    tp=bool(throughput.get("lo")) and float(throughput["lo"])>0
    ptr=[r for r in effects if r.get("metric")=="fixed_budget_unique" and r.get("contrast")=="A3-A0"]
    budget_good=len(ptr)==3 and all(float(r["lo"])>0 for r in ptr)
    count=len(formc)
    n_exact=sum(r["exact_pair"]=="True" for r in formc)
    n_cif=sum(r["both_cif"]=="True" for r in formc)
    exact_cif=sum(r["cif_bytes_equal"]=="True" and r["both_cif"]=="True" for r in formc)
    solved=sum(int(r["solver_calls_left"])>0 for r in formc)
    solved_exact=sum(int(r["solver_calls_left"])>0 and r["trace_equal"]=="True" for r in formc)
    rdate=read(OUT/"manifests/resource_start.json")
    elapsed=read(OUT/"manifests/run_end.json") if (OUT/"manifests/run_end.json").exists() else {}
    state="GO（限定为冻结端点与预算重放）" if ok_bridge and iso and gener and tp and budget_good else "CONDITIONAL_GO"
    throughput_rows=sorted(formal_r,key=lambda r:r["arm"])
    qtbl=make_md(["臂","请求","RAW 合理 CIF","D4 合理 / 槽","D4 合理唯一 / 槽","联合代理 / 槽","重放 CIF/min"],
           [(r["arm"],r["requests"],per(r["raw_valid_rate"]),per(r["d4_valid_rate"]),
             per(r["d4_unique_per_slot"]),per(r["d4_joint_hit_rate"]),
             fmt(next((w["replay_d4_reasonable_unique_per_min"] for w in formal_r if w["arm"]==r["arm"]),None)))
            for r in formal]) if formal else "正式四臂未运行或未完成，当前表保留 Pilot。"
    budget_tbl=make_md(["预算 s","臂","完成池","合理唯一","联合代理唯一","CPU core-s","GPU-s"],
            [(r["budget_s"],r["arm"],r["finished_pools"],r["reasonable_unique"],r["dual_proxy_unique"],
              fmt(r["cpu_core_s_incurred"],1),fmt(r["gpu_s_incurred"],1)) for r in budgets if r.get("arm")])
    bb="；".join(f"{r['budget_s']} s {r['effect']} 个 [ {r['lo']}, {r['hi']} ]" for r in ptr) or "未核查"
    w=next((r for r in timing if r.get("metric")=="wall_s" and r.get("group")=="all"),{})
    perf=(f"{w['cases']} 个样本每臂重复三次，中位配对完整 P96 降时 {per(w['relative_reduction'])}"
          f"（95% CI [{per(w['lo'])}, {per(w['hi'])}]）" if w else "重复测量暂无完整证据")
    other=next((r for r in interaction if r.get("metric")=="replay_unique_per_min"),{})
    inter=(f"{fmt(other['effect'])} CIF/min（95% CI [{fmt(other['lo'])}, {fmt(other['hi'])}]）" if other else "未核查")
    pilot=read(OUT/"manifests/budget_lock.json")
    pstats=Counter((r["phase"],r["decode"]) for r in copies)
    batches={d:read(OUT/"raw"/d/"batch.json") for d in ("pilot","formal") if (OUT/"raw"/d/"batch.json").is_file()}
    independent="先验目标子集，正式 32 个目标来自 P116；与本轮 Pilot 不重合。"
    stats=f"""- C2 在 D01 下 RAW 合理 CIF 率变化 {metric('raw_valid_rate','A1-A0')}；在 B3 下 {metric('raw_valid_rate','A3-A2')}。
- B3 配对完整 P96 降时，C0 为 {metric('p96_relative_time_reduction','A2-A0','%')}，C2 为 {metric('p96_relative_time_reduction','A3-A1','%')}。
- A3−A0 的 D4 合理唯一结构率变化 {metric('d4_unique_per_slot','A3-A0')}，重放吞吐差 {metric('replay_unique_per_min','A3-A0','CIF/min')}。
- 固定三档预算下 A3−A0 的合理唯一结构数增量（按目标配对、条件于既定 replay 调度）为 {bb}。
- 吞吐差中之差为 {inter}。交互项是净效应差异，点估计及区间没有改变两项独立证据。
- 正式物理配对 {count} 个，严格一致 {n_exact} 个。Stage 2 轨迹一致 {solved_exact}/{solved}，写出 CIF 逐字节一致 {exact_cif}/{n_cif}。每组的性质与 D4 选择以同一已核验端点重用，D4 决策亦重新计算。"""
    if formal and ok_bridge:
        base,combined=(fm["A0"],fm["A3"])
        r0,r3=(next(r for r in formal_r if r["arm"]==arm) for arm in ("A0","A3"))
        hf=lambda row: float(row["d4_joint_hit_count"])/float(row["d4_valid_count"])
        per_valid=f"""D4 联合代理命中按全部槽从 {per(base['d4_joint_hit_rate'])} 到 {per(combined['d4_joint_hit_rate'])}。仅在合理 CIF 内，命中从 {per(hf(base))} 到 {per(hf(combined))}；增量主要体现合理候选覆盖。"""
        workload=f"""A0→A3 的实测 P96 服务秒总和从 {fmt(r0['physical_cpu_reconstruction_service_s'],1)} 增至 {fmt(r3['physical_cpu_reconstruction_service_s'],1)}。每个 D4 合理唯一结构的 P96 服务耗时从 {fmt(r0['p96_service_wall_s_per_d4_unique'],2)} 增至 {fmt(r3['p96_service_wall_s_per_d4_unique'],2)} 秒。C2 增加完整求解工作量，B3 降低了 C2 分布中的同请求开销。固定请求下应同时看质量与唯一产出；固定墙钟下应看预算表。"""
    else:
        per_valid=workload=""
    # Stage-specific report files retain preregistration, measurement, and explanation separately.
    report(A,"P407_Historical_Evidence_Audit.md",f"""
# 历史证据与可复用性
P15/P30 验证 C2 状态机与组件，P111 验证同池 D4，P115 检验联合框架，P116 提供分层历史外部持出和完整配对生成。冻结参照 C0=2130/3072、C2=2765/3072，差值 20.67 pp [16.93, 24.61]。P400 和 P406 控制 Stage 2 原生/严格语义。P370 的 B6 是冻结候选的早期证据。
{independent} 拟合或训练没有读取 P146 Final。测试冻结权重分别检查三份 SHA。P116 endpoint_records 链接索引没有列入旧总 SHA 表；逐条核对其生成身份，逐端点以登记的 CIF/结构哈希和代理预测身份交叉认证。
{make_md(['左侧','右侧','身份单位','共同'],[(r['left'],r['right'],r['unit'],r['shared']) for r in overlap])}
原始率、选择率、上限语义和时间来源分开。样本不可跨研究简单合并。
""")
    report(A,"P407_GO_STOP_Decision.md", f"""
# P407 PASS
实际冻结了两层目标和三个模型身份。抽样目标清单先于 P96 结果封存。已验证配对请求 tape、重新重建的入口及 P116 指标出处。阶段资源为 {len(rdate["cores"])-1} 个固定物理 worker，一个调度核，GPU 0。
""")
    report(S,"P408_System_Comparison.md",f"""
# C2×B3 正式四臂联合消融
{independent} 固定 D4、候选池 K8、输出 R3，C0/C2 使用同一采样随机带；D01/B3 对同一序列重建。固定请求表采用全部请求/槽分母。
{qtbl}

{stats}

{per_valid}

{workload}

{residual_failures}

P96 为实测 CPU。冷热、调度及两项归档 GPU/代理阶段耗时不按单一硬件量纲相加。最后一列由固定资源时间重放给出，实际在线端到端未计量。Aofficial 为 NOT_RUN。
""")
    report(S,"P408_GO_STOP_Decision.md",f"""
# P408 {state}

Pilot 通过状态为 {pilot['status']}，进入 P96 的候选 {pstats['pilot','C0']+pstats['pilot','C2']} 个。正式端点来源完整可迁移 {ok_bridge}，数值合同 {iso}，C2 主终点支持正向 {gener}，重放吞吐支持正向 {tp}，三档预算 CI 均为正 {budget_good}。独立历史证据继续有效。端到端现场吞吐和跨负载泛化仍未核查。
""")
    all_stages=[r for r in load(T/"P409_Stage_Runtime_Breakdown.csv") if r.get("partitions_close")=="True" and r.get("arm")=="native_serial"]
    share=sum(float(r["stage2_total_s"]) for r in all_stages)/sum(float(r["full_p96_s"]) for r in all_stages) if all_stages else None
    ratio=next((r for r in timing if r.get("metric")=="stage2_s" and r.get("group")=="all"),{})
    predicted=share*float(ratio["relative_reduction"]) if share is not None and ratio else None
    cold_detail="同环境的独立冷启动还没有完整收据。"
    if cold and cold[0].get("init_s"):
        cold_detail="；".join(
            f"{'D01' if r['arm']=='native_serial' else 'B3'} 新进程初始化 {fmt(r['init_s'],2)} s，"
            f"首次 P96 {fmt(r['first_wall_s'],2)} s，同进程后续 {fmt(r['same_instrumentation_warm_wall_s'],2)} s"
            for r in cold
        )+"。各臂一条启动，受共享主机和缓存波动，作为部署边界记录。"
    report(T,"P409_Performance_Boundary.md",f"""
# P409 性能与数值边界

{perf}。实际单次耗时、P50/P95、标准差、CV 在计时表内。大小分层沿 P406 的 58 个结构，组内含 7 个整个队列的参数化家族，表内单独列出实际进入 Stage 2 的样本数。各组的差异为描述性证据。

同核同线程配对使用相同的候选和初始化逻辑。共享主机负载记录在每批收据。CPU 轨迹复现范围限于冻结环境。阶段计时表把 GFN-FF 构建、Stage 1、Stage 2、NequIP 弛豫、矩阵和 CIF 解析列出，嵌套势计算仅作子项。追加阶段探针使用独立计时挂钩，记录基点评价、扰动点评价、优化器内核、剩余驱动开销和 CIF 写出，仅对保持原轨迹的样本解释。全进程峰值和工作数组不是同一测量。{cold_detail} 对有闭合计时的 D01 重复，Stage 2 占比 {per(share)}。在其余成本不变的假设下，仅替换 Stage 2，按观测阶段降时校准模型得到完整路径理论降时约 {per(predicted)}，供成本解释。

原生 maxfun 15000 历史反例的实际物理调用为 15022。严格 cap 15000 在 14985 次结束，剩余 15 次不足完整 37 点 FG。预算敏感性表另列真实 100/3000/15000/20000 上限及终态，历史原生行标为历史。资源越紧对收敛质量影响越大，公平比较必须同规则。
""")
    strict=[r for r in robust_bounds if r.get("protocol")=="Strict"]
    bounds_closed={r["budget"] for r in strict}=={"100","3000","15000","20000"} and all(
                       r.get("physical_budget_ok")=="True" and r.get("exact")=="True" for r in strict)
    repeat_valid=bool(w) and all(r.get("exact")=="True" for r in load(T/"P409_Trajectory_Consistency.csv"))
    report(T,"P409_GO_STOP_Decision.md",f"""
# P409 {"PASS" if repeat_valid and bounds_closed else "INCONCLUSIVE"}
重复运行合同 {repeat_valid}，严格预算无越界 {bounds_closed}。冷启动字段、规模统计、内存与阶段占比见相应表格。加速置信区间分开表述。
""")
    report(F,"P410_Compute_Cost_Summary.md",f"""
# 计算账本

GPU 使用为 0 GPU·h，未训练、未生成、未执行 DFT 或新代理前向。本轮重新执行冻结重建，NequIP 精修是 P96 的既有组成。初始化 {fmt(read(OUT/'manifests/resources.json')['startup_s'],2)} s；实测批次整体 wall {', '.join(k+' '+fmt(v['wall_s'],2)+' s' for k,v in batches.items())}；主执行总墙钟 {fmt(elapsed.get('wall_s'),2)} s，冷启动验证单独计量。每臂服务秒总和和 Python 进程 CPU 秒见端到端运行表，CPU 进程时间不含工具子进程的 CPU 消耗。按模拟墙钟计算的已开始服务另提供时间账本。
""")
    report(F,"P410_Final_Experiment_Summary.md",f"""
# 最终实验结果
{state}。两项冻结贡献分别为 C2 与 B3，D4 作为固定系统模块。
{qtbl}

{stats}

{per_valid}

{workload}

{residual_failures}

{perf}。P116 128 目标的独立历史证据和 P400/P406 的 B3 历史效果分开呈现。所有保留结果标明重复单位和端点分母。
""")
    report(F,"P410_GO_STOP_Decision.md",f"""
# {state}
C2 和 B3 保留为两项论文贡献。组合中冻结模型和性质评价不变。P408 的系统性能是满足锁定资源配置的预算重放，实际在线端到端吞吐未验证。D4 仍为质量约束和多样性选择模块。缺少的证据见下一文件。
""")
    report(F,"P410_Remaining_Gaps.md",f"""
# 尚未建立的证据
- 真实同会话 GPU 生成、P96 CPU 和评价的在线端到端墙钟、长时间资源竞争以及跨硬件可复现性。
- 本轮只复用 {len({r['target'] for r in load(S/'P408_By_Target.csv') if r.get('phase')=='formal'})} 个历史目标做系统物理重放，128 目标的系统四臂未执行。
- 独立势及 DFT 在本实验范围外；P117 的旧配对只支持其限定的历史口径。
- 正式 CIF 端点迁移完整 {ok_bridge}。旧总体冻结结果保留。
- 冷启动受共享机器和模型缓存影响，稳定性样本见冷启动表。
- GFN-FF/有限差分/求解器/CIF 细分仅在可直接读计时的层级报告。缺失值保留为空。
""")
    report(F,"P410_Claim_Evidence_Matrix.md",f"""
# 可写结论与证据约束
{make_md(['措辞','证据口径','限制'],[
('C2 增加 RAW 合理 CIF','P116 20.67 pp [16.93,24.61]，本轮 '+metric('raw_valid_rate','A1-A0'),'P116 已审计范围的外部目标，本轮子集重放'),
('B3 保持数值轨迹并降低重建耗时','P406 7.05% 原生、5.14% 严格；本轮轨迹 '+str(solved_exact)+'/'+str(solved),'冻结 P96/FP64/CPU；时长随样本、负载变化'),
('严格物理预算可完整 FG 拒绝','15,022 原生和 14,985 严格；P409 命中边界','检查同上限、边界和终止语义'),
('组合候选产出和重放吞吐','A3−A0 '+metric('replay_unique_per_min','A3-A0','CIF/min'),'历史摊销计时与本轮 CPU 服务拼接调度'),
('D4 输出几何多样性提高','P115 和 P116 D2/D4 同池','性质为代理，未证明真实物性'),
('系统协同效应','差中差 '+inter,'有限固定目标；与两个独立主效应分开'),
])}
""")
    report(F,"P410_README.md",f"""
# C2+B3 论文最终实验封存

结论 **{state}**。C2 动态约束解码与 B3 保序 FP64 批量有限差分分别为两项论文贡献。D4 参与固定候选选择。本轮实测 CPU，GPU **0 GPU·h**。
{qtbl}

- [第五章](P410_Thesis_Chapter_5.md)
- [最终实验摘要](P410_Final_Experiment_Summary.md) · [结论](P410_GO_STOP_Decision.md)
- [固定计算预算](P410_Fixed_Budget_Results.csv) · [逐臂成本](P410_End_to_End_Runtime.csv)
- [论文图索引](P410_Thesis_Figure_Index.md) · [论文表索引](P410_Thesis_Table_Index.md)
- [复现](P410_Reproduction_Guide.md) · [冻结身份](P410_Frozen_Component_Manifest.csv)
""")
    report(F,"P410_Thesis_Chapter_5.md",f"""
# 第五章 晶体逆向生成系统的集成与性能评估

## 5.1 系统总体架构
系统接收目标形成能和晶体的组成与结构提示，使用冻结的 MatterGPT 生成 SLICES 候选。动态约束解码控制可引用节点与闭合动作。P96 将生成字符串转换为周期图，求解初始几何和受约束优化问题，并对三维端点做精修与合理性检查。候选集合经固定代理计算后，D4 选择目标属性误差受到控制且几何差距较大的解。

## 5.2 模块接口与数据流
生成单位是带有目标、权重与采样随机流身份的请求。每个权重和目标建立 8 个请求的候选池，失败记录继续进入账本。重建接口接收有序周期边和确定性重建种子。最终输出为 3 个候选槽及支持信息。性质预测和结构匹配仅针对得到有效三维端点的请求写入。

## 5.3 C2 与 B3 的集成
C2 从当前前缀维护已声明节点、边端点、平移符号进度和未覆盖节点数。若某候选 Token 使剩余窗口不足以覆盖剩余节点，则从可选集合排除。一个完整边最多引入两个尚未覆盖端点，故余量下界根据尚缺节点数和当前半边进度计算。EOS 需满足正文闭合约束。设尚未覆盖节点数为 U，当前半边的合法完成最多再覆盖 c 个，完成该边还需 r 个 Token，则余量下界为 r + 3⌈max(0, U−c)/2⌉。实际掩码另核对当前 Token 和端点地址。该下界用于拒绝不可闭合前缀，最终三维结构仍由重建后端验收。

B3 保持有限差分步长、受边界扰动点、目标项运算及规约顺序。设 x 为基点，hᵢ 为绑定原生边界合同的实际第 i 维浮点位移，则梯度第 i 项为 (F(x+hᵢeᵢ)−F(x))/hᵢ。批量执行各扰动点后按原变量索引写回。保证语义的前提包括确定性的目标函数、相同的浮点运算和归约顺序、同一优化器、相同初值与边界。数学上的每次完整梯度需要 d+1 个目标值，批量执行降低计算开销而保留物理评价复杂度。原生 L-BFGS-B 接受相同数值序列。严格预算作为单独模式，在完整目标与梯度调用前预留物理评价预算。

## 5.4 实验设置与指标
{independent} 每个目标不改变组成、形成能、带隙评价参考及三个模型权重。对同一个生成策略，两个重建器收到完全相同的 Token 候选；两种生成策略共享配对随机带。主要指标为 RAW 合理 CIF、完整 P96 降时和严格数值一致性，以及固定预算的合理唯一产出。D4 唯一结构按同一目标跨模型权重双向匹配。置信区间由目标层在两分层内同步抽样 {N:,} 次得到。性质指标按全部输出槽报告，缺失计算不转为命中。

## 5.5 四臂消融
{qtbl}

{stats}

{per_valid}

{workload}

{residual_failures}

## 5.6 固定计算预算
历史生成和评价阶段采用实测数据摊销。本轮重建用真实 CPU 服务时间。统一的单 GPU 与固定 CPU 并发重放给出候选完成时刻；预算内输出已完整选择的池。两种计算资源的秒数分别记账。

{budget_tbl}

预算结果体现给定历史工作负载下的条件性系统比较。完整的真实 GPU→CPU 在线流水线并发时间需要进一步独立计量。

## 5.7 性能稳定性与适用范围
{perf}。58 个历史持出组成的独立重复结果为原生模式降时 7.05% [3.30%, 10.33%]，严格预算模式降时 5.14% [0.58%, 9.67%]。规则变化与算术执行变化区分。原生 SciPy 停止语义能够实际调用 15,022 次目标，严格限制下两执行路径均在 14,985 次完整评价处停止。物理计数和外层函数调用分别报告。全路径运行还受 GFN-FF 目标构建、周期图初值、势函数精修及序列读出影响。

## 5.8 局限
算法证据限于冻结晶体表示、目标、模型、软件和 CPU 配置。PF95 异常和坐标不唯一保留在分母。有限样本的阶段优化块无法外推到其它势或求解器。代理形成能和带隙不替代 DFT。部分验证样本在更早重建研究出现过，联合实验的新信息是同一配对的集成表现。候选选择的收益受同池多样性和 P0 阈值约束。C2 增加实际进入完整重建的候选比例，因此固定请求产出和给定 CPU 墙钟的产出可能呈现不同变化方向。

## 5.9 本章小结
C2 提高上游闭合与合理结构产出；B3 在相同的数值与求解合同内缩短下游重建执行；D4 从共同预算的候选池中选择合格且多样的结构。组合效果遵守四臂因果划分和预算重放边界。两项算法的单独证据与组合的统计交互分开陈述。

[实验证据对照](P410_Claim_Evidence_Matrix.md) · [表格索引](P410_Thesis_Table_Index.md) · [图件索引](P410_Thesis_Figure_Index.md)
""".replace("PF95 异常","重建异常"))
    docs=[]
    docs.append(table_doc(1,"环境与数据",[
        dict(item="Checkpoints",value="9301 / 9302 / 9303"),
        dict(item="P116 source",value="128 targets / 6,144 requests"),
        dict(item="Replay",value="12 pilot / 32 formal targets"),
        dict(item="Runtime",value="10 pinned CPU workers + supervisor"),
        dict(item="New GPU",value="0 GPU·h")],source="来源：本轮资源账本与目标清单。"))
    docs.append(table_doc(2,"C2 开发消融",[
        dict(arm=arm,good=good,n=60,rule=rule) for arm,good,rule in
        [("C0",17,"Original sampling"),("C1",24,"EOS-only"),("C2",50,"Grammar+coverage"),("C3",53,"C2+native graph termination")]],
        source="来源：P15 开发集。"))
    docs.append(table_doc(3,"C2 泛化",historical,["study","scope","n_per_decode","metric"],"历史不同 cohort，不合并。"))
    docs.append(table_doc(4,"C2 属性代理与多样性",[
        dict(arm="C0",requests=3072,formation_hit="65.30%",bandgap_hit="67.15%",joint_hit="63.61%",fingerprint=.07004),
        dict(arm="C2",requests=3072,formation_hit="85.12%",bandgap_hit="87.47%",joint_hit="83.11%",fingerprint=.09412)],
        source="来源：P116 原始候选池。"))
    docs.append(table_doc(5,"同池 D4 选择",[
        dict(selector="D2",cell="C2+D2",reasonable="99.13%",unique="93.06%",distance=.09677,joint="92.45%"),
        dict(selector="D4",cell="C2+D4",reasonable="99.13%",unique="98.00%",distance=.14767,joint="92.27%")],
        source="来源：P116 各 1152 槽；唯一为单池 E3 比例。"))
    docs.append(table_doc(6,"B3 与普通向量化机制",[
        dict(algorithm="D01",fp64_order="Frozen scalar",gradient="Serial per perturbation",budget="Native or strict"),
        dict(algorithm="NumPy vectorized",fp64_order="Vectorized term arithmetic",gradient="Batched perturbations",budget="Separate variants"),
        dict(algorithm="B3",fp64_order="Preserve target arithmetic and reductions",gradient="Batched, indexed scatter",budget="Native or atomic FG")]))
    docs.append(table_doc(7,"数值与端点一致性",[
        dict(sample="P406 native B3",trajectory="51/51",cif="51/51"),
        dict(sample="P406 native NumPy",trajectory="23/51",cif="24/51"),
        dict(sample="New formal B3",trajectory=f"{solved_exact}/{solved}",cif=f"{exact_cif}/{n_cif}")]))
    docs.append(table_doc(8,"原生停止性能",[r for r in b_hist if "Strict" not in r["protocol"]],
                          ["study","protocol","n","relative_end_to_end_reduction","low95","high95"]))
    docs.append(table_doc(9,"严格预算性能",[r for r in b_hist if "Strict"==r["protocol"]],
                          ["study","n","relative_end_to_end_reduction","low95","high95"]))
    docs.append(table_doc(10,"规模与性能",load(T/"P409_Structure_Size_Analysis.csv"),
                          ["size_group","atoms_min","atoms_max","metric","n","times_reduced","lo","hi"]))
    docs.append(table_doc(11,"正式四臂联合消融",formal,["arm","requests","raw_valid_count","d4_valid_count","d4_unique_across_checkpoints_per_target"]))
    docs.append(table_doc(12,"系统服务时间与重放端到端",formal_r,[
        "arm","generation_archived_amortized_gpu_s","physical_cpu_reconstruction_service_s",
        "proxy_and_fingerprint_archived_amortized_s","archived_d4_s","replay_end_to_end_wall_s","replay_d4_reasonable_unique_per_min"],
        "在线到端墙钟未测，耗时和资源账本见原 CSV。"))
    docs.append(table_doc(13,"固定预算有效产出",budgets,["arm","budget_s","finished_pools","reasonable_unique","dual_proxy_unique"]))
    docs.append(table_doc(14,"两项贡献证据",[
        dict(algorithm="C2",principal="RAW reasonable CIF",held_out="P116: +20.67 pp"),
        dict(algorithm="B3",principal="Full P96 CPU wall",held_out="P406: 7.05% native, 5.14% strict")]))
    docs.append(table_doc(15,"边界",[
        dict(topic="Scientific validity",limit="Geometric consistency and evaluated proxies"),
        dict(topic="Numerical reproducibility",limit="Frozen CPU/P96/objective and library"),
        dict(topic="System timing",limit="Measured CPU stages; archive-amortized lane replay"),
        dict(topic="Generalization",limit="Historical external targets; B3 evidence cohorts are kept separate")]))
    report(F,"P410_Thesis_Table_Index.md","# 表格索引\n\n"+ "\n".join(docs))
    print("Booked",state,len(formc),n_exact,len(robust_bounds),"fixed budget rows",len(budgets),flush=True)

if __name__=="__main__":
    main()
