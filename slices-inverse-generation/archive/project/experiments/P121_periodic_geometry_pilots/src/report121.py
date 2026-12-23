"""Rebuild P121 human-readable reports from the archived pilot outputs."""
from collections import defaultdict
import json
from pathlib import Path
from statistics import mean

ROOT=Path(__file__).resolve().parents[1]

def load(k):
    return json.loads((ROOT/"data"/f"{k}_decision.json").read_text())

def write(n,s):
    (ROOT/(n+".md")).write_text(s.strip()+"\n")

def table(headers,rows):
    return "\n".join(["| "+" | ".join(headers)+" |","| "+" | ".join(["---"]*len(headers))+" |"]+
              ["| "+" | ".join(str(x) for x in row)+" |" for row in rows])

def pc(p):
    return f"{100*p:.2f}%" if p is not None else "未定义"

def n(v):
    return f"{v:.5g}" if isinstance(v,(int,float)) else str(v)

PILOTS={
"A":("Conditional_Generation","周期图条件生成",r"""
固定条件输入训练四个小模型。输出为相对站点分数坐标及晶胞下三角参数，\(F\bmod1\)，\(G=LL^\top\)，\(L\) 对角取指数。点回归最小化周期平方误差；MDN 用两个最短弧差的对角混合分量作局部似然（本轮合成图册，未计算全周期正态的归一化常数）；CVAE 用重建项加 KL；CFM 用最短周期路径速度回归。每种方法 3 个种子、同数据与 600 步更新，网络宽度 48。样本点评价使用归一化周期误差 <0.06。一抽为盲选覆盖，16 抽同时给 Oracle 和两峰覆盖。CFM 每个样本 20 次场求值，表内 Oracle 候选数量相同，推理 FLOPs 不等。
""","全条件自然组至少 30，独立测试至少 10；失败时只运行合成机制。点回归是最低强对照，MDN 是小数据分布对照。"),
"B":("Conformal_Risk_Control","带风险控制的选择性重建",r"""
从图、Stage 2 几何和已记录初始代理力估计短路径失败。对每个训练分位候选阈值，校准组成每组一个固定代表。LTT 候选检验使用 Clopper–Pearson 单侧上界，阈值和评分器联合 Bonferroni。无可认证阈值时走全路径。CRC 候选里另记所有请求的错误接受漏损 \((k+1)/(n+1)\)，它的约束弱于接受条件风险。合格及参考匹配用各自原 AMFR 冻结规则。按请求累加 Stage 1/2 和实际短/长阶段用时，在线评分与代理力取得的开销未补，回放为乐观值。
""","校准接受内风险≤5%，保持合格数且节省至少 10% 工作秒。全路径与历史 AMFR 为强对照。"),
"C":("Implicit_Differentiation","固定原生分支的隐式梯度",r"""
复用 P6 Stage 2 原生残差、力几何近似和边界。归一化变量 \(z\) 中求 \(z^*(\theta)=\arg\min f(z)+\rho\|z-c-\theta v\|^2/2\)。若分支不变、内点、近驻定且 Hessian 正定，\(\partial z^*/\partial\theta=(\nabla^2 f+\rho I)^{-1}\rho v\)。解析梯度中心差得 Hessian，直接重解 \(\theta=\pm0.002\) 给独立中心差对照。检查最优解、重解端点和 Hessian 探针的分支标记。GFN-FF 目标产生、邻居表、投影活动集、Stage 3 不在可微合同内。
""","有限差分相对误差≤1e−4；违反驻定、分支或曲率条件单列；局部梯度适用仅放行新设计。"),
"D":("Geometry_Verifier","仅前缀的几何风险估计",r"""
使用 P102 真实历史生成的严格原始文本 SHA 与冻结 UNIQUE_CIF 终点标签，文本重复计一次且排除同文本标签冲突。48、96 Token 计算当前见到的节点、端点、边偏移等。逻辑回归和树模型独立拟合，校准阈值只用保住 99% 成功的分位点，完整文本分数另作可观测信息上限。各模型同组成拆分，短于设定长度的数据不会补为可见。标签与生成后固定后端绑定；相关性未检验在线截断对同一请求的因果效果。
""","AUC≥0.65，错删成功≤1%，并且拦截至少 20% 的失败。保持现有 C2，除非三项同时通过。"),
"E":("Graph_Representation","周期图表示与视图一致性",r"""
在同一已对齐 CIF 的两种整数基/重包/置换视图上比较同正则 Ridge。目标是每原子体积对数，四种控制采用组成、手工等价图不变量、原始电压特征和等价视图差正则。最后一臂在训练平方损失上加 \(\sum |w^\top[\phi(Q)-\phi(gQ)]|^2\)。测试使用未见组成，报告体积绝对 MAE（Å³/atom）、对数 MAE 及视图漂移。
""","至少相对组成对照改善 5%；同轮仍需胜过手工图强对照，且体积不能代替完整结构。"),
"F":("Symmetry_Quotient","周期商空间中的几何对齐",r"""
对真实已对齐 CIF 中 192 个独立测试例，施加已知节点排列、平移、整数基剪切与重包。裸周期分数坐标误差、仅恢复原子次序、恢复完整见证依次比较。晶格用正确逆合同变换核对并用广义特征值 SPD 距离；边及最短周期接触用实空间长度核对。另要求历史有界周期图等价算法独立找见证。搜索超限单列，不判不同。
""","已知变换几何残差≤1e−8；图见证需逐例找回。即便都满足仍需预测或重建增量，方可作为主算法。"),
"G":("Cycle_Consistency","独立硬边重提取与周期图回环",r"""
用固定 EconNN（tol=.2、cutoff=10 Å）从真实 CIF 和旧 Stage 2 重提边，再对带元素周期图用精确 E2。候选软边项用 \(\mathrm{mean}\ \mathrm{softplus}((d-3Å)/0.25Å)\)，对 log-晶格尺度做一步梯度；另作原晶胞 0.4 倍压力对照。独立于软目标计算最短 PBC 距和体积，避免以同一个损失充当物理护栏。该软项没有对非边或空间尺度施加约束，测试用于查出失效模式。
""","硬 E2 与独立几何均需守住；不因为软回环损失下降而放行正式训练。"),
"H":("Learned_Optimizer","学习型预条件与解析 L-BFGS-B",r"""
在非测试组成上按原尺度拟合晶格变量和循环空间变量的两组正对角比例。两臂同原生初值、边界、解析目标和最大调用量，正对角臂改变优化坐标。随机顺序由预定交替平衡。配对报告 solver 秒、解析函数调用、原坐标 projected gradient、残差值、最短 PBC 距和 Stage 2 双向 StructureMatcher。
""","至少 10% 配对提速，且残差、短距、原坐标投影梯度、阶段构型护栏维持。未增加 Stage 3 并不构成最终质量证明。"),
"I":("Retrieval_Geometry","跨组成周期图检索和几何迁移",r"""
检索训练集，只看节点数、无元素标签的周期图候选桶及精确电压图见证。用见证的原子映射、整数基与 switching 变换把训练 donor 的坐标和晶格搬运至测试图，再赋测试符号。查看统一匹配与体积对数误差。随机同 N 和元素原子序数描述最近邻均只用训练。未找到证书时明确保留请求。这个阶段不运行额外 force-field 优化。
""","至少 10% 测试图可搬运，同时几何比组成检索更接近；正式替换还需同预算原生对照。"),
"J":("Multifidelity_Search","复用实测的多保真工作量分配",r"""
以 AMFR 500 条真实长短路径为账本。控制含全预算、固定短、短失败后回退、历史 AMFR 和等尝试数随机路由。训练侧估计合格概率及同 N 长短时间，以 \(p\,t_{full}-t_{short}\) 分配，校准侧选阈值，最终只在持出组报告。另报告知道测试真实收益的零开销 Oracle，作为这份账本上偏乐观的界限。工作量累计和质量标签来自同一个候选配对，不启动计算后端。
""","同等合格数量至少节省 10% 请求工作秒，匹配数量和单位合格端点成本随附。")}

