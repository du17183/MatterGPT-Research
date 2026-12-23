"""Write independent decision cards, a versioned register, and aggregate evidence."""
from collections import Counter
import csv
import hashlib
import json
from pathlib import Path
import re

from cards import CARDS

HOME=Path(__file__).resolve().parents[1]
EXP=HOME.parent
HIST=EXP/"P122_20_algorithm_discovery"
SOURCE_DIRS=[
    HIST,EXP/"P123_periodic_multi_edge_audit",EXP/"P124_gauge_consistent_multi_edge_geometry",
    EXP/"P125_i02_multiedge_neural_learning",EXP/"P126_i03_cycle_space_token_transformer",
    EXP/"P127_i04_topology_sparse_attention"]
LEGACY={
1: dict(n=105,primary=["T_residual","GNN_residual"],relative=-.0023545101466112533,stats="−0.235%，RMS 绝对差 CI [−0.0003425, +0.0001722]",
        report="../P122_20_algorithm_discovery/I01_residual_geometry_transformer/GO_STOP_Decision.md"),
2: dict(n=182,primary=["完整多边","七维摘要"],relative=.0004065866,stats="+0.041% [0.022%, 0.064%]",
        report="../P125_i02_multiedge_neural_learning/P125_GO_STOP_Decision.md"),
3: dict(n=120,primary=["Cycle","局部边"],relative=.003938,stats="+0.394% [0.185%, 0.638%]",
        report="../P126_i03_cycle_space_token_transformer/GO_STOP_Decision.md"),
4: dict(n=117,primary=["两跳稀疏","全图"],relative=-.003693,stats="−0.369% [−0.662%, −0.117%]",
        report="../P127_i04_topology_sparse_attention/GO_STOP_Decision.md")
}
CHECKS={
17: "此前 P120 问题在 P121 J 的独立结果为固定合格数时节省 0.00%。",
18: "原生 Stage 1 从同注册 P6 目标读取。CPU 目标函数调用记录明确区分于势函数调用。",
19: "隐式法需要额外局部固定点证据。分别保存一阶、二阶以及求解端点回执。",
20: "安装的原生 SLICES v4.0.2 已使用 3(N−1)+k 的 cocycle 和晶胞长度变量。"
}


def read(p):
    with p.open() as f:
        return json.load(f)


def csvrows(p):
    with p.open() as f:
        return list(csv.DictReader(f))


def jsonl(p):
    with p.open() as f:
        return [json.loads(s) for s in f]


def write(p,s):
    with p.open("x") as f:
        f.write(s.rstrip()+"\n")


def csvout(p,rows):
    with p.open("x",newline="") as f:
        fields=list(dict.fromkeys(k for r in rows for k in r))
        r=csv.DictWriter(f,fields)
        r.writeheader()
        r.writerows(rows)


def s(value,style=".5f"):
    if value is None:
        return "—"
    return format(value,style)


def effect(d):
    if not d or "relative" not in d:
        return "不适用"
    ci=d["relative_ci"]
    return f"{d['relative']:+.3%} [{ci[0]:+.3%}, {ci[1]:+.3%}]"


def contrast(d):
    if not d:
        return "未进行终点评价"
    return "，".join([f"RMS {effect(d['fractional_rms'])}",
                     f"严格匹配 {d['match']['delta']*100:+.2f} pp",
                     f"几何合法 {d['legality']['delta']*100:+.2f} pp",
                     f"晶胞误差改善 {d['cell_metric']['relative']:+.2%}"])


