"""Summarize independent confirmation and delimit second-contribution claims."""
from report_protocol import *

top = [
 dict(id="I18",family="可靠性",outcome="STOP",confirmation="96 个 P259 归档请求；8 条配对测试随机流；既有注入",
      strongest="固定交叉结构模板",effect="首16差值 0.00 类，95% CI [−0.375,+0.375]；末端同为七类",
      rationale="已完成留出和更强对照；保留作回归测试工具。"),
 dict(id="I16",family="生成预算",outcome="INCONCLUSIVE",confirmation="Discovery 12 个目标×重复排序；留出未解锁",
      strongest="普通 UCB，6000 Token",effect="+0.52 pp，95% CI [−0.87,+2.34] pp",
      rationale="未过 +3 pp 门槛，CPU 重建时间不等。"),
 dict(id="I14",family="系统",outcome="INCONCLUSIVE",confirmation="Discovery 八个 CPU 计时轮；留出未解锁",
      strongest="等容量 C2 原生 cutoff 缓存",effect=f"约束中位耗时下降 {pct14:.2f}%，门槛 30%",
      rationale="未达门且与 P173 状态规约邻近。"),
 dict(id="I07",family="系统",outcome="BUDGET_LIMITED",confirmation="303 个真实前缀读出；四轮 CPU",
      strongest="普通 GPU 合法行 gather 与 dense 均待测",effect="CPU 算子缩短；真实端到端未知",
      rationale="若有独占 H20 可做廉价证伪，词表仅 183。"),
 dict(id="I04",family="生成",outcome="STOP",confirmation="四条真实终点失败请求，三个修复/重抽臂",
      strongest="冻结 C2 完整重抽",effect="witness 3/4，重抽 4/4；预算不匹配",
      rationale="无法建立质量或调用预算上的优势。"),
]
write(D/"P289_Top5_Comparison.csv",top)
write(F/"P290_Top5_Comparison.csv",top)
confirmation = [
 dict(id="I18",test="P259 留出 B1，目标/条件重叠断言通过",n_requests=96,n_targets=12,n_seeds="8 注入随机流；0 独立训练 Seed",
      outcome="原显著对照复现；最强模板追平",evidence="I18_independent_mutants.csv; I18_strong_template_effects.csv"),
 dict(id="I16",test="等 token Discovery 诊断，没有启动 P259",n_requests=96,n_targets=12,n_seeds="12 排序重复；0 独立训练 Seed",
      outcome="与 UCB 不满足原启动门",evidence="../P284_I16_dynamic_budget/equal_token_replay.csv"),
 dict(id="I14",test="CPU 开发/Discovery，未进 P289",n_requests="",n_targets=12,n_seeds="8 CPU 计时轮",
      outcome="系统计时门未过",evidence="../P282_I14_state_transition_cache/pilot.csv"),
]
write(D/"P289_Independent_Test.csv",confirmation)
write(F/"P290_Independent_Confirmation.csv",[dict(r,evidence=("../P289_strong_baseline_confirmation/"+r["evidence"]
                  if r["id"] == "I18" else r["evidence"])) for r in confirmation])