def results(k,r):
    if r["status"]=="ENGINEERING_FAILURE":
        return "工程失败，保留堆栈。"+r.get("error","")
    if k=="A":
        data=[]
        for method in ("Point","MDN","CVAE","CFM"):
            v=[x for x in r["rows"] if x["method"]==method]
            data.append([method, " / ".join(pc(x["top1_blind_coverage"]) for x in v),
                         " / ".join(pc(x["oracle16"]) for x in v), " / ".join(pc(x["both_modes_16"]) for x in v)])
        return f"真实多解 {r['natural_groups']} 组，独立测试 {r['natural_test']} 组，临界判据未过。\n\n"+table(
            ["合成模型","盲选一抽覆盖（各种子）","Oracle 16","16 抽同时覆盖两峰"],data)
    if k=="B":
        top=r["full"]
        return f"测试 {top['n']} 请求、校准 {r['cal_unique']} 个组成代表。全长通过 {top['qualified']}、结构匹配 {top['matched']}；历史 AMFR 各为 {r['history_B3']['qualified']}、{r['history_B3']['matched']}。\n\n"+table(
            ["评分器/规则","AUC","接受短路","其中失败","保持合格","工作秒变化（节省为正）"],[
                (x["method"],n(x["AUC"]),x["accepted"],x["accepted_failed"],x["qualified"],pc(x["fraction_time_saving"])) for x in r["rows"]])
    if k=="C":
        return f"选择 {r['samples']} 组原生几何上下文。逐案判定为 {r['statistics']}。已通过检查的最大相对差 {n(r['relative_error_max_pass'])}。该结果只支持显式固定分支上的局部可微机制，Stage 3 和全局分支不在本结论内。"
    if k=="D":
        return f"共 {r['data_rows']:,} 个可用去重记录，{r['missing_input']} 记录缺输入，{r['disagreeing_labels']} 同文本不一致。\n\n"+table(
            ["可见 Token","模型","测试分母","AUC","成功错删比例","捕获失败比例"],
            [(x["level"],x["model"],x["test"],n(x["AUC"]),pc(x["FN_prune_success"]),pc(x["failures_pruned"])) for x in r["rows"]])
    if k=="E":
        return f"训练 {r['train']}，测试 {r['test']}。训练视图正则相对仅组成对照的体积 MAE 改善 {pc(r['improvement_vs_composition'])}，相对手工图对照的逐结构 MAE 变化区间 [{', '.join(n(x) for x in r['paired_consistency_minus_handcrafted_CI'])}] Å³/atom。\n\n"+table(
            ["臂","体积 MAE","log MAE","视图变化"],
            [(key,n(v["volume_mae"]),n(v["log_mae"]),n(v["view_delta_log"])) for key,v in r["metrics"].items()])
    if k=="F":
        return f"已知变换 {r['n']} 对，精确图搜索 {r['exact_graph_status']}。未对齐周期分数坐标平均错差 {n(r['raw_site_mean'])}，只修复编号 {n(r['permutation_only_mae'])}。有见证后误差上界如下。几何公式可用于后续评价，搜见证的全通过门未过。\n\n"+table(["量","最大误差"],
            [(key,n(value)) for key,value in r["max_errors"].items()])
    if k=="G":
        return f"软损失下降同时缩短最近接触 {r['soft_improvement_with_shorter_contacts']} 例。下表的 E2 是重提独立图与原图的证书结果。\n\n"+table(
            ["来源","精确 E2 统计"],[(key,value) for key,value in r["by_mode"].items()])
    if k=="H":
        return f"测试完成 {r['test_complete']}/{r['test_planned']} 对，残差或距离恶化 {r['guard_regressions']}，原坐标投影梯度恶化 {r['projected_gradient_regressions']}，双向终点匹配 {r['pair_match']}。时间中位比（小于 1 更快）为 {n(r['median_time_ratio'])}，平均比的描述性 95% CI [{', '.join(n(x) for x in r['mean_ratio_CI'])}]，中位调用 {r['median_calls']}。失败运行 {r['failed']}，未进行 Stage 3 复核。"
    if k=="I":
        return f"训练库 {r['train']}，测试 {r['test']}。可认证迁移 {pc(r['coverage'])}，严格端点匹配 {r['match']}，逐请求 {r['status_counts']}。仅在可迁移交集比较体积绝对对数差 {r['abs_log_volume']}。该交集结果无法外推无 donor 的条件，也无同预算重建对照。"
    if k=="J":
        baseline=r["routes"]["J0_full"]
        return f"组合测试 {baseline['n']}。保持合格数的可部署策略最大工作量节省 {pc(r['best_deployable_simulated_saving'])}。\n\n"+table(
            ["策略","合格","匹配","工作秒","每合格结果秒","节省"],
            [(key,x["qualified"],x["matched"],n(x["seconds"]),n(x["per_qualified"]),pc(x["time_saving"])) for key,x in r["routes"].items()])