def report(k,x):
    tag=f"I{k:02}"
    p=HOME/tag
    name,method,position,literature=CARDS[k]
    has=bool(x.get("summary"))
    is_opt=k in (18,19)
    if not (p/"Experiment_Protocol.md").exists():
        what="../Optimizer_Protocol.md" if k>=18 else "../Experiment_Protocol.md"
        write(p/"Experiment_Protocol.md",f"# {tag} 执行合同\n\n在正式目标评价前锁定。详见 [规则和冻结边界]({what})。")
    phase="../Physical_Protocol.md" if k==15 else "../Optimizer_Protocol.md" if k>=18 else "../Experiment_Protocol.md"
    write(p/"Historical_Audit.md",f"""# {tag} 历史证据

【已直接核查】I01–I04 原始裁决都为 STOP。P125 确认 25,225 个源身份，完成按 E2/组成隔离的早期 Pilot。当前比较使用新共享发现面板，历史源用途只作代码、基线与规约复核。{CHECKS.get(k,"候选数据边界按本轮共同分折。")}

[旧登记](../../P122_20_algorithm_discovery/P122_20_Directions_Registry_v2.csv) · [旧几何结果](../../P125_i02_multiedge_neural_learning/P125_GNN_Results.md) · [合同]({phase})。
""")
    refs="、".join(f"[{t}]({u})" for t,u in literature)
    write(p/"Literature_Review.md",f"""# {tag} 一手文献对照

2026-12-02 核对。{position}

一手论文入口见 {refs}。
""")
    write(p/"Algorithm_Design.md",f"""# {tag} {name}

{method}

[分方向先验](Experiment_Protocol.md) · [共同指标](../Experiment_Protocol.md)。
""")
    entry="src/campaign.py" if k<17 and k!=15 else "src/fit_force.py" if k==15 else "src/routing_gate.py" if k==17 else "src/optimizer.py"
    check=x.get("mechanism") or x.get("derivative")
    check_text=("数值前置见\n\n    "+json.dumps(check,ensure_ascii=False)) if check else "逐请求身份和端点在原始证据文件。"
    write(p/"Implementation.md",f"""# {tag} 实现和验证

【已直接核查】CPU 执行。设计和运行代码入口放在本轮独立目录。{check_text}

[入口](../{entry}) · [统一评价](../src/fit.py) · [逐方向机器回执](result.json)。
""")
    curves=[]
    paths=sorted(p.glob("*/curve.csv"))
    if (p/"optimizer_learning_curve.csv").exists():
        paths.append(p/"optimizer_learning_curve.csv")
    for v in paths:
        curves.extend({"arm":v.parent.name if v.name=="curve.csv" else r["arm"],"status":"RAN",**r} for r in csvrows(v))
    csvout(p/"Training_Curves.csv",curves or [{"arm":"—","status":"NOT_RUN","reason":x.get("reason","仅前置诊断")}])
    if has:
        tab=[ "| 实验臂 | N | 坐标 RMS | SPD | 严格匹配 | 几何合法 | 边长 MAE Å | 每端点模型 ms |",
             "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |"]
        for arm,v in x["summary"].items():
            tm=v.get("model_s")
            if "_Iter" in arm:
                tm=None # intermediate timing was inherited from the whole K-step trace
            tab.append(f"| {arm} | {v['n']} | {s(v.get('fractional_rms'))} | {s(v.get('cell_metric'))} | {v['match']} | {v['legality']} | {s(v.get('edge_MAE_A'))} | {s(1000*tm if tm is not None else None,'.3f')} |")
        pstr="\n".join(tab)
        ncap=next(iter(x["summary"].values()))["n"]
        primary=x.get("primary",["Monotone","P6Analytic"] if k==18 else ["Unroll","InitFixed"])
        en="相对 "+primary[1]+"，"+primary[0]+" 的主比较为 "+contrast(x.get("comparison",x.get("independent")))+"。"
        write(p/"Pilot_Results.md",f"""# {tag} Pilot 结果

【已直接核查】发现样本 {ncap}。匹配、合法的失败仍在分母。坐标 RMS 和 SPD 越低越好。区间以共享 E2 组配对计算。{en}
 
{pstr}

[原始结果](result.json)。
""")
    else:
        write(p/"Pilot_Results.md",f"# {tag} Pilot\n\n正式训练/终点为 **{x.get('test','NOT_RUN')}**。\n\n{x.get('reason','前置机制检查终止')}。详见 [回执](result.json)。")
    abs_lines=[f"- {key} 相对本方向固定对照。{contrast(v)}。" for key,v in x.get("auxiliaries",{}).items()]
    if x.get("native"):
        abs_lines.append("- 相对统一原生 Stage 1。"+contrast(x["native"])+"。")
    if x.get("against_equal_depth_single"):
        abs_lines.append("- I07 两次共享与匹配推理深度的单步网络。"+contrast(x["against_equal_depth_single"])+"。")
    for field,message in (("against_more_supervised","额外普通监督"),("against_untrained","无预训练"),
                          ("force_vs_gradient","同调用一次力梯度"),("stress_increment","附加应力"),
                          ("against_stage1","原生 Stage 1"),("against_stage2","原生 Stage 2")):
        value=x.get(field)
        if isinstance(value,dict):abs_lines.append(f"- 相对{message}。{contrast(value)}。")
    if k==15 and (p/"fixed_force_descriptive.json").exists():
        d=read(p/"fixed_force_descriptive.json")
        abs_lines.append("- 固定力步相对 Stage 1 的描述性对照。"+contrast(d["comparisons"]["Stage1"])+"。 [回执](fixed_force_descriptive.json)。")
    if k==7 and (p/"independent_first_step/result.json").exists():
        add=read(p/"independent_first_step/result.json")
        val=add.get("comparisons",{}).get("OrdinaryFirst")
        abs_lines.append(f"- 已固定的新面板单步补证 {add['status']}。{contrast(val)}。[回执](independent_first_step/result.json)。")
    write(p/"Ablation_Results.md",f"# {tag} 消融\n\n"+("\n".join(abs_lines) if abs_lines else "本方向按先验门槛结束或仅进行数学检查，神经消融 NOT_RUN。"))
    budget=x.get("equal_arithmetic")
    ctext=f"主要算术匹配回执 {json.dumps(budget,ensure_ascii=False)}。" if budget else ""
    costfile=p/"cost.csv"
    arm_count=len(csvrows(costfile)) if costfile.exists() else len(set(v["arm"] for v in curves if v["status"]=="RAN"))
    calltext=""
    if is_opt and has:
        calltext="\n\n"+ "\n".join(f"- {a} · 平均目标调用 {s(v['solver_calls'],'.2f')} · 平均原生入口加 solver {s(v['stage12_s'],'.5f')} 秒"
                                  for a,v in x["summary"].items())
    write(p/"Compute_Cost.md",f"""# {tag} 计算成本

【已直接核查】CPU 方向记录 {x.get('wall_s',0):.2f} s，含本目录的评价和配置特有步骤。训练臂 {arm_count} 个，所有可复用公共成本按原始回执计一次。GPU·h 0。{ctext}{calltext}

[实际学习曲线与调用信息](Training_Curves.csv) · [结果](result.json) · [公共预算](../P134_Compute_Cost_Summary.md)。
""")
    # Preserve reasons for gating even when a secondary contrast looks favorable.
    if k==15:
        reason="力与能量超过等参数几何网，但同势调用的固定力步有更低 RMS，且严格匹配低于 Stage 1；本轮不扩训"
    elif "reason" in x:
        reason=x["reason"]
    elif k==18:
        reason=f"达到 P6 目标非劣的端点 {x['passing_same_objective']}/{x['fold_n']}，总用时效应 {x['speed_gain']:+.2%}"
    elif is_opt:
        reason="同预算展开路径的独立终点未通过预设实用量"
    else:
        reason="主比较未同时通过效应量、结构护栏与算术匹配的门槛" if not x.get("gate1") else "实际系统路径证据仍不足"
    write(p/"GO_STOP_Decision.md",f"""# {tag} 裁决

**{x['status']}。**

【已直接核查】Gate 1 {'PASS' if x.get('gate1') else '未通过'}。Gate 2 {'PASS' if x.get('gate2') else '未通过'}。{reason}。

【由数据推断】本项结论适用于已认证发现数据及已跑配置。单训练 Seed 不估计跨 Seed 异质性。前置门槛排除项未进入模型终点。

[Pilot](Pilot_Results.md) · [消融](Ablation_Results.md) · [资源](Compute_Cost.md)。
""")
    return arm_count