write(D/"P289_Quality_Guardrails.csv",[
 dict(id="I18",guard="所有七类已知注入到第192次检出，无终点退化",value="topology 所有 8 重复检出 7/7；fixed_crossed 同样 7/7",result="PASS；新增机制未通过"),
 dict(id="I18",guard="新实际生产故障",value=0,result="未确认新增缺陷"),
 dict(id="I16",guard="合理唯一、代理合格和端到端成本",value="成本只严格匹配逻辑 token；P96 另记",result="未进入独立复核"),
 dict(id="I14",guard="原 mask 支持和顺序一致",value="固定轨迹一致；GPU 质量未测",result="CPU PASS；30% 计时门未过"),
 dict(id="I04",guard="同一 P96、P0、ALIGNN；所有失败入分母",value=repair,result="未达到增量要求；端点质量 CI 仅描述"),
])
write(D/"P289_Resource_Cost.csv",[
 dict(scope=r["stage"],cpu_wall_s=r["wall_s"],cpu_user_s=r["cpu_user_s"],gpu_h=r["gpu_h"],
      evidence=r["evidence"].replace("../logs","../logs"))
 for r in resources if r["stage"] in {"p289_cpu","p289_strong"}
])
write(D/"P289_Ablation_Results.csv",[r for r in pairs if r["stage"] == "I18"])
put(D/"P289_GO_STOP_Decision.md", """
# P289 复核裁决

**I18 作为第二创新点 STOP**。按 192 次预算对 P259 的 96 条真实历史轨迹做留出。以 8 条配对测试随机流为区间单位。对预注册随机臂和相位×预算模板，在第 16 次分别多发现 +1.25 [0.50, 2.125] 和 +1.625 [1.00, 2.25] 类注入。追加敏感性单独登记的固定交叉模板追平，差 0.00 [−0.375, +0.375]；通用覆盖模板差 +0.25 [−0.25, +0.875]。相同故障族在末端基本饱和。发现的真实新生产缺陷为 0。

I16 在 Discovery 按 token 匹配后未获留出资格，I14 CPU 计时未达 30%。其余方向没有进入独立复核。没有三训练 Seed 验证，没有新 GPU 执行。可保留结构模板、独立参考与最小反例作为回归工具。

[比较](P289_Top5_Comparison.csv) · [配对](P289_Paired_Effects.csv) · [护栏](P289_Quality_Guardrails.csv) · [成本](P289_Resource_Cost.csv) · [留出](P289_Independent_Test.csv) · [附录](../manifests/robust_fuzz_addendum.md)。
""")

claims = [
 ("C2 继续作为第一创新点，D4 为候选选择模块","已直接核查","冻结历史据及当前任务","不同阶段两种 B2 命名分别记录"),
 ("历史 B2 中位生成耗时低 19.3%，端到端吞吐高 3.86%","已直接核查","P108_B2_performance_baseline","公共 P96 和查重显著影响端到端增益"),
 ("末尾修复新候选可重建但未显示对重抽的公平增益","由数据推断","I04 12 次真实请求、三臂和资源收据","四个已筛出的历史原生终止失败，三臂预算不同"),
 ("局部 C2 存在短尾条件分布偏差","已直接核查","I02 固定短尾 oracle；I03 重要采样","两步结构合法性诊断，不能推出完整晶体质量"),
 ("I14 约束微基准低 29.5%","已直接核查","P282 同轨迹同容量 CPU","低于 30% 预注册门，未测试 GPU 和端到端"),
 ("I18 与最强模板在留出首16检查的点估计持平","已直接核查","I18_strong_template_effects.csv","固定注入小家族，真实缺陷增益未知"),
 ("I07–I12 有真实 GPU 加速","未核查","真实设备不可用","不得引用 CPU 计时、CUBIN 或历史 GPU 证据证明新实现加速"),
 ("本批候选支持独立第二创新点","由数据推断","P289 复核与 20 项总表","未达到新增机制、强基线、实际收益三项交集"),
 ("新方法有 DFT 性质改善","未核查","I04 只有 P0/ALIGNN 和几何输出","代理只能陈述冻结代理口径"),
]
put(F/"P290_Claim_Evidence_Matrix.md","# 论文声明与证据\n\n" + mdtable(
    [dict(claim=c,kind=k,source=s,scope=t) for c,k,s,t in claims],
    [("claim","表述"),("kind","证据等级"),("source","依据"),("scope","局限")]) +
    f"\n\n{link(F/'P290_20_Directions_Comparison.csv')} · {link(D/'P289_GO_STOP_Decision.md')} · "
    f"{link(history_perf)}。")