TRACE={
    "A":"[逐种子合成结果](data/A_synthetic_scores.csv)",
    "B":"[路由及阈值](data/B_routes.csv)",
    "C":"[有限差分及失败](data/C_gradient.csv)",
    "D":"[全量模型/前缀结果](data/D_prefix_scores.csv)",
    "E":"[逐晶体测试误差](data/E_volume.csv)",
    "F":"[逐晶体见证和误差](data/F_orbit.csv)",
    "G":"[逐晶体回环证据](data/G_cycles.csv)",
    "H":"[逐对求解日志](data/H_optimizer.csv)",
    "I":"[逐目标检索试验](data/I_transfer.csv)",
    "J":"[各策略重放](data/J_routes.csv)"}

def main():
    arms={k:load(k) for k in PILOTS}
    comparisons=[]
    for k,(file,name,alg,gate) in PILOTS.items():
        d=arms[k]
        evidence=results(k,d)
        time=f"CPU 墙钟 {n(d.get('wall_s','未完成'))} 秒，GPU 0。"
        write(f"P121_{k}_{file}",f"# P121-{k} {name}\n\n**{d['status']}。** {time}\n\n## 算法与对照\n\n{alg.strip()}\n\n## 先定判据\n\n{gate}\n\n## 数据与结果\n\n{evidence}\n\n{TRACE[k]} · [机器记录](data/{k}_decision.json) · [Pilot 合同](manifests/pilot_contract.md)。")
        comparisons.append([k,name,d["status"],n(d.get("wall_s","未完成")),f"[详情](P121_{k}_{file}.md)"])
    seconds=sum(d.get("wall_s",0) for d in arms.values())
    write("P121_Comparative_Results",f"""# P121 十方向对照结果

{table(['臂','问题','Pilot 裁决或适用范围','成功计时 CPU 秒','逐项报告'],comparisons)}

各最终例程计时总和 {seconds:.2f} 秒（含拟合、评测和逐案，排除进程冷启动、工程失败与通用审计），GPU 0。账本回放的重建秒与本轮运算秒分开。P120 数据枚举 74.09 秒，另外执行 60 个历史几何配对的容差敏感性。由于使用不同真实资产，比较只在每臂的配对/组成划分内进行；表格行不能按原始效果量直接横比。

## 失败和适用范围

第一轮风险回放错误地期待划分名 validation，原始实际为 val；隐式导数脚本的局部 Hessian 变量遮盖输出路径。修正仅涉及读档与日志绑定。保留 [首次日志](logs/pilot_run_001.log) 和 [首次失败工件](attempt_001)。各阶段的证据不含 MLIP 或 DFT 的新增独立评价，不能支持物理质量改进。P10 图搜索未决、缺源、历史生成失败及同架构训练不足均留在各自的分母或单独报告。

[原始工件](data) · [运行源码](src) · [预注册](manifests/pilot_contract.md)""")

if __name__=="__main__":
    main()
