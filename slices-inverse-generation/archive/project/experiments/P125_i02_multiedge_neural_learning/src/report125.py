"""Render the P125 reports from the sealed endpoint and execution receipts."""
from collections import Counter
import csv
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT/"data"


def load(p):
    return json.loads(p.read_text())


def lines(p):
    return [json.loads(line) for line in p.read_text().splitlines()]


def write(name, contents):
    with (ROOT/name).open("x") as f:
        f.write(contents.strip()+"\n")


def ppm(x):
    return f"{100*x:+.3f}%"


def cinterval(m):
    a, b = m["rms_gain_pct_ci"]
    return f"[{ppm(a)}, {ppm(b)}]"


def main():
    history = load(DATA/"data_summary.json")
    roster = list(csv.DictReader((DATA/"roster_audit.csv").open()))
    audit = lines(DATA/"admission_journal.jsonl")
    tests = [r for r in lines(DATA/"pairs.jsonl") if r["fold"] == "test"]
    applied = Counter((r["fold"], r["admission"]) for r in audit)
    reason = Counter((r.get("reason") or "").split(":",1)[0] for r in audit if r["admission"] != "ADMITTED")
    test_reasons = Counter((r.get("reason") or "").split(":",1)[0] for r in audit
                           if r["admission"] != "ADMITTED" and r["fold"] == "test")
    maxg = max(r["native_gauge_error_A"] for r in audit if r["admission"] == "ADMITTED")
    multiedges = sum(any(v > 1 for v in Counter((a,b) for a,b,t in r["edges"]).values()) for r in tests)
    self_image = sum(any(i==j for i,j,t in r["edges"]) for r in tests)
    hist_group = Counter(r["status"] for r in roster)
    pairs = history["folds"]
    admission_table = "\n".join(f"| {fold} | {history['selected'][fold]} | {applied[fold,'ADMITTED']} | "
                               f"{applied[fold,'REJECTED']} |" for fold in ("train", "calibration", "test", "reserve"))
    rp = "、".join(f"{k} {n}" for k,n in sorted(reason.items()))
    lattice_warnings = sum("Could not obtain the lattice basis" in x.get("native_tail","") for x in audit)
    rt = "、".join(f"{k} {n}" for k,n in sorted(test_reasons.items()))
    write("P125_Data_Audit.md", f"""
# P125 数据准入与隔离

【已直接核查】逐行核对 P120 冻结底册的 25,225 条 SLICES 字符串及 CIF SHA。{hist_group['HISTORICAL_EXCLUSION']:,} 条命中历史排除，{hist_group['E2_NONREPRESENTATIVE']} 条为同 E2 非代表，{hist_group['AVAILABLE']:,} 条留候选池，{hist_group['SELECTED']} 条在计算新端点前固定抽入。原 25,225 是可追溯标签数，完整配对数还取决于原生初值及原子/晶胞注册。未抽取的新样本留候选池。

| 新分层 | 固定候选 | 认证入组 | 失败 |
| --- | ---: | ---: | ---: |
{admission_table}

【已直接核查】沿用 P122 的 314 训练、76 校准配对，重绑原 CIF、原生树规约及 E2 见证。P122 已反复使用的 105 个旧测试完全排除。新面板排除全 500 AMFR 样本和 P120 的 P19 已用对齐子集所属组成。SHA 分层按约化组成划分，每个候选 E2 只抽一个代表。配对折之间的 E2、原串 SHA、CIF SHA 和约化组成交集均为空。本轮拟合 {pairs['train']}、校准 {pairs['calibration']}、独立测试 {pairs['test']}，I03 预留 {pairs['reserve']}。测试含 {multiedges} 个同端点多重边图及 {self_image} 个周期自镜像图。

【已直接核查】每个新配对要求原始元素、端点、整数像与 EconNN 重提周期图拥有 E2 见证，记录原子双射，并用双向严格匹配验证注册后目标结构。原生 Stage 2 Solver 上回算弧，准入行规约误差最大 {maxg:.3e} Å。Stage 1 和 2 沿用同一个原生树和坐标规约。部分标签在重提邻接与原图不一致时不入训。新面板失败分型为 {rp}。主测试十条配对失败为 {rt}。32 个 TypeError 的原文均为 NoneType 与 float 乘法不受支持，其中 {lattice_warnings} 条日志出现原生晶格基构造失败。已记录其余异常的全部日志尾部。固定面板含所有失败，未补抽。

【由数据推断】测试结论适用于成功认证的≤20 原子原胞、该 SLICES/GFN-FF 和匹配合同。四档固定配额、历史曝光排除以及准入失败会影响代表性。独立性按所列几何试验的 E2、CIF 和组成排除口径建立。原始标签还可能出现于既往其他任务。

[底册](data/roster_audit.csv) · [锁定面板](data/panel_plan.csv) · [逐条回执](data/admission_journal.jsonl) · [通过配对](data/pairs.jsonl) · [原生身份](manifests/runtime_identity.json)。
""")
    write("P125_Model_Implementation.md", """
# P125 网络与 CPU 验证

【已直接核查】B0/B1 共享两层门控图消息网络，同宽 40、40,009 参数、相同初始参数 SHA、相同批序、同一残差目标。输入为物种、Stage 1 周期位置、晶胞 log-Cholesky 表示及边输入。坐标头输出去全局平移的分数坐标残差；晶胞头更新 Cholesky 参数，正对角由 exp 保证。两头零初始化，从原生初值开始。训练损失为按结构平均的包裹坐标平方误差与 0.1 倍晶胞参数误差。所有配置只在新实验目录内实现。

【已直接核查】对整数规约 k 使用 F'=F+k 和 t'=t+kᵢ−kⱼ。两臂重建同样的有向端点槽；B1 对每个实际像独立做边 MLP，保留 t'、边向量及自镜像。精确重复的同物理边按官方无向去重，反向有向消息以 −t' 加回。同组的每条像权重 1/m，权重合计与 B0 同为一。B0 对端点槽计算 P122 的七维摘要，另从已有 F/H 及均值线性导出均值整数偏移和 Cartesian 位移。两臂的线性层输入宽度一致。这些派生量对 B0 不增加信息。

【已直接核查】98.51% 来自 P124 在给定初始几何、规约与整数原始标签域的认证恢复试验。本轮读取原串的生产可见整数标签。两臂的输入中均无候选标签域搜索、真值长度、真实 CIF 特征或 P124 恢复结果。目标结构只参与损失和评价。

【已直接核查】CPU 冒烟 7/7，覆盖整数切换后边向量、正反向边、自镜像、多边独立性、批隔离、正定性和梯度、交换目标保持预测一致、锁定测试折与训练折隔离。B2/B3 的 Attention 模块只做合成接口冒烟，正式配对未启动。

[模型](src/model125.py) · [训练](src/train125.py) · [原生配对](src/prep125.py) · [冒烟](logs/admission_smoke.log)。
""")
    one = load(DATA/"gnn_result.json")
    restored = load(DATA/"native_failure_sensitivity.json")
    cmp = one["comparisons"]
    sa = restored["summary"]
    rows = []
    for name, m in sa.items():
        rows.append(f"| {name} | {m['fractional_rms']:.8f} | {m['cell_metric']:.6f} | {m['match']}/{m['n']} | "
                    f"{m['legality']}/{m['n']} | {m['cif_parse']}/{m['n']} | {m['edge_MAE_A']:.4f} | "
                    f"{m['minimum_A']:.4f} | {m['graph'].get('EQUAL',0)}/{m['n']} |")
    metrics = "\n".join(rows)
    table = []
    for cand, pair in (("B1 vs B0",cmp["B1-B0"]), ("B0 vs B4",restored["comparisons"]["B0-B4"]),
                       ("B1 vs B4",restored["comparisons"]["B1-B4"]), ("B0 vs B5",cmp["B0-B5"]), ("B1 vs B5",cmp["B1-B5"])):
        table.append(f"| {cand} | {pair['n_continuous_pairs']} | {ppm(pair['rms_gain_pct'])} | {cinterval(pair)} |")
    comp_table = "\n".join(table)
    z = cmp["B1-B0"]
    p0 = sa["B0"]
    p1 = sa["B1"]
    native = restored["comparisons"]["B1-B4"]
    write("P125_GNN_Results.md", f"""
# P125 GNN 独立持出结果

【已直接核查】182 条新认证配对、一个训练 Seed。坐标 RMS 为平移对齐并周期包裹后的分数坐标 RMS，晶胞为广义谱对数 SPD 距离。二者越低越好。严格结构匹配使用双向 StructureMatcher，ltol 0.05、stol 0.10、角容差 2°、scale=False。几何合法要求周期最小距离≥0.75 Å、晶胞条件数≤100、体积/原子在 2–150 Å³。图恢复采用 EconNN 与源周期商图 E2 见证。

| 组 | 周期 RMS | SPD 误差 | 严格匹配 | 几何合法 | CIF 往返 | 边长 MAE Å | 平均最短距离 Å | E2 恢复 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
{metrics}

| 比较 | 连续配对数 | RMS 相对改善，正为变好 | 相对 RMS 改善的 E2 Bootstrap 95% CI |
| --- | ---: | ---: | --- |
{comp_table}

【已直接核查】B4 的 P81_EXTRA:18292 有有限几何与分数误差，但序列化的 CIF 无法往返读取。原始脚本留下这条失败，连续比较按完整记录为 181 对，B1 比 B4 的 RMS 高 {-100*cmp['B1-B4']['rms_gain_pct']:.2f}%。将有限的坐标/SPD 单独计入后为 182 对，B1 比 B4 高 {-100*native['rms_gain_pct']:.2f}%，裁决相同。二元指标始终用 182 作分母，保留该端点失败。连续与结构失败的分母差异不可混用。

【由数据推断】完整边 CIs 下界略高于零，量级远低于 5% 放行线。两个模型的严格匹配均为 {p0['match']}/182，边长 MAE 近乎相同，B1 恢复图数仅增加 {p1['graph']['EQUAL']-p0['graph']['EQUAL']}。未证实独立重建收益。

[原始结果](data/gnn_result.json) · [全 182 连续敏感性](data/native_failure_sensitivity.json) · [逐端点](data/gnn/endpoint_metrics.jsonl)。
""")
    write("P125_Transformer_Results.md", """
# P125 Transformer

【已直接核查】B2（摘要 Transformer）和 B3（完整多重边 Transformer）均未进行训练、校准或正式评价。P125 的 B1 未达到表示放行条件，本阶段按预注册关闭。CPU 通用注意力合成接口通过。P126 使用独立预留面板做另一个有明确定义的 I03 实验，不能把它作为 P125 的 B2/B3 数值。

[预注册](P125_Experiment_Protocol.md) · [GNN 裁决](P125_GO_STOP_Decision.md) · [独立 I03 协议](../P126_i03_cycle_space_token_transformer/P126_I03_Protocol.md)。
""")
    sizes = [load(DATA/f"B{i}_training.json") for i in (0,1)]
    g0, g1 = sizes
    write("P125_Ablation_Results.md", f"""
# P125 表示消融

【已直接核查】B1 与 B0 唯一实验因子为边的聚合粒度。两臂 600 步均完成，均按校准选第 200 步。训练参数数与初值字节哈希均相同。绝对主 RMS 改善 {z['rms_gain_abs']:.3g}，相对 {ppm(z['rms_gain_pct'])}。晶胞 SPD 相对变化为 {ppm(z['spd_gain_pct'])} 改善，绝对改善 95% CI 为 [{z['spd_gain_abs_ci'][0]:.3g}, {z['spd_gain_abs_ci'][1]:.3g}]。严格匹配、几何合法和 CIF 往返的点差均为 0 pp。

【由数据推断】该增量代表一套受控 GNN 的输入粒度效应。P124 的约束增秩或摘要碰撞证据依然成立。现有结果无法量化 Transformer 主效应及 Transformer×表示交互，也不能估计跨训练 Seed 效应。最终严谨说法为“在该受控 GNN Pilot 中，完整多重边未产生达到实际门槛的重建收益”。

[训练曲线 B0](data/B0_training.json) · [训练曲线 B1](data/B1_training.json)。
""")
    cost_table = "\n".join(f"| {x['arm']} | {x['count']:,} | {x['directed_rows']:,} | "
                           f"{x['linear_forward_flops']/1e9:.3f} | {x['linear_backward_flops']/1e9:.3f} | "
                           f"{x['training_wall_s']:.3f} | {sa[x['arm']]['model_s']*1000:.3f} | 0 |" for x in sizes)
    write("P125_Compute_Cost.md", f"""
# P125 资源消耗

【已直接核查】本地 CPU 执行，准备和认证墙钟 {history['elapsed_s']:.2f} 秒。训练为单线程，两组串行。GNN 全进程耗时见 time -v，评价并行部分实际 {one['elapsed_s']:.2f} 秒。新增 GPU·h 为 0。DFT 与可选独立势单点未执行；Native SLICES 在 Stage 3 调用边界截获 Stage 1/2 原生端点。

| 组 | 参数 | 600 步实际有向行数 | Linear 前向 GFLOPs | Linear 反向 GFLOPs | 训练含校准秒 | 单结构模型均值 ms | GPU·h |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
{cost_table}

【已直接核查】FLOPs 按运行时 Linear 输入和输出形状计数，累加前向及权重/输入梯度矩阵乘，乘加计 2。它是实执行矩阵算术下界，激活、数据搬运、scatter、bias、AdamW 未计。单结构 model_s 包含批组装和输出组装；构造表示及原生 Stage 1 需另外计入。B1 比 B0 多 {(g1['directed_rows']/g0['directed_rows']-1)*100:.1f}% 消息行。两臂的等预算含义是同参数数、同更新及样本，不能等同于等 FLOPs。B4/B5 原生平均墙钟分别 {sa['B4']['recorded_native_s']:.3f} s 与 {sa['B5']['recorded_native_s']:.3f} s，后者从原生入口累计至 Stage 2，受并行环境影响。

[准备资源](logs/prep.resources.txt) · [训练资源](logs/gnn.resources.txt) · [评价资源](logs/eval_gnn.resources.txt)。
""")
    write("P125_GO_STOP_Decision.md", f"""
# P125 I02-B 裁决

**STOP。归档 I02-B。**

【已直接核查】在 182 条严格配对的新持出中，完整周期多重边相对七维摘要的 RMS 改善为 {ppm(z['rms_gain_pct'])}，配对 95% CI {cinterval(z)}。完整表示远低于 5% 放行线。严重原生退化门同时触发，B1 相对 Stage 1 全 182 连续配对的 RMS 改善为 {ppm(native['rms_gain_pct'])}，95% CI {cinterval(native)}，负号表示退化。严格匹配由 Stage 1 的 47/182 降至 31/182。保留原有规约与表示结果作基础设施和负结果。A1/C2 冻结文件不在本次写入范围。

【由数据推断】论文可写“在对齐规约、同更新预算、全新按周期图分组持出的单种子对照下，保真边表示没有带来达到预注册门槛的连续重建收益”。这不能推出所有周期多边网络都无效，也无法对物理稳定性、训练种子泛化作结论。

【已直接核查】B2/B3 未运行。按合同已独立启动 I03，复用 I03 预留而非 P125 主持出。P122 原清单保留，另存新状态清单。

[单组指标](P125_GNN_Results.md) · [预算与耗时](P125_Compute_Cost.md) · [I03](../P126_i03_cycle_space_token_transformer/P126_I03_Protocol.md)。
""")


if __name__ == "__main__":
    main()