def resource_logs():
    a=[]
    for p in sorted((HOME/"logs").glob("*.resources.txt")):
        z={}
        for l in p.read_text().splitlines():
            for field in ("User time (seconds)","System time (seconds)","Maximum resident set size (kbytes)","Exit status"):
                m=re.search(re.escape(field)+r":\s+([0-9.]+)",l)
                if m:
                    z[field]=float(m.group(1))
            if "Elapsed (wall clock)" in l:
                z["elapsed"]=l.split("): ",1)[-1].strip()
        z["run"]=p.stem.replace(".resources","")
        a.append(z)
    return a


def rank_row(i,row):
    if i<=4:
        originality={1:35,2:25,3:30,4:22}[i]
    else:
        originality={5:31,6:32,7:49,8:38,9:34,10:30,11:28,12:40,13:36,14:45,
                     15:37,16:45,17:18,18:34,19:42,20:38}[i]
    d=row.get("rms_relative")
    proven=row["gate1"]=="PASS"
    system=row["gate2"]=="PASS"
    benefit=80 if proven else min(45,max(5,20+400*d)) if isinstance(d,float) else 8
    practical=85 if system else 23 if i in (6,7,11,16) else 12 if row["n"] else 5
    data=75 if row["n"]>=192 else 61 if row["n"] else 40
    cost=max(45, 85-min(40,int((row.get("dir_cpu_wall_s") or 0)/12))) if not row["gpu_h"] else 55
    link=85 if i in (1,6,7,15,16,18,19,20) else 78
    total=(25*originality+25*benefit+20*practical+10*data+10*cost+10*link)/100
    return dict(direction=row["id"],score=round(total,2),originality=originality,independent=round(benefit,2),
                practical=practical,data=data,cost=cost,link_to_A1=link,eligible=proven and system)


