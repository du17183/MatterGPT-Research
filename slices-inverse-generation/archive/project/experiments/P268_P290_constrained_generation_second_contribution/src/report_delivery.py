"""Write delivery index and the next-round idea register."""
from report_decision import *

ideas = [
 ("N01","原子化生成提交","把请求提交、RNG 消费及 KV 行释放放在可崩溃重放的同一提交边界",
  "同一请求在随机中断后误输出率等于零且恢复代价低于独立重跑","普通快照和日志恢复","继续生成困难而且没有真实故障时关闭"),
 ("N02","调度级可复现随机数","用计数器随机流显式绑定请求和 Token，验证迁移设备/填充顺序下的分布与可复播性",
  "在精度合同下隔离采样分歧并压低恢复成本","每请求 Generator 与历史 P107","两种调度已完全等价则归档"),
 ("N03","结果可追溯的后端失败隔离","用分级退出协议隔离 P96 子进程 hang、OOM 与结构失败，保持分母一致",
  "故障注入下端到端丢失作业数更低，吞吐非劣","普通超时和进程池重建","仅缩短日志定位时间则保留工程工具"),
 ("N04","独立数据 lineage 检查器","结构等价类、训练指纹和条件文件之间构造可认证血缘约束",
  "独立保留集中发现历史去重遗漏且误拒零","按结构 hash 或单一 E3 校验","找不到跨阶段泄漏实例则归档"),
 ("N05","多租户公平成本核算","按一次合格唯一 CIF 的归因消耗定义多用户 GPU/CPU 公平份额",
  "实机有公平性增益且强吞吐非劣","DRF、配额及 FIFO","只在模拟到达胜出不升级"),
 ("N06","超长前缀的可计算降级","声明式内存压力合同在保持合法支持时选择重算或换出",
  "相同输入下峰值显存下降，P95 和输出满足预设护栏","PagedAttention 和普通 KV offload","183 词模型规模未出现压力即停止"),
 ("N07","多后端封闭式性能重放","在相同 tokenizer/精度/请求下重放 kernel、CPU 和 native 终止 trace",
  "跨版本性能回归的定位时间下降","普通 Nsight/trace diff","没有重复回归或定位速度差则归档"),
 ("N08","周期拓扑合法掩码的谓词变异覆盖","使用来自独立验证链的真实遗漏生成变异集，按谓词因果覆盖选择用例",
  "未知真实错误在同预算下多于固定交叉模板","P289 最强模板、通用 differential fuzz","无独立真实错误标签时先阻断"),
 ("N09","异步重建的结果提交次序","让多进程 CIF 重建以独立提交顺序返回，再以确定性账本恢复可比集合",
  "真实 B2 到 CIF/min 对独立工作负载 ≥10%","P173 T01 流水、普通有界队列","原流水已饱和且无队首阻塞即 STOP"),
 ("N10","属性代理漂移隔离","运行时绑定代理变化与冻结候选身份，用独立标签集检测组间漂移",
  "优于普通双代理核查的可诊断性","冻结 P0/ALIGNN 分层对照","缺独立参考属性即 DATA_BLOCKED"),
 ("N11","概率值可复算的决策凭据","凭据只记录触发边界条件和事件概率，验证可重复输出差异的归因",
  "成本低于存储所有 logits 且保留独立抽查能力","原始 trace 抽样，I19 全集合验证","仅节省存储且无法回溯概率偏差即 STOP"),
 ("N12","可预测的精度回退","在 logits 差跨越 canonical 支持的概率间隔时选择冻结 FP32",
  "等代价下减少数值分歧，独立目标等价性通过","固定 FP32/混精，P51–P52 TOP 精度审计","低精度常态已经等价或回退常触发便停"),
 ("N13","可组合的多约束属性接口","以独立语义的交叉产品定义约束冲突，提前给出不可满足证据",
  "真实新任务的无效请求下降，固定 C2 支持可证","同规则串联、简单相交、I01 短尾 oracle","重复 C2 状态机且无真实冲突任务则 STOP"),
 ("N14","选择阶段的近似 E3 检索召回合同","以保守候选缩减缩短比较，完整匹配仍用于可疑簇",
  "E3 结果相同且 CIF/min 提升","原结构匹配、指纹 ANN、历史重复工作","若已有可靠索引覆盖则撤项"),
 ("N15","工作量感知的回放抽样","通过多阶段分割保留按目标的独立样本和重尾服务成本",
  "相同诊断精度下 CPU 时数降低","简单分层抽样、配对 bootstrap","没有明显成本重尾即不扩展"),
 ("N16","可逆的 decode 状态追踪编码","编码状态差和修复位置以低成本恢复完整轨迹，保持跨版本解析",
  "序列数增时归档空间下降且可追溯真实问题","普通增量序列化、压缩 JSONL、I09 单 mask 压缩","小数据规模下无收益则归档"),
 ("N17","离线和在线联合负载稳定性","显式区分 GPU 服务、CPU 重建池与代理模型池，评估慢环路背压传播",
  "跨真实工作负载端到端 P99 下降且完成率相同","普通异步流水、固定限流、I15 单队列","纯模拟增益不升级"),
 ("N18","输出限额下的分布审计","对固定 SLA 的输出未完成偏差建立可重复截尾估计",
  "强基线上按目标校准完成时间与有效结构估计","朴素完成样本均值、Kaplan–Meier、I16 动态 Token","缺少合适抽样或纯增预算效果即停止"),
 ("N19","训练与推理合法支持的最小反例生成","用分离的规范评估训练轨迹、推理入口中的边界语义差异",
  "在独立版本发现真实语义退化并给出最小复现","原 I17 parser 差分与语义 corpus 基准","仅扩大无错误覆盖不授予贡献"),
 ("N20","复现实验可移植执行计划","在设备身份、资产许可证和固定结果分母均可审计下复放执行",
  "在第二个独立环境保留结果与资源透明度并缩短复现时间","容器锁和当前脚本","无外部独立复现平台时归档"),
]
write(F/"P290_Next_20_Directions_Registry.csv", [
 dict(id=i,name=n,scope=s,test=t,strong_comparator=b,kill=k,status="PROPOSED_NOT_RUN")
 for i,n,s,t,b,k in ideas
])
put(F/"P290_README.md", f"""
# P268–P290 第二创新点专项探索

**最终裁决 SECOND_CONTRIBUTION_NOT_FOUND。** 20 项完成了 CPU 或历史证据先导，或记录了明确的 GPU 阻断。7 STOP、6 INCONCLUSIVE、6 BUDGET_LIMITED、1 DATA_BLOCKED，全轮 GPU·h 为 0。C2 第一创新点，D4 系统模块。

- P268 定位了 288 条真实请求与 41,385 个状态。历史 B2 推理 −19.3%，完整合理唯一吞吐 +3.86%。
- I04 使用真实冻结模型补做 12 次 CPU 请求。{repair}。完整重抽成本不同。初次重建因 task 元数据缺失失败，记录保留；仅补字段后完成同一批 tokens 的重建。
- I14 CPU 约束段下降 {pct14:.2f}%，未达 30% 门槛。I16 等 6000 token 时相对 UCB 仅 +0.52 pp，95% CI [−0.87, +2.34] pp。
- I18 留出优于随机，固定四维交叉模板同样有效。确认性留出和同留出上的敏感性分列，未发现真实新增缺陷。
- 资源状态。北京时间 10:08 复核两台主机的 16 张 H20 均有占用。本轮 sm_90 离线编译、真实 CPU 轨迹、CIF 与代理记录可复查。P146 Final 160 保持封存。

| 交付 | 文件 |
| --- | --- |
| 决策和论文 | [决策](P290_GO_STOP_Decision.md) · [排名](P290_Second_Contribution_Ranking.md) · [论文建议](P290_Thesis_Recommendation.md) · [声明矩阵](P290_Claim_Evidence_Matrix.md) |
| 20 项结果 | [总表](P290_20_Directions_Comparison.csv) · [报告](P290_20_Directions_Results.md) · [生成](P290_Generation_Results.csv) · [运行](P290_GPU_Runtime_Results.csv) · [可靠性](P290_Reliability_Results.csv) |
| 协议和强基线 | [冻结 P268 系统](P290_System_Baseline.md) · [算法](P290_Algorithm_Definitions.md) · [相关工作](P290_Literature_Novelty_Audit.md) · [预注册](../manifests/prereg.md) |
| 独立确认 | [优先核查](P290_Top5_Comparison.csv) · [配对区间](P290_Paired_Effects.csv) · [P289 摘要](P290_Independent_Confirmation.csv) · [P289 全报告](../P289_strong_baseline_confirmation/P289_GO_STOP_Decision.md) |
| 资源和复核 | [成本](P290_Compute_Cost_Summary.md) · [SHA256SUMS](SHA256SUMS) · [哈希复核报告](P290_Integrity_Check.json) |
| 后续未执行 | [候选登记](P290_Next_20_Directions_Registry.csv) |

原始轨迹、CPU 计时、间接文献核对和 H20 物理执行各有证据边界。预注册合同及附件哈希在 manifests/，代码及统计在 src/，命令和资源在 logs/。
""")
put(ROOT/"README.md","""# P268–P290

[最终报告](P290_final_report/P290_README.md) · [20 项总表](P290_final_report/P290_20_Directions_Comparison.csv) · [裁决](P290_final_report/P290_GO_STOP_Decision.md) · [SHA256SUMS](P290_final_report/SHA256SUMS)。
""")