put(F/"P290_Second_Contribution_Ranking.md", """
# 第二创新点资格与优先级

| 排位 | 裁决 | 依据 |
| --- | --- | --- |
| 第一，论文第二创新点 | 空缺 | 生成收益门、强系统对照及可靠性机制增量均未共同达成 |
| 第二，独立备选 | 空缺 | I18 留出与强模板持平；I14 低于既定线；I16 对 UCB 区间跨零 |
| 第三，下一次最便宜的技术验证 | I07，待 GPU 资源 | CPU 合法行计算有信号，等支持实现可消融。真实 H20 原始 dense、普通 gather、融合变体及历史连续批端到端成本仍需补测 |

I18 的工程回归价值明确。若继续研究可靠性，先建立独立的真实故障集和低成本强模板。I07 与 I08 可以独立测量。I08 的主机状态转移及离线 kernel 只提供接口证据，GPU 端与 CPU 对齐、批间干扰、同步节省尚无实测。产生完整端点的生成方法只有 I04，强基线仍是完整重抽，当前原样扩大缺乏依据。

### 最小待测资源

I07 若有一张独占 H20，可先为固定的真实 183 词支持逐位置对比 dense+mask、原生 gather、融合投影。先验证合法支持和 logits 容差及 token 序等价，再在三种真实请求行规模测 kernel、同步和完整 B2 耗时。仅使用尚未进入研究的请求工作负载进行独立复核。建议预算上限 0.5 GPU·h，为计划值。若投影以实测耗时份额乘可达加速上界仍不足以影响端到端，则在微基准处停止。其他系统方向复测须先保留 P268 完整基线，未据本轮编译结果预定工程收益。

### 八项资格审查

1. 独立机制。有若干可分离模块，但 I18/I14 与已知模板/状态规约重复风险高。
2. 最强对照。I18 加强对照后追平，I16 未超过 UCB，I04 未超过全重抽点估计。
3. 实际收益。H20 测试未完成，CPU 计时和枚举收益局限于测量段。
4. 主题统一。全部围绕 C2 不变的结构化生成、执行或验证，匹配原论文方向。
5. 消融。I18 完成模板对照，I14 测原缓存与投影，I04 有随机编辑；样本和成本限界载于表中。
6. 原创性。尚未形成可立项的增量，见相近论文和历史目录。
7. 硕士论文定位。可用基线、可靠性检查与失败路线作为系统深度证据。
8. 补充实验。GPU 方向归为资源限制；可靠性需要新真实故障族，生成需要预注册公平端点，不能沿用失败规则直接扩量。
""")
put(F/"P290_Thesis_Recommendation.md", """
# 论文建议

建议沿用《基于深度学习的材料生成与逆向设计研究》，方法章节可命名为“面向 SLICES 的动态周期图约束自回归生成”。C2 作为第一创新点，D4 写在系统与候选选择。历史 B2 的速度和端到端差异可用于分解瓶颈。有限尾概率诊断、边界验证和反例修复只放机制分析或局限。

如将来证成生成方法，题目可突出结构化自回归生成；如证成运行系统，题目可突出高效结构化生成；如证成验证方法，题目可突出可靠约束生成。当前数据支持围绕 C2 写一条完整的论文证据链。第二项独立贡献空缺。

I02 固定 MC8、I04 固定尾部编辑、I06 固定熵规则、I15 准入代理、I17 当前有限差分验证、I18 当前 fuzzer 及 I19 当前证书可按本轮范围归档。优先考虑未测试系统机制或新工程问题时，应对 B2 真端到端瓶颈负责，并使用真实独立工作负载和原生输出等价性护栏。
""")
put(F/"P290_GO_STOP_Decision.md", f"""
# SECOND_CONTRIBUTION_NOT_FOUND

20 项均有实际 CPU 先导、已有真实记录上的诊断或硬件阻断证据。裁决分布为 7 STOP、6 INCONCLUSIVE、6 BUDGET_LIMITED、1 DATA_BLOCKED，GO 为 0。C2 仍为第一创新点，D4 放在系统模块。

- 生成质量。真实 I04 三臂 {repair}。四个失败初值和不同计算量不足以支持等预算优势。
- 系统。I14 CPU 约束耗时下降 {pct14:.2f}%，原门槛 30%。I07–I12 因无独占卡未做 GPU 比较。可单独补或关闭，不从 CPU 外推。
- 可靠性。I18 在预注册留出相对简易基线有效，强固定交叉模板在第 16 次追平；I17 只证一致性覆盖，I19 验证证书更慢。I20 数据无法认证 10% 假拒上界。

足以归档的范围是当前明确机制和其已测强对照。I01/I03/I05/I13/I14/I16 再要求实体实验前要指出新假设。下一批排除改名重做普通图辅助预测、概率加权、Best-of-K SFT、普通 MaxMin/KV 缓存、普通相位分层 fuzz。独立硬件实验保持资源记录与成本门。

{link(F/'P290_20_Directions_Results.md')} · {link(D/'P289_GO_STOP_Decision.md')} · {link(F/'P290_Second_Contribution_Ranking.md')}。
""")