def main():
    ready={i:read(HOME/f"I{i:02}"/"result.json") for i in range(5,21)}
    supplement=read(HOME/"I07/independent_first_step/result.json")
    a=read(HOME/"data/A_summary.json")
    b=read(HOME/"data/B_summary.json")
    rows=[]
    arm_tot=0
    for i in range(1,21):
        key=f"I{i:02}"
        if i<=4:
            x=LEGACY[i]
            rows.append(dict(id=key,status="STOP",dataset="历史独立发现",n=x["n"],gate1="FAIL",gate2="FAIL",
                         primary_candidate=x["primary"][0],primary_control=x["primary"][1],rms_relative=x["relative"],
                         rms_CI=x["stats"],gpu_h=0,dir_cpu_wall_s=None,evidence=x["report"]))
            continue
        x=ready[i]
        arm_tot+=report(i,x)
        main=x.get("primary",["Monotone","P6Analytic"] if i==18 else ["Unroll","InitFixed"] if i==19 else ["—","—"])
        comp=x.get("comparison",x.get("independent",{})).get("fractional_rms")
        test=next(iter(x.get("summary",{}).values()),{})
        code=x.get("test","RAN")
        rows.append(dict(id=key,status=x["status"],dataset=code,n=test.get("n",x.get("n",0)),
            gate1="PASS" if x.get("gate1") else "FAIL",gate2="PASS" if x.get("gate2") else "FAIL",
            primary_candidate=main[0],primary_control=main[1],rms_relative=comp["relative"] if comp else None,
            rms_CI=effect(comp),gpu_h=0,dir_cpu_wall_s=x.get("wall_s",0),evidence=f"{key}/GO_STOP_Decision.md"))
        arm=x.get("summary",{}).get(main[0],{})
        baseline=x.get("summary",{}).get(main[1],{})
        for field in ("fractional_rms","cell_metric","match","legality","edge_MAE_A","model_s"):
            rows[-1]["candidate_"+field]=arm.get(field)
            rows[-1]["control_"+field]=baseline.get(field)
    csvout(HOME/"P134_Algorithm_Comparison.csv",rows)
    ranks=sorted((rank_row(i,row) for i,row in enumerate(rows,1)),key=lambda r:(not r["eligible"],-r["score"],r["direction"]))
    csvout(HOME/"P134_Ranking_Scores.csv",ranks)
    tab=["| 方向 | 主要对照 | 规模 | 相对 RMS 改善（95% CI） | Gate 1/2 | 裁决 |","| --- | --- | ---: | --- | --- | --- |"]
    for r in rows:
        tab.append(f"| [{r['id']}]({r['evidence']}) | {r['primary_candidate']} / {r['primary_control']} | {r['n'] or '—'} | {r['rms_CI']} | {r['gate1']}/{r['gate2']} | {r['status']} |")
    ct=Counter(r["status"] for r in rows)
    more=supplement.get("comparisons",{}).get("OrdinaryFirst")
    native=supplement.get("comparisons",{}).get("Stage1")
    extra=f"I07 单步独立补证为 {supplement['status']}，{supplement.get('independent_n',supplement.get('count',0))} 个认证对。相对同预算第一步，{contrast(more)}。相对 Stage 1，{contrast(native)}。"
    write(HOME/"P134_All_20_Directions_Results.md",f"""# 20 个方向的完整筛选

【已直接核查】历史 I01–I04 保留。本轮 16 个方向逐项完成最低筛选或按前置合同停止。方向裁决 {dict(ct)}。不同方向独立面板或共用 Discovery，样本数不能相加为独立训练实验。

## 固定数据和基线

数据 B 共 {b['counts']['train']} 训练、{b['counts']['validation']} 校准、{b['counts']['discovery']} Discovery。A 认证真几何 {a['admission']['ADMITTED']}/{sum(a['admission'].values())}。Final 未打开，身份候选 {b['final_unopened']}。此前完整原生 SLI2Cry 保留为历史参照，未在整个 Discovery 上重新做 Stage 3。所有神经发现臂有同请求的 Stage 1/2、零残差、公共 GNN/Transformer；I15 使用等输入本地子集，I18–I20 用独立绑定的原生参数。新的 P6 同条件回放见 I18/I19。

## 完整比较

{chr(10).join(tab)}

## 补证与非独立信号

【已直接核查】{extra} 初次补证入口遇到列名检查的运行错误，停在数据认证之前，保留原错误日志，修复路径仅接受预定五份面板。主比较仍沿用原来裁决。

【由数据推断】当前阶段的跨方向比较属于筛选。固定测试基线与未经重训的 Stage 1/2 能防止从较弱神经基线误归因。Gate 1/2 未经过的数值不能当作论文创新点确认。

[数据](data/B_summary.json) · [冻结最终面板](manifests/panels.sha256) · [明细 CSV](P134_Algorithm_Comparison.csv)。
""")
    resources=resource_logs()
    csvout(HOME/"P134_Compute_Process_Resources.csv",resources)
    user=sum(z.get("User time (seconds)",0)+z.get("System time (seconds)",0) for z in resources)
    trained=sum(int(r["n"]>0 and ready[i].get("summary") is not None) for i,r in enumerate(rows,1) if i>=5)
    write(HOME/"P134_Compute_Cost_Summary.md",f"""# 计算量结算

【已直接核查】GPU 总用量 0 GPU·h。执行环境的 NVIDIA 驱动探测失败，未初始化设备。CPU 已完成 {trained} 个有正式端点评价的方向，训练臂/低监督补证档/优化训练合计 {arm_tot} 个，不计共享神经基线 2 个。可回收 GNU time 进程日志累计用户态和内核态 {user/3600:.3f} CPU·h（下界）。I05–I12 同进程的初始顺序任务在 I13 人工中断，缺少本进程最后 CPU 计数，所有独立方向/臂墙钟保留。多个训练臂和数据阶段可并发，不能加总这些墙钟冒充整批 CPU 时间。相同神经和原生基线只拟合或评价一次，除 I15 单独等预算子集。

【已直接核查】Dataset A 身份认证 {a['wall_s']:.2f} s，本轮数据端到端墙钟 {b['total_wall_s']:.2f} s，原生 B 部分 {b['native_wall_s']:.2f} s。各臂的实际算术与秒数见独立 cost 和曲线。算术计 Linear/Attention 的核心乘加前后向，下界不含散射、特征构建、所有辅助损失与优化器常数项。

【已直接核查】I15 冻结势单点计入其物理成本，P6 目标函数调用与原生几何成本分开列示。当前没有 DFT 和终端 Stage 3 新全量复评。原生日志总时间不作为新端到端净速度证据。

[实际进程资源](P134_Compute_Process_Resources.csv) · [历史验收](logs/frozen_postcheck.log) · [设备证据](logs/device_probe.txt)。
""")
    novelty=[ "# 一手文献与重合风险", "", "2026-12-02。I01–I04 的既有查新保留。I05–I20 的“区别”限于本地机制，实验未通过时不能用区别本身建立原创性。", ""]
    for k,(name,_,delta,sources) in CARDS.items():
        novelty.append(f"- [I{k:02} {name}](I{k:02}/Literature_Review.md)。{delta} " + "、".join(f"[{t}]({u})" for t,u in sources)+"。")
    write(HOME/"P134_Literature_Novelty_Audit.md","\n".join(novelty))
    rank_tab=["| 方向 | 综合分 | 原创 | 信号 | 实用 | 数据 | 成本 | 衔接 | 双门候选 |","| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |"]
    for r in ranks:
        rank_tab.append("| "+" | ".join(str(r[k]) for k in ("direction","score","originality","independent","practical",
                                                                  "data","cost","link_to_A1","eligible"))+" |")
    write(HOME/"P134_Final_Innovation_Ranking.md",f"""# 第二创新点候选排序

【由数据推断】按 25/25/20/10/10/10 打分。原创及衔接是明示的审阅评分，独立证据和实用等级由门和观测效果约束。数据与资源分用于描述现有证据成本。分数只是复盘顺序，双门同时通过才可被提名。发现集的排名不能当独立复验。

{chr(10).join(rank_tab)}

[评分脚本](src/archive.py) · [逐项打分](P134_Ranking_Scores.csv)。
""")
    cands=[r for r in rows if r["gate1"]==r["gate2"]=="PASS"]
    final_label="GO" if cands else "STOP"
    phys=ready[15]
    phys_q=phys["summary"]
    opt=ready[18]
    empirical=ready[6].get("summary",{})
    gnn=empirical.get("EquivGNN",{})
    old=empirical.get("Stage1",{})
    stage2=empirical.get("Stage2",{})
    cell_wins=sum(float(x.get("native",{}).get("cell_metric",{}).get("relative",0))>0 and
                  float(x.get("native",{}).get("fractional_rms",{}).get("relative",0))<.05
                  for x in ready.values())
    write(HOME/"P134_GO_STOP_Decision.md",f"""# P134 最终裁决

**{final_label}。** 双门成立的正式候选 {len(cands)} 个。完整 20 项裁决 {dict(ct)}。Final Holdout 的 {b['final_unopened']} 个候选身份仍封存。未启动正式三 Seed。

【已直接核查】在共享 Discovery 上，原生 Stage 1 RMS {s(old.get('fractional_rms'))}，Stage 2 为 {s(stage2.get('fractional_rms'))}。{cell_wins} 个预先指定的主学习候选有晶胞点估计改善但坐标没有达到 5% 改善。I06 的等变 GNN 控制为 {s(gnn.get('fractional_rms'))}、严格匹配 {gnn.get('match','—')}/{gnn.get('n','—')}，双流 Transformer 对它的主比较为 {effect(ready[6].get('comparison',{}).get('fractional_rms'))}。这个控制可作更强的已有方法基线。

【已直接核查】{extra} 它使用一次新数据补证，不将观察得到的第一步优点当作原来主终点通过。

【已直接核查】I15 相对同参数网络的 RMS 效应为 {effect(phys["comparison"]["fractional_rms"])}。学习臂 RMS {s(phys_q["ForceEnergy"]["fractional_rms"])}，同一次势调用的固定力步为 {s(phys_q["ForceGD"]["fractional_rms"])}。学习臂严格匹配 {phys_q["ForceEnergy"]["match"]}/{phys_q["ForceEnergy"]["n"]}，原生 Stage 1 为 {phys_q["Stage1"]["match"]}/{phys_q["Stage1"]["n"]}。这是输入信号价值，实用门未过。I18 的 RMS 改善 {effect(opt["independent"]["fractional_rms"])}，只有 {opt["passing_same_objective"]}/{opt["fold_n"]} 端点通过预定目标量等价，完整 Stage 1+2 平均速度效应 {opt["speed_gain"]:+.2%}。保留误差与原生目标不一致的结果，不作为求解器改进。

【由数据推断】原生初始化已经通过周期图表达、重标度和 GFN-FF 参数注入较强先验。配对认证降低错误监督，也排除了最难重建的一部分样本。相同周期图的自然多几何较少，监督的单一参照及局部损失可以改变 SPD，却未必改善坐标或结构匹配。扩大认证训练到 {b['counts']['train']}、运行 600 至 5,000 步并进行了数据效率/同算术对照，仍未建立本次配置下的可靠新机制。模型规模、完整 Stage 3 物理终点和跨种子泛化限制结论范围。

【由数据推断】停止把连续几何重建当作寻找第二创新的唯一空间。论文保留已冻结 A1/C2 和已验证的 D4 备用贡献。本批可以作为预先设门的系统性负结果，以及真实几何数据和公平基线的证据。若另开独立研究，优先回到 MatterGPT 的训练或生成阶段，对解码算法作同预算、严格多样性和结构产出的独立比较。

[完整结果](P134_All_20_Directions_Results.md) · [计算](P134_Compute_Cost_Summary.md) · [查新](P134_Literature_Novelty_Audit.md)。
""")
    original=csvrows(HIST/"P122_20_Directions_Registry_v2.csv")
    for i,r in enumerate(original,1):
        if i>=5:
            r["state"]=ready[i]["status"]+"（P128–P133）"
            r["evidence"]=str(Path("..")/HOME.name/f"I{i:02}"/"GO_STOP_Decision.md")
            r["gpu_h"]="0"
    csvout(HIST/"P122_20_Directions_Registry_v3.csv",original)
    print("Archive finalized",ct,"CPU hours",round(user/3600,3),"trained arms",arm_tot)


if __name__=="__main__":
    main()
