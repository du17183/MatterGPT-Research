# 研究方法与原始记录导航

[完整表](../Complete_Algorithm_Catalog.csv) · [逐文件实现、符号和导入](../Source_Code_Coverage.csv) · [220 项原型](../results/Batch01_11_220.csv) · [论文证据](thesis_evidence.md)

阶段按实际目录索引。合并编号的实验常共用实现，不将每个序号计成一套新算法。同号 P30 和早期诊断以目录区分。下面的段落从阶段报告抽取，含原始阶段判断。方法依据、对照、失败原因以链接内的完整上下文为准。阶段入口按文件职责定位，只表示存在相关代码。UNKNOWN 表示缺乏足以自动判定的单独执行证据。历史命令须恢复对应目录和数据。训练、推理、端到端三个状态分列在完整表中。可脱离数据复算的部分见[复算指南](reproduction_guide.md)。

Q02–Q06 的后续路由研究未放行。Q01 在 192 槽上从 161 到 165 的事后空间只有 2.48%。这些仅列为计划。W01–W40 的筛查条目包括仅查文献或提前终止的方案，完整机制表保留在各阶段目录。W41–49 以实际路径为准。


## 早期与诊断


#### Early-p0 · 20261120_compute-1_pgcd_amfr_p0 P0 决策

[目录](../slices-inverse-generation/archive/early/20261120_compute-1_pgcd_amfr_p0) · [代码](../slices-inverse-generation/archive/early/20261120_compute-1_pgcd_amfr_p0/pgcd/src/run_generate.py) · [配置](../slices-inverse-generation/archive/early/20261120_compute-1_pgcd_amfr_p0/audit/user_protocol.md) · [评价](../slices-inverse-generation/archive/early/20261120_compute-1_pgcd_amfr_p0/pgcd/src/evaluate_generate.py) · [报告](../slices-inverse-generation/archive/early/20261120_compute-1_pgcd_amfr_p0/reports/GO_STOP_Decision.md) · [复现](../slices-inverse-generation/archive/early/20261120_compute-1_pgcd_amfr_p0/audit/reproduce.md)。见原结论

首次 AMFR 默认 GPU 冒烟的三条不一致保留。确定性复验同样本达到 12/12 后启动正式队列。两条无法得到原生几何的样本保留在 500 请求和相应验证分母。当前没有为了得到通过而修改阈值。 审计 · 机器判定


#### Early-p9 · 20261121_compute-1_mattergpt_p9 P9 判定：CONDITIONAL GO

[目录](../slices-inverse-generation/archive/early/20261121_compute-1_mattergpt_p9) · [代码](../slices-inverse-generation/archive/early/20261121_compute-1_mattergpt_p9/src/generated_proxy.py) · [配置](../slices-inverse-generation/archive/early/20261121_compute-1_mattergpt_p9/prereg.md) · [评价](../slices-inverse-generation/archive/early/20261121_compute-1_mattergpt_p9/src/archive_audit.py) · [依据](../slices-inverse-generation/archive/early/20261121_compute-1_mattergpt_p9/reports/P9_Novelty_Report.md) · [报告](../slices-inverse-generation/archive/early/20261121_compute-1_mattergpt_p9/reports/P9_GO_STOP_Decision.md)。见原结论

【未核查】实际生成的合格新材料数/总成本、完整独立生成物性、可迁移的 SLI2Cry 成功预测器与跨生成种子优越性。P9 全部零 GPU、零生成、零 DFT、零新 SLI2Cry、零 MatterGPT 训练或前向。允许的 CPU 回归模型已独立存档。  
离线保留基本多目标排序，用于已知候选的筛选。停止扩大 UCB、纯不确定性、Pareto 与一批 BO。P9 当前证据不足以启动统一 MatterGPT 重训或将其确认为独立算法点。 预设判据


#### Early-p10 · 20261121_compute-1_mattergpt_p10 PGE-MFV 成本与决策

[目录](../slices-inverse-generation/archive/early/20261121_compute-1_mattergpt_p10) · [代码](../slices-inverse-generation/archive/early/20261121_compute-1_mattergpt_p10/src/check_geometric_counterexample.py) · [配置](../slices-inverse-generation/archive/early/20261121_compute-1_mattergpt_p10/prereg.md) · [评价](../slices-inverse-generation/archive/early/20261121_compute-1_mattergpt_p10/src/check_geometric_counterexample.py) · [报告](../slices-inverse-generation/archive/early/20261121_compute-1_mattergpt_p10/reports/P10_Cost_and_Decision.md)。STOP

- 【已直接核查】7 个 E2 类内各有一对不同字节的终态。均来自不同的真实解码收据和不同原串，7/7 在双方向 StructureMatcher 中通过，关闭体积缩放也都通过。对应 1–3 阶的保存几何各 7/7 匹配，每阶均有不同字节。终态最大归一 RMS 约 2.93×10⁻⁶，最大体积差约 5.59×10⁻⁶ Å³/atom，形成能代理差最大约 5.69×10⁻⁷ eV/atom。真实物性差未核查。2,425 个 CI…  
【已直接核查】每队列把唯一物理收据成本的 25%、50%、75%、100% 定为预算，分别按归档请求顺序、已认证原串缓存、保留所有候选的 E2 类轮转回放。若下一个工作项不适合预算则截止，保留未花时间。缓存对照只在引用同一收据或独立复算签名一致时免除重复计费。两种缓存策略以相同物理作业起点核对。回放未把 E2 全池预处理计入预算，因此对 E2 更有利。 逐截点 · 选中记录  
- 【已直接核查】4,917 条可解析请求形成 3,485 个 E1 类、3,474 个 E2 类 。 12 个 E2 类含不同原始字符串 ，其中 10 个 E2 类还跨越不同 E1。WL 骨架摘要分 3,467 桶，桶内进行 16 次精确比较，9 等价、7 不等价、0 超限。没有 E1 键跨多个 E2。10 个 E2 类跨 E1 与 E1 类总数减少 11 的差异来自多成员合并。 统计 · 类表 · 比较证据  
STOP 作为独立筛选加速算法。 【由数据推断】E2 可作为归档去重工具。现有候选中，绝大部分重复验证已由原串收据复用覆盖。E2 新增机会很少，回放也未增加可核查的代理合格产出。


#### Early-p11 · 20261121_compute-1_mattergpt_p11 P11 最终判定

[目录](../slices-inverse-generation/archive/early/20261121_compute-1_mattergpt_p11) · [代码](../slices-inverse-generation/archive/early/20261121_compute-1_mattergpt_p11/src/sample_design.py) · [配置](../slices-inverse-generation/archive/early/20261121_compute-1_mattergpt_p11/prereg.md) · [评价](../slices-inverse-generation/archive/early/20261121_compute-1_mattergpt_p11/src/checkpoints.py) · [报告](../slices-inverse-generation/archive/early/20261121_compute-1_mattergpt_p11/reports/P11_GO_STOP_Decision.md)。CONDITIONAL GO

【由数据推断】若下一步的计算预算不够，最低价值单位应为可信的、保存参数和失败的独立小样本，不是额外无真值生成。批准所需信息包括已准备的 CPU DFT 软件、势和参考路径、版本/许可、可用核数和新预算。 预算与批准清单  
CONDITIONAL GO 保留独立验证基准。DFT 执行在本环境 BLOCKED。 现有证据支持准备可信 DFT 核查。每一阶段已留下原结构、抽样权重和失败处理。真实双条件表现与稳定产出暂不可评。


#### Early-p12 · 20261121_compute-1_mattergpt_p12 CONDITIONAL GO

[目录](../slices-inverse-generation/archive/early/20261121_compute-1_mattergpt_p12) · [代码](../slices-inverse-generation/archive/early/20261121_compute-1_mattergpt_p12/src/benchmark.py) · [配置](../slices-inverse-generation/archive/early/20261121_compute-1_mattergpt_p12/audit/lattice_sensitivity_protocol.md) · [评价](../slices-inverse-generation/archive/early/20261121_compute-1_mattergpt_p12/src/benchmark.py) · [报告](../slices-inverse-generation/archive/early/20261121_compute-1_mattergpt_p12/reports/P12_GO_STOP_Decision.md) · [复现](../slices-inverse-generation/archive/early/20261121_compute-1_mattergpt_p12/audit/reproduction.md)。见原结论

Si、NaCl、BaS 技术合同通过，AgS 尚未通过。先保留三个结果，需单独审计 AgS。  
A20 沿用 P11 的 A_RANDOM:20 清单、五个性质对与原有入选概率。先核验资源、输入/赝势/参考态、SCF 自旋判定、失收敛处理与数据形式，再另取执行授权。采用层权重估计及失败标签上下界，主分析以唯一结构为单位。四个技术例留在本附录。涉及组成、晶系和分歧的覆盖见 A20 现有清单。


#### Early-p13 · 20261121_compute-1_mattersim_p13 CONDITIONAL GO

[目录](../slices-inverse-generation/archive/early/20261121_compute-1_mattersim_p13) · [代码](../slices-inverse-generation/archive/early/20261121_compute-1_mattersim_p13/src/render_reports.py) · [评价](../slices-inverse-generation/archive/early/20261121_compute-1_mattersim_p13/src/render_reports.py) · [报告](../slices-inverse-generation/archive/early/20261121_compute-1_mattersim_p13/reports/P13_GO_STOP_Decision.md)。见原结论

四结构工程合同通过。推荐 1M 作为下一批候选的低显存试评模型，5M 用于分歧诊断。当前证据不足以替换 SLI2Cry 的 NequIP 默认后端。 Si、NaCl、BaS 的 PBE 终态配对完成，Ag₂S₂ 条件缺口仍在。5M 的质量收益只在部分指标出现，没有一致的优胜。保留 NequIP OAM-S 和 OAM-L 供独立实现复核。  
3,832 项全量暂不启动。P13 支持独立的分层小批和有限 DFT 校准申请。优先补 Ag₂S₂ 类高分歧结构，同口径加入低分歧对照。下一阶段保持失败样本分母和模型身份，依次核验代表性、耗时长尾和异常判定。P12 的 DFT 尚待完整参考态和高成本体系覆盖。本轮无新增 DFT、训练或生成。


#### Early-p14 · 20261121_compute-1_mattersim_p14 P14 批量扩展决定

[目录](../slices-inverse-generation/archive/early/20261121_compute-1_mattersim_p14) · [代码](../slices-inverse-generation/archive/early/20261121_compute-1_mattersim_p14/src/sample.py) · [评价](../slices-inverse-generation/archive/early/20261121_compute-1_mattersim_p14/src/analysis.py) · [报告](../slices-inverse-generation/archive/early/20261121_compute-1_mattersim_p14/reports/P14_GO_STOP_Decision.md) · [复现](../slices-inverse-generation/archive/early/20261121_compute-1_mattersim_p14/audit/execution_commands.md)。STOP

固定门为 61/64 联合收敛进入常规放行评估，58/64 是最低条件放行计数。A–D 检查及输出账本用于识别失败。高低分歧、样本复杂度和势间结果详见相关报告。即使通过批单点精度门，批 FIRE 性能也需独立验证。  
STOP。MatterSim 1M 固定晶胞 56/64，联合 53/64。5M 联合 47/64，OAM-S 联合 55/64。


#### Early-p1 · 20261121_compute-1_pgcd_p1 GO / STOP Decision

[目录](../slices-inverse-generation/archive/early/20261121_compute-1_pgcd_p1) · [代码](../slices-inverse-generation/archive/early/20261121_compute-1_pgcd_p1/pgcd/src/compare_reserve_replay.py) · [配置](../slices-inverse-generation/archive/early/20261121_compute-1_pgcd_p1/configs) · [评价](../slices-inverse-generation/archive/early/20261121_compute-1_pgcd_p1/pgcd/src/compare_reserve_replay.py) · [报告](../slices-inverse-generation/archive/early/20261121_compute-1_pgcd_p1/reports/GO_STOP_Decision.md)。见原结论

当前停止正式生成。 已找到作者的旧 132/397 权重及 Zenodo 内三份旧论文系列候选。尚无一份完成共同的 183 词、415 最大长度、token ID、双路径与晶系接口、作者来源核验。此门触发后按协议停止。 权重判定


#### Early-p2 · 20261121_compute-1_pgcd_p2 PGCD P2 决策

[目录](../slices-inverse-generation/archive/early/20261121_compute-1_pgcd_p2) · [代码](../slices-inverse-generation/archive/early/20261121_compute-1_pgcd_p2/src/check_tokenizer.py) · [配置](../slices-inverse-generation/archive/early/20261121_compute-1_pgcd_p2/M1_PGCD_Fair_Comparison_Protocol.md) · [评价](../slices-inverse-generation/archive/early/20261121_compute-1_pgcd_p2/src/check_tokenizer.py) · [报告](../slices-inverse-generation/archive/early/20261121_compute-1_pgcd_p2/PGCD_P2_GO_STOP.md)。见原结论

C。已核查的作者资产未达到兼容门，采用统一配置的小规模 MatterGPT 重训路线。当前正式 GPU 实验 STOP。  
- 【已直接核查】四臂共同 EOS 通过边界回放，原生 M1 拒绝的真实双分量保留。CIF 的较低秩距离图还表明原生 True 与精确秩 3 有可复现差异，未来务必分报。 公平对照 · 回放及范围


#### Early-p3 · 20261121_compute-1_pgcd_p3 PGCD P3 最终判定

[目录](../slices-inverse-generation/archive/early/20261121_compute-1_pgcd_p3) · [代码](../slices-inverse-generation/archive/early/20261121_compute-1_pgcd_p3/pgcd/src/test_production_horizon_rank.py) · [评价](../slices-inverse-generation/archive/early/20261121_compute-1_pgcd_p3/pgcd/src/test_production_horizon_rank.py) · [依据](../slices-inverse-generation/archive/early/20261121_compute-1_pgcd_p3/reports/Baseline_Training_Report.md) · [报告](../slices-inverse-generation/archive/early/20261121_compute-1_pgcd_p3/reports/GO_STOP_Decision.md)。STOP

STOP，停止在周期秩策略准入。 不启动统一模型训练或正式四臂 GPU 对照。宿主检查时 GPU 3 空闲，阻塞来自算法合同。


#### Early-p4 · 20261121_compute-1_pgcd_p4 P4 最终决策

[目录](../slices-inverse-generation/archive/early/20261121_compute-1_pgcd_p4) · [代码](../slices-inverse-generation/archive/early/20261121_compute-1_pgcd_p4/src/analyze_corpus.py) · [配置](../slices-inverse-generation/archive/early/20261121_compute-1_pgcd_p4/reports/P4_Algorithm_Design.md) · [评价](../slices-inverse-generation/archive/early/20261121_compute-1_pgcd_p4/src/analyze_corpus.py) · [报告](../slices-inverse-generation/archive/early/20261121_compute-1_pgcd_p4/reports/P4_GO_STOP_Decision.md)。STOP

STOP 周期秩条件生成，GPU 3 不申请。  
1. 【已直接核查】精确秩及每分量的定义通过交叉验证。413-token 图是无 CIF 的人工 Si 商图，官方检查通过但 SLI2Cry 未返回 Stage 1，无法用于证明 0D 分子晶体可重建。


#### Early-p5 · 20261121_compute-1_pgcd_p5 PGCD P5 最终决策

[目录](../slices-inverse-generation/archive/early/20261121_compute-1_pgcd_p5) · [代码](../slices-inverse-generation/archive/early/20261121_compute-1_pgcd_p5/rapg/tests/benchmark.py) · [评价](../slices-inverse-generation/archive/early/20261121_compute-1_pgcd_p5/rapg/tests/benchmark.py) · [依据](../slices-inverse-generation/archive/early/20261121_compute-1_pgcd_p5/reports/P5_Novelty_Audit.md) · [报告](../slices-inverse-generation/archive/early/20261121_compute-1_pgcd_p5/reports/P5_GO_STOP_Decision.md)。STOP

STOP。归档 RAPG，不进入 MatterGPT 四臂生成。  
STOP 的具体触发项是核心图证书在实际保存的状态及完整候选集合中没有增量，且这一份实现的同语义检查耗时上升。对未知生成分布的收益维持未核查。GPU 设备没有访问，训练、正式生成、重建和 DFT 未执行。


#### Early-p6 · 20261121_compute-1_sli2cry_p6 P6 最终决定

[目录](../slices-inverse-generation/archive/early/20261121_compute-1_sli2cry_p6) · [代码](../slices-inverse-generation/archive/early/20261121_compute-1_sli2cry_p6/src/audit_env.py) · [配置](../slices-inverse-generation/archive/early/20261121_compute-1_sli2cry_p6/configs) · [评价](../slices-inverse-generation/archive/early/20261121_compute-1_sli2cry_p6/src/audit_env.py) · [报告](../slices-inverse-generation/archive/early/20261121_compute-1_sli2cry_p6/reports/P6_GO_STOP_Decision.md)。CONDITIONAL GO

CONDITIONAL GO，仅保留 CPU 解析梯度作为 Stage 2 工程候选。当前不启用 GPU，不替换生产默认。  
论文第四章可报告“SLI2Cry Stage 2 性能剖析与分段等价梯度”，以原始目标、精确导数、独立 CPU 调用计数、结构匹配及失败例为主体。如果要把它立为独立算法贡献，还需要新的、可证伪的数值机制，以及独立较难结构的质量确认。现有实现替换有限差分、重用仿射映射，完成了可复验的加速，但仍由经典误差传播、缓存与 L-BFGS-B 组成。未经 Stage 3 和独立物理评价，不应宣称新材料质量、热力学稳定性或完整解码链的同等质…


#### Early-p7 · 20261121_compute-1_sli2cry_p7 P7 最终决定

[目录](../slices-inverse-generation/archive/early/20261121_compute-1_sli2cry_p7) · [代码](../slices-inverse-generation/archive/early/20261121_compute-1_sli2cry_p7/sgal/src/fit_thresholds.py) · [训练相关](../slices-inverse-generation/archive/early/20261121_compute-1_sli2cry_p7/sgal/src/fit_thresholds.py) · [评价](../slices-inverse-generation/archive/early/20261121_compute-1_sli2cry_p7/sgal/src/evaluate_arms.py) · [报告](../slices-inverse-generation/archive/early/20261121_compute-1_sli2cry_p7/reports/P7_GO_STOP_Decision.md) · [复现](../slices-inverse-generation/archive/early/20261121_compute-1_sli2cry_p7/audit/P6_Reproduction.md)。STOP

固定的 48 和 40 两组均已交付。200–500 泛化队列依赖两组达标，本版因回退率与困难组未确证加速而停止扩大。Stage 3、材料稳定性和端到端生成未被评价。根因 · 质量 · 速度  
STOP 本版 SGAL。归档 CPU 原型和鞍点证据。


#### Early-p8 · 20261121_compute-1_sli2cry_p8 P8 决策

[目录](../slices-inverse-generation/archive/early/20261121_compute-1_sli2cry_p8) · [代码](../slices-inverse-generation/archive/early/20261121_compute-1_sli2cry_p8/src/compare8.py) · [配置](../slices-inverse-generation/archive/early/20261121_compute-1_sli2cry_p8/configs) · [评价](../slices-inverse-generation/archive/early/20261121_compute-1_sli2cry_p8/src/compare8.py) · [依据](../slices-inverse-generation/archive/early/20261121_compute-1_sli2cry_p8/reports/P8_Novelty_Audit.md) · [报告](../slices-inverse-generation/archive/early/20261121_compute-1_sli2cry_p8/reports/P8_GO_STOP_Decision.md) · [复现](../slices-inverse-generation/archive/early/20261121_compute-1_sli2cry_p8/audit/P7_Reproduction.md)。STOP

STOP NCAO 作为独立优化算法。 这是一项机制收益否证，解析梯度、矩阵自由 HVP 的工程和数值证据保留。


#### Diag-p15 · p15_20261120 P1.5｜最终决定

[目录](../slices-inverse-generation/archive/diagnostic/p15_20261120) · [代码](../slices-inverse-generation/archive/diagnostic/p15_20261120/src/experimental/train_clean_cpu.py) · [配置](../slices-inverse-generation/archive/diagnostic/p15_20261120/configs) · [训练相关](../slices-inverse-generation/archive/diagnostic/p15_20261120/src/experimental/train_clean_cpu.py) · [评价](../slices-inverse-generation/archive/diagnostic/p15_20261120/src/experimental/check_artifacts.py) · [依据](../slices-inverse-generation/archive/diagnostic/p15_20261120/reports/P15B_clean_baseline.md) · [报告](../slices-inverse-generation/archive/diagnostic/p15_20261120/reports/P15_final_decision.md)。见原结论

2,383 个 CIF 中 4 对通过结构等价检查，去重后 2,379。新划分 1,903/238/238，未发现识别出的等价结构跨划分。B3 的验证 CE 为 0.39153，独立测试 CE 为 0.35247。属于仓库附带小规模数据，证据不覆盖 Alex-20 全量复现。C 的 10 个种子是采样批种子，未重复训练 checkpoint。  
以 M1 作为后续强规则基线，当前 PGPF 全量训练 NO-GO。 审计图率从 78/200 到 196/200，配对差 +59.0 pp [+55.5, +62.5]。最重要的全请求结构产率从 81/200 到 194/200，配对差 +56.5 pp [+52.0, +61.0]。按冻结门，M1 审计图率 ≥95%，覆盖相关余量仅 4/200，未触发 M2/M3。两种 GNN 的额外效果均为 INCONCLUSIVE。  
GPU 用时 318 秒，约 0.0883 GPU·h。训练与推理只在授权 GPU0，SLI2Cry 在 compute-2 CPU。先前本项目 CPU 训练尝试保留原日志，以切换 GPU 为停止原因。首个 GPU 启动的路径身份预检在 CUDA 前停下，修正身份核验后执行成功。父结果和基座未写回。


#### Diag-p16 · p16_20261120 P1.6｜最终研究决定

[目录](../slices-inverse-generation/archive/diagnostic/p16_20261120) · [代码](../slices-inverse-generation/archive/diagnostic/p16_20261120/src/sample_p16.py) · [配置](../slices-inverse-generation/archive/diagnostic/p16_20261120/configs) · [训练相关](../slices-inverse-generation/archive/diagnostic/p16_20261120/src/train_seed.py) · [评价](../slices-inverse-generation/archive/diagnostic/p16_20261120/src/evaluate_phase.py) · [报告](../slices-inverse-generation/archive/diagnostic/p16_20261120/reports/P16_final_research_decision.md) · [复现](../slices-inverse-generation/archive/diagnostic/p16_20261120/configs/reproduce.md)。见原结论

PGPF 仍 NO-GO。RAPO 仍 NO-GO。保留 Reserve 作为等预算工程基线选项。 三枚独立训练模型上已经观察到纯规则收益。下一步首要问题是请求晶系和周期邻接怎样成为可实现的三维几何约束。  
B 和 C GPU0 合计 1179 秒，0.328 GPU·h。B 的回执采用事后释放核查的保守上界，因为外层脚本尾部故障。原始输出和该故障保留。B/C 解码串行分阶段使用 CPU，D 使用六进程 CPU。原始日志、失败以及旧工作区均保留。资源许可来自当前协议和前轮“可以使用0卡，之后也可以”。没有训练 GNN 或偏好模型。


#### Diag-p17 · p17_20261120 P1.7｜最终研究决定

[目录](../slices-inverse-generation/archive/diagnostic/p17_20261120) · [代码](../slices-inverse-generation/archive/diagnostic/p17_20261120/src/sample_reserve.py) · [配置](../slices-inverse-generation/archive/diagnostic/p17_20261120/configs) · [评价](../slices-inverse-generation/archive/diagnostic/p17_20261120/src/evaluate_reserve.py) · [报告](../slices-inverse-generation/archive/diagnostic/p17_20261120/reports/P17_final_research_decision.md) · [复现](../slices-inverse-generation/archive/diagnostic/p17_20261120/configs/reproduce.md)。见原结论

M1-Reserve 是本阶段规则生成基线。学习式几何初始化和修正均暂不准入，PGPF 和 RAPO 保持 NO-GO。  
1. 构造可验证原子轨道的晶系条件初始嵌入。先用原始 CIF 正控制核对 SG、坐标变换和图自同构匹配。生成端需要明确区分用户请求晶系与模型输出 SG token。在相同图、相同约束质量护栏和等求解预算下比较可实现率、0.01 Å 命中与精确 SG。优先验证正确轨道能否救回晶格单约束无法改善的样本。  
2. 基于局部距离裕度的周期邻接稳健拟合。把在多个阈值都稳定的目标边与仅在临界阈值出现的边区分，并独立比较阈值跨度内的等价率、晶系以及 OAM-S 力和 OAM-L 能量。用相同初始图做配对并保留失败。若收益只来自改变提图阈值或超过预设质控，停止该方向。


#### Diag-p18 · p18_20261120 P1.8｜最终研究决定

[目录](../slices-inverse-generation/archive/diagnostic/p18_20261120) · [代码](../slices-inverse-generation/archive/diagnostic/p18_20261120/src/test_mechanisms.py) · [配置](../slices-inverse-generation/archive/diagnostic/p18_20261120/configs) · [评价](../slices-inverse-generation/archive/diagnostic/p18_20261120/src/test_mechanisms.py) · [报告](../slices-inverse-generation/archive/diagnostic/p18_20261120/reports/P18_final_research_decision.md) · [复现](../slices-inverse-generation/archive/diagnostic/p18_20261120/configs/reproduce.md)。见原结论

保留 M1-Reserve 与原生 SLI2Cry。当前没有通过联合科学护栏的新拟合算法。两条 GNN 路线均 NO-GO。  
1. 单独检验原生 S0 前的度量缩放与真实站点轨道是否可辨识。优先从带真实空间群操作、已知 Wyckoff 的独立 CIF 做不带标签泄漏的图到轨道可辨识对照。先锁定至少 30 个生成来源条件合格状态。样本身份、图对应及操作证据要能独立复查。对照原生嵌入、只投影晶格和轨道初始化，在同预算确认 0.01 Å 及宽容差命中、力能和最短距。没有新增信息可辨识性或小样本依旧越过护栏时关闭初始化方向。  
2. 将几何真实改变与提图阈值改变分开验证。固定至少两套未校准网格及独立 CIF，先测边的稳定性能否在小幅物理扰动和表示变换下复测。通过才比较原生、旧统一软约束与按稳定边和临界边加权。跨阈值等价率相对统一至少 +10 pp 且区间下界为正，晶系与质量护栏同时过。若轨道和邻接各自未通过，继续停止联动与神经网络。


#### Diag-p19 · p19_20261120 P1.9｜最终研究决定

[目录](../slices-inverse-generation/archive/diagnostic/p19_20261120) · [代码](../slices-inverse-generation/archive/diagnostic/p19_20261120/src/analyze_perturbation.py) · [配置](../slices-inverse-generation/archive/diagnostic/p19_20261120/configs) · [评价](../slices-inverse-generation/archive/diagnostic/p19_20261120/src/analyze_perturbation.py) · [报告](../slices-inverse-generation/archive/diagnostic/p19_20261120/reports/P19_final_research_decision.md) · [复现](../slices-inverse-generation/archive/diagnostic/p19_20261120/configs/reproduce.md)。见原结论

轨道方向先补充有竞争关系的输入，而非继续堆单例。只可在同带元素周期图、同规范空间群、同真实映射的多构型或独立晶体中比较轨道集合。锁定至少 50 个独立、非平凡且输入可比的测试状态。若确证一个输入跨多个合法轨道，不再使用单一确定性目标。具体是否值得多假设建模仍需独立的区分信号。  
边方向暂停以固定几何 EconNN 持久度作为直接优化权重。下一次只验证为何输入周期边与可实现的几何邻域分离，先用经过站点对应与镜像认证的独立 CIF 作正对照，再核查生成图经几何恢复能否改善绝对边判别。原位距离、局部归一化距离和以图约束直接重建应并列。若置信度只能超过弱基线而不能给出可靠正向判别，关闭该信号线。


#### Diag-p20 · p20_20261120 P2.0 最终研究决策

[目录](../slices-inverse-generation/archive/diagnostic/p20_20261120) · [代码](../slices-inverse-generation/archive/diagnostic/p20_20261120/src/constructive_identifiability.py) · [配置](../slices-inverse-generation/archive/diagnostic/p20_20261120/configs) · [报告](../slices-inverse-generation/archive/diagnostic/p20_20261120/reports/P20_final_research_decision.md) · [复现](../slices-inverse-generation/archive/diagnostic/p20_20261120/configs/reproduce.md)。见原结论

先验证输入周期图到可实现几何的约束，暂缓两条学习路线。 同胞提图一致已实证。当前自然 CIF 的几何多解观测不足以进入模型训练，三个固定晶胞反例已经推翻“一套图条件必对应一套坐标”的一般命题。  
1. 整数周期边约束的几何可实现性检查与恢复。 在给定图上直接保留有元素的站点和完整整数镜像。对短程碰撞、真实目标边和近邻非边分别构造等变约束，给出可实现证书或冲突列表。先以原生 S0 和原生 GFN 为对照，再验证启用约束能否在固定提图器上改善确切周期边及完整图恢复。原始 CIF 与其变胞为阳性控制，归档碰撞、长源边和镜像案例照常计入。以源边召回和整图等价率为主，报告非边误纳、最短距及固定预算，并独立记录任何后续力与能量验证…


#### Diag-p21 · p21_20261120 P2.1 最终研究决策

[目录](../slices-inverse-generation/archive/diagnostic/p21_20261120) · [代码](../slices-inverse-generation/archive/diagnostic/p21_20261120/src/analyze_results.py) · [配置](../slices-inverse-generation/archive/diagnostic/p21_20261120/configs) · [评价](../slices-inverse-generation/archive/diagnostic/p21_20261120/src/analyze_results.py) · [报告](../slices-inverse-generation/archive/diagnostic/p21_20261120/reports/P21_final_research_decision.md) · [复现](../slices-inverse-generation/archive/diagnostic/p21_20261120/configs/reproduce.md)。见原结论

停止增加同类周期边距离罚。保留 M1-Reserve 和原生 SLI2Cry。 已验证的整数映射通过。生成队列里两类显式约束未增加整图恢复。固定胞多初值的三组构造对，经相同力场精修后，每组只观察到一类合格终态。  
本轮全部 CPU，未重跑完整 SLI2Cry，也未训练、修改基线或进行 DFT。技术故障与证据恢复记录见 复现与核验。


#### Diag-p22 · p22_20261120 P2.2 最终研究决策

[目录](../slices-inverse-generation/archive/diagnostic/p22_20261120) · [代码](../slices-inverse-generation/archive/diagnostic/p22_20261120/src/analyze.py) · [配置](../slices-inverse-generation/archive/diagnostic/p22_20261120/configs) · [评价](../slices-inverse-generation/archive/diagnostic/p22_20261120/src/analyze.py) · [报告](../slices-inverse-generation/archive/diagnostic/p22_20261120/reports/P22_final_research_decision.md) · [复现](../slices-inverse-generation/archive/diagnostic/p22_20261120/configs/reproduce.md)。见原结论

可继续开发有界证书，校准需复验。停止当前竞争罚分进入生成流程，暂不开发学习式邻居选择网络。 控制组的局部机制可重复，生成组没有产生整图增量。  
B 的原始组正控只过 19/20，未达本轮正式准入。B 的有界冲突证明可以保留为方法事实。C 的生成结论不外推到无条件拓扑可实现性，也不为训练 GNN、MatterGPT 或概率模型提供依据。M1-Reserve 与原生 SLI2Cry 继续作正式基线。  
1. 带独立校准的整数闭环可行性筛查。 在困难组求解前按有限提升路径给出冲突和退出证据，通过独立、按化学体系留出的 CIF 测试区间覆盖和误判，比较单边/盒检查与加入闭环的净覆盖。把 A-CIF-02 类的真图区间外样本纳入失败审计，保持原域所有结果。门槛应在新数据进入之前冻结。不能用证书淘汰 UNKNOWN 或据此重写旧生成率。


#### Diag-p23 · p23_20261120 P2.3 最终研究决策

[目录](../slices-inverse-generation/archive/diagnostic/p23_20261120) · [代码](../slices-inverse-generation/archive/diagnostic/p23_20261120/src/analyze_and_verify.py) · [配置](../slices-inverse-generation/archive/diagnostic/p23_20261120/configs) · [评价](../slices-inverse-generation/archive/diagnostic/p23_20261120/src/analyze_and_verify.py) · [报告](../slices-inverse-generation/archive/diagnostic/p23_20261120/reports/P23_final_research_decision.md) · [复现](../slices-inverse-generation/archive/diagnostic/p23_20261120/configs/reproduce.md)。见原结论

保留独立校准的整数冲突证书。停止当前双端验收更新进入生成主流程，不开发 Transformer。 C4 通过 20/20 独立留出门。证书路由减少固定域重复搜索。当前原生验收能保护已正确图，在测试的两类生成起点上未产生一个新完整图。  
2. 针对具体局部错边的最小原生提议。 U3/U4 的失败集中在整体梯度提议把已经正确的边弄丢。可用有认证画像的少数活动站点在固定域枚举小步，只用真实原生图判定局部修补是否全图无退。以目标边丢失数、非边误纳、等调用整图收益为正式对照，不延长既有梯度预算。若仍无新增且质量合格的整图，关闭。该方案尚无实验收益证明。  
1. 分级、早停的整数闭环证书。 先用自像、盒和简短周期闭环检查，只在未决且预期成本有收益时搜索更深路径。所有拒绝仍需可复算证书。以独立 CIF 20/20、不增加误筛、保留 UNKNOWN、已证明冲突覆盖和多次等资源计时为门。C4 证明覆盖 44/86，但证书吞掉绝大部分收益，这给出了明确可优化的开销。


#### Diag-p24 · p24_20261120 P2.4 最终研究决定

[目录](../slices-inverse-generation/archive/diagnostic/p24_20261120) · [代码](../slices-inverse-generation/archive/diagnostic/p24_20261120/src/analyze_and_verify_p24.py) · [配置](../slices-inverse-generation/archive/diagnostic/p24_20261120/configs) · [评价](../slices-inverse-generation/archive/diagnostic/p24_20261120/src/analyze_and_verify_p24.py) · [报告](../slices-inverse-generation/archive/diagnostic/p24_20261120/reports/P24_final_research_decision.md) · [复现](../slices-inverse-generation/archive/diagnostic/p24_20261120/configs/reproduce.md)。见原结论

采用 C2 作为固定域证书的默认工程流程。停止当前局部提议用于生成整图恢复。联合实验门未通过，Transformer 延后。 C2 保留全部冻结 C4 判定，用更快的局部判定替换了大部分深搜。G4 有可复核局部修补和护栏证据，重点错图的整图指标未达到继续条件。  
2. 由冲突闭环导出的晶格可行域。 对固定 L 已证冲突将 \(\lVert tL\rVert\le \sum u_e\) 改写成 Gram 度量的必要条件，与晶系和体积边界求交。优先做可实现域判别和肯定/未知/反证标注，避免重复 P2.1 的无引导可变胞优化。需要独立 CIF 阳性对照和对域扩大后的实测质量验证。旧固定域冲突不能用于否定全局图可实现性。  
1. C2 的整数证书覆盖与成本外部验证。 在新增且分层隔离的晶系/元素组合上冻结 C4，记录短环证书的冗余、误筛和不同结构规模下的 CPU 成本。可以用按端点与位移索引的静态整数表避免重复生成短环，和本轮 C2 比较算力、逐图状态和完整证明。只在独立数据与多轮同预算下确认净收益后，再考虑论文里的算法贡献。


#### P15 · p15_20261122 P15 判定与论文位置

[目录](../slices-inverse-generation/archive/project/p15_20261122) · [代码](../slices-inverse-generation/archive/project/p15_20261122/src/evaluate_pilot.py) · [配置](../slices-inverse-generation/archive/project/p15_20261122/configs) · [评价](../slices-inverse-generation/archive/project/p15_20261122/src/evaluate_pilot.py) · [报告](../slices-inverse-generation/archive/project/p15_20261122/reports/P15_decision.md)。CONDITIONAL GO

CONDITIONAL GO。直接根因已确认，模型学习与采样的因果分摊为 INCONCLUSIVE。 C1 达到独立扩大验证的 pilot 门，保留作为强解码对照。  
7. 下一步优先用固定三个条件族和独立 checkpoints 比较 C0、C1、声明数上限及完整约束，隔离词表门和 EOS 的贡献。建议每臂先取 300 条，三个条件族各 100 条。锁定未见目标及 RNG、共同终点验收、每请求与每秒合理且唯一结构产出、代理命中和多样性护栏。C1 是 EOS 消融，C2 是实际强对照，C3 用来衡量原生校验加码的开销。后续 Graph-aware 需在强约束对照上贡献额外有效产出。  
1. 396 次失败都发生于模型生成的原始边未引用某些已声明节点。127 次声明超过 20 个可寻址节点，269 次仍在词表范围但结束时缺边。396 次的独立端点与原生解析逐条一致。


## 基线与补充


#### GitHub_Sync_Report · GitHub_Sync_Report MatterGPT / SLICES GitHub 同步完成

[目录](../slices-inverse-generation/archive/project/experiments/GitHub_Sync_Report) · [报告](../slices-inverse-generation/archive/project/experiments/GitHub_Sync_Report/GitHub_Sync_README.md)。见原结论

GitHub 的公开 main 已正常推送并通过独立抓取核验。发布提交 0e1fb2ab。最终提交为 0e1fb2abe372071b870a021aa94272eb3bb5f5f7。


#### baseline_bandgap_seed42 · baseline_bandgap_seed42

[目录](../slices-inverse-generation/archive/project/experiments/baseline_bandgap_seed42)。见原结论

baseline_bandgap_seed42


#### baseline_bandgap_seed43 · baseline_bandgap_seed43

[目录](../slices-inverse-generation/archive/project/experiments/baseline_bandgap_seed43)。见原结论

baseline_bandgap_seed43


#### baseline_bandgap_seed44 · baseline_bandgap_seed44

[目录](../slices-inverse-generation/archive/project/experiments/baseline_bandgap_seed44)。见原结论

baseline_bandgap_seed44


#### baseline_eform_seed42 · baseline_eform_seed42

[目录](../slices-inverse-generation/archive/project/experiments/baseline_eform_seed42)。见原结论

baseline_eform_seed42


#### baseline_eform_seed43 · baseline_eform_seed43

[目录](../slices-inverse-generation/archive/project/experiments/baseline_eform_seed43)。见原结论

baseline_eform_seed43


#### baseline_eform_seed44 · baseline_eform_seed44

[目录](../slices-inverse-generation/archive/project/experiments/baseline_eform_seed44)。见原结论

baseline_eform_seed44


#### baseline_joint_seed42 · baseline_joint_seed42

[目录](../slices-inverse-generation/archive/project/experiments/baseline_joint_seed42)。见原结论

baseline_joint_seed42


#### baseline_joint_seed43 · baseline_joint_seed43

[目录](../slices-inverse-generation/archive/project/experiments/baseline_joint_seed43)。见原结论

baseline_joint_seed43


#### baseline_joint_seed44 · baseline_joint_seed44

[目录](../slices-inverse-generation/archive/project/experiments/baseline_joint_seed44)。见原结论

baseline_joint_seed44


#### smoke_eform_seed42 · smoke_eform_seed42

[目录](../slices-inverse-generation/archive/project/experiments/smoke_eform_seed42)。见原结论

smoke_eform_seed42


#### smoke_eform_seed42_v2 · smoke_eform_seed42_v2

[目录](../slices-inverse-generation/archive/project/experiments/smoke_eform_seed42_v2)。见原结论

smoke_eform_seed42_v2


## P 系列


#### P16 · P16_constraint_validation P16 判定与后续公平比较合同

[目录](../slices-inverse-generation/archive/project/experiments/P16_constraint_validation) · [代码](../slices-inverse-generation/archive/project/experiments/P16_constraint_validation/src/generate.py) · [配置](../slices-inverse-generation/archive/project/experiments/P16_constraint_validation/configs) · [评价](../slices-inverse-generation/archive/project/experiments/P16_constraint_validation/src/analysis.py) · [报告](../slices-inverse-generation/archive/project/experiments/P16_constraint_validation/reports/P16_decision.md)。见原结论

C3−C2 合理产出差 +3.0 [+1.3, +4.7] pp。本轮生成作业额外耗时 33.0%。C3/C2 单位服务分钟唯一结构产出分开为 8.27 和 8.43。C3 的额外图终止检查按两项共同门禁判定。P15 测到的 26% 仅作为先前参考。  
C2 INCONCLUSIVE。C3 RETAIN_C2_POLICY。 端点结构和采样性能结论限于九个冻结权重及固定目标。C2 结构产出已独立确认，统一基线尚未放行。保留 C2 作为固定的强诊断对照，后续仍同时报告 C0。  
Graph Bias 保留但收窄到因果可见的边端点及 EOS 预测。当前约束已限制索引和词法，Graph Bias 的实质门槛是共同 C2、共同算力下改善合法唯一图/结构产出，或减少到达合格终点的 token 和计算。若仅在 C0 下减少不合法输出、共用 C2 后收益消失，停止把它当成独立算法线。


#### P17 · P17_cross_attention P17 结论与算法去留

[目录](../slices-inverse-generation/archive/project/experiments/P17_cross_attention) · [代码](../slices-inverse-generation/archive/project/experiments/P17_cross_attention/src/core.py) · [配置](../slices-inverse-generation/archive/project/experiments/P17_cross_attention/configs) · [训练相关](../slices-inverse-generation/archive/project/experiments/P17_cross_attention/src/train.py) · [评价](../slices-inverse-generation/archive/project/experiments/P17_cross_attention/src/analysis_p17.py) · [报告](../slices-inverse-generation/archive/project/experiments/P17_cross_attention/reports/P17_decision.md)。STOP

Cross-Attention未通过联合条件门。 保留结果，不以训练 loss 或单 seed 代替端点证据。  
证据范围为 MatterGPT v4.0.2 工程基线上的算法实验 。三训练 seed、固定目标。论文的完整 Alex-20 复现仍待原始归档。  
额外训练的影响由 M1 对 M0 单列。同参数 M3 对 M4 检验普通残差能否达到相同收益。多样性结果见标准化结构指纹、组成与晶系表。C0/C2 的模型交互留有区间，先评估同一解码器内的模型差。  
STOP。 判定适用于当前插层、残差初始化、500 步预算和验证合同。


#### P18 · P18_graph_attention_cpu 保留判断及后续验证边界

[目录](../slices-inverse-generation/archive/project/experiments/P18_graph_attention_cpu) · [代码](../slices-inverse-generation/archive/project/experiments/P18_graph_attention_cpu/src/causality_audit.py) · [配置](../slices-inverse-generation/archive/project/experiments/P18_graph_attention_cpu/configs) · [评价](../slices-inverse-generation/archive/project/experiments/P18_graph_attention_cpu/src/causality_audit.py) · [报告](../slices-inverse-generation/archive/project/experiments/P18_graph_attention_cpu/reports/P18_decision.md)。STOP

EOS 全集与 C2 可结束前缀均单列。后者的配对 Brier 改善 +0.0708 [+0.0553, +0.0879]。原生可计算的 EOS 分类增益不作为论文的独立模型收益。  
P17 Cross-Attention/Gate STOP 原记录沿用，P18 不训练 MatterGPT。基线输入锁确认 M0 来自 P14 原 checkpoint，M1 来自同架构 P17。共同 C0/C2 与固定 24 CPU worker 的结构评价为后续验证的固定参考。本阶段只核查该接口。  
STOP。 当前 CPU 证据不足以启动此 Graph Bias 的 GPU Pilot。


#### P19 · P19_legal_endpoint_loss P19 放行判断

[目录](../slices-inverse-generation/archive/project/experiments/P19_legal_endpoint_loss) · [代码](../slices-inverse-generation/archive/project/experiments/P19_legal_endpoint_loss/src/analyze.py) · [配置](../slices-inverse-generation/archive/project/experiments/P19_legal_endpoint_loss/configs) · [评价](../slices-inverse-generation/archive/project/experiments/P19_legal_endpoint_loss/src/analyze.py) · [报告](../slices-inverse-generation/archive/project/experiments/P19_legal_endpoint_loss/reports/P19_decision.md)。STOP

5. 候选集合大小稳定吗？ 2–4、5–8、9+ 桶均通过退化护栏。小桶的 Top‑1 差为零，大桶未显示可信排序提升。护栏通过只支持本实验范围内没有观测到大幅退化。  
确认集合有 158 个结构 Group ID、12,300 个端点。主比较含至少两个合法候选的 12,288 个端点，覆盖 157 组。以下差值均为 L2 减对照。区间来自按结构配对、按确认组分层的 10,000 次 bootstrap。  
STOP。冻结主干 CPU 结果未证明动态合法集合损失优于普通端点加权。


#### P20 · P20_multiview_contrastive_cpu P20 结论与全模型放行判断

[目录](../slices-inverse-generation/archive/project/experiments/P20_multiview_contrastive_cpu) · [代码](../slices-inverse-generation/archive/project/experiments/P20_multiview_contrastive_cpu/src/run_probe.py) · [配置](../slices-inverse-generation/archive/project/experiments/P20_multiview_contrastive_cpu/configs) · [评价](../slices-inverse-generation/archive/project/experiments/P20_multiview_contrastive_cpu/src/audit_data.py) · [依据](../slices-inverse-generation/archive/project/experiments/P20_multiview_contrastive_cpu/reports/P20_contrastive_method_review.md) · [报告](../slices-inverse-generation/archive/project/experiments/P20_multiview_contrastive_cpu/reports/P20_decision.md)。STOP

STOP 当前多视图对比学习线。 本轮的周期图和三维等价审计支持构造有效的正例。额外收益与条件生成数据支持没有通过总体放行。


#### P21 · P21_condition_curriculum P21 双路线裁决

[目录](../slices-inverse-generation/archive/project/experiments/P21_condition_curriculum) · [代码](../slices-inverse-generation/archive/project/experiments/P21_condition_curriculum/src/reports.py) · [配置](../slices-inverse-generation/archive/project/experiments/P21_condition_curriculum/configs) · [评价](../slices-inverse-generation/archive/project/experiments/P21_condition_curriculum/src/reports.py) · [依据](../slices-inverse-generation/archive/project/experiments/P21_condition_curriculum/reports/P21_condition_baseline_audit.md) · [报告](../slices-inverse-generation/archive/project/experiments/P21_condition_curriculum/reports/P21_decision.md)。见原结论

1. 非零带隙的局部连续条件。 保留原线性前缀，首先比较常数预算的 RBF 残差、非线性 MLP 和原线性。只在有标签覆盖的真值邻域和三种子上检查 NLL 与真假区分，并保留零值和远值护栏。Fourier 在当前冻结响应和未训练特征证据下不值得直接投入正式训练。区间宽度的第一项工程验证可先用形成能，保持宽度零的原接口。A 暂不进入完整模型 GPU Pilot，独立小模块结果仍缺。  
2. EOS 专项的、按规模控制的难度。 先固定更强简单基线，量化 EOS 误差残差能否稳定地识别困难样本。若确有增量，只推进 EOS 学习难度的排序验证，对照等曝光、节点数、长度、同冻结解码。通用图复杂度课程暂不进入 GPU Pilot。每条路线各自消融，不混用条件编码与数据排序。


#### P22 · P22_rbf_eos_curriculum P22 去留及下一步

[目录](../slices-inverse-generation/archive/project/experiments/P22_rbf_eos_curriculum) · [代码](../slices-inverse-generation/archive/project/experiments/P22_rbf_eos_curriculum/src/models.py) · [配置](../slices-inverse-generation/archive/project/experiments/P22_rbf_eos_curriculum/configs) · [评价](../slices-inverse-generation/archive/project/experiments/P22_rbf_eos_curriculum/src/reports.py) · [报告](../slices-inverse-generation/archive/project/experiments/P22_rbf_eos_curriculum/reports/P22_decision.md)。STOP

RBF 不优于简单等预算对照，不能归因为非零带隙局部条件改善。本轮不进入生成评价，未出现可验证的带隙生成误差、性质命中或结构成功率变化。EOS 的新增特征适用于读取已知完整训练序列的难度打分。首次合法前缀的在线诊断没有可信改善。


#### P24 · P24_nlp_training_algorithms P24 研究裁决

[目录](../slices-inverse-generation/archive/project/experiments/P24_nlp_training_algorithms) · [代码](../slices-inverse-generation/archive/project/experiments/P24_nlp_training_algorithms/src/model24.py) · [配置](../slices-inverse-generation/archive/project/experiments/P24_nlp_training_algorithms/configs) · [训练相关](../slices-inverse-generation/archive/project/experiments/P24_nlp_training_algorithms/src/training_objectives.py) · [评价](../slices-inverse-generation/archive/project/experiments/P24_nlp_training_algorithms/src/analyze_generation24.py) · [依据](../slices-inverse-generation/archive/project/experiments/P24_nlp_training_algorithms/reports/P24_rho1_reference_model_audit.md) · [报告](../slices-inverse-generation/archive/project/experiments/P24_nlp_training_algorithms/reports/P24_decision.md)。STOP

1. I2 经过 0.6、0.3、0 课程比例，到第 150 步自然停止。相对固定更新 I0/I1，长序列 NLL 分别改善 0.007870/0.014463 nat/token，配对区间支持小幅改善。较冻结 M1 起点的长序列 NLL 仍上升。按原方法验证最佳时点做敏感性分析时，I0 表现更优。


#### P25 · P25_data_selection_unlikelihood P25 研究裁决

[目录](../slices-inverse-generation/archive/project/experiments/P25_data_selection_unlikelihood) · [代码](../slices-inverse-generation/archive/project/experiments/P25_data_selection_unlikelihood/src/train_ul25.py) · [配置](../slices-inverse-generation/archive/project/experiments/P25_data_selection_unlikelihood/configs) · [训练相关](../slices-inverse-generation/archive/project/experiments/P25_data_selection_unlikelihood/src/train_ul25.py) · [评价](../slices-inverse-generation/archive/project/experiments/P25_data_selection_unlikelihood/src/analyze_less25.py) · [报告](../slices-inverse-generation/archive/project/experiments/P25_data_selection_unlikelihood/reports/P25_decision.md)。STOP

2. Unlikelihood 的监督信号可复查。高概率负在 seed42 全部 274,524 真实位置上没有误惩 gold，保留 15,224 个证书候选。三个种子的 33 个可定位错误全部被独立后端拒绝。所有 3,072 个抽查认证位置也被 C2 排除。这解释两种机制的覆盖关系，不能外推到全部 Crystal 类型或任意训练权重。  
1. LESS 可在规模 1,903 的 MatterGPT 数据上做 optimizer-aware 缓存与交叉拟合。结论限于两 head warmup 快照、256 维和一阶实测一步 head 变化。较强简单基线及稳定性失败后，D 线没有真实子集延训、等 GPU 小时或 C0/C2 端点证据。


#### P26 · P26_dataset_reconstruction P26 决策

[目录](../slices-inverse-generation/archive/project/experiments/P26_dataset_reconstruction) · [代码](../slices-inverse-generation/archive/project/experiments/P26_dataset_reconstruction/src/alex26.py) · [配置](../slices-inverse-generation/archive/project/experiments/P26_dataset_reconstruction/reports/P26_pretraining_finetuning_design.md) · [报告](../slices-inverse-generation/archive/project/experiments/P26_dataset_reconstruction/reports/P26_decision.md)。见原结论

无标签预训练进入设计，快照单属性迁移进入设计，完整作者 Alex-20 和严格逐标签方法队列仍 BLOCKED。 双属性主任务暂缓。P26 已完成数据审计与训练协议，全程 CPU，未训练、未生成、未以 Test 选择超参数。  
若用户日后提供作者 ZIP，仅按正式发布 checksum、文件 schema、来源行映射和原划分做验收。若路径仍受阻，则在新版数据目录独立完成 Alexandria 的固定发行证据、task/能量参考、CIF 结构重叠和双目标覆盖后再决定是否扩任务。未经确认的数据仍留 C。


#### P27 · P27_pretrain_transfer P27 Pilot 判定

[目录](../slices-inverse-generation/archive/project/experiments/P27_pretrain_transfer) · [代码](../slices-inverse-generation/archive/project/experiments/P27_pretrain_transfer/src/model27.py) · [配置](../slices-inverse-generation/archive/project/experiments/P27_pretrain_transfer/config) · [训练相关](../slices-inverse-generation/archive/project/experiments/P27_pretrain_transfer/src/train27.py) · [评价](../slices-inverse-generation/archive/project/experiments/P27_pretrain_transfer/src/evaluate27.py) · [报告](../slices-inverse-generation/archive/project/experiments/P27_pretrain_transfer/reports/P27_decision.md)。STOP

1. 预训练收益 。外部训练实际使用 21,680 条，另留 1,141 条。验证 NLL 从 5.4020 到 1.3164，验证趋势是否逐点下降为 True。原始 24,668 条中的 A 重复组未摄入。  
4. 全冻结 。T2 工程梯度隔离通过，可训练 5,120 参数。相对于 T1 的验证 NLL 差为 +0.0644。效果和成本需同时核对。  
STOP_BEFORE_FORMAL。 仅在 seed 42 上检验有界训练。三 seed 正式结论和物性科学结论都不由本轮替代。


#### P28 · P28_fudge_mbr P28 最终裁决

[目录](../slices-inverse-generation/archive/project/experiments/P28_fudge_mbr) · [代码](../slices-inverse-generation/archive/project/experiments/P28_fudge_mbr/src/eval_base_saved28.py) · [配置](../slices-inverse-generation/archive/project/experiments/P28_fudge_mbr/config) · [评价](../slices-inverse-generation/archive/project/experiments/P28_fudge_mbr/src/eval_base_saved28.py) · [报告](../slices-inverse-generation/archive/project/experiments/P28_fudge_mbr/reports/P28_decision.md)。见原结论

2. P27 的固定监督量结论更新。主目标同预算 T1 C0 8/28，对 T0 0/28。等算力 T0equal 11/28，C2 端点原样通过核对。P27 仍不放行。  
8. FUDGE 单卡推理 53.40 秒（0.01483 GPU·h），判别器增加逐步计算。结构 MBR 各次选择约毫秒级，依赖之前的生成与重构支出，两条路线不能按纯选择时长对比。  
5. 同预算重排序 F4 与在线 F1 的 C2 Top 10 为 F1_a1 命中 1/10、合理 8/10；F4 命中 0/10、合理 8/10。只可在该固定池上比较。无证据支持宣称跨 seed 或真实属性优越。  
FUDGE STOP_BEFORE_THREE_SEEDS。结构 DMBR/KMBR 不扩大，属性驱动 MBR BLOCKED。


#### P29 · P29_serialization_cfg P29 决定

[目录](../slices-inverse-generation/archive/project/experiments/P29_serialization_cfg) · [代码](../slices-inverse-generation/archive/project/experiments/P29_serialization_cfg/src/method29.py) · [配置](../slices-inverse-generation/archive/project/experiments/P29_serialization_cfg/config) · [评价](../slices-inverse-generation/archive/project/experiments/P29_serialization_cfg/src/eval29.py) · [报告](../slices-inverse-generation/archive/project/experiments/P29_serialization_cfg/reports/P29_decision.md)。见原结论

随机等价序列增强 CONDITIONAL GO（限替代序列泛化证据）。形成能 CFG STOP。两项生成放行均失败。


#### P30 · P30_constrained_curriculum P30 最终裁决

[目录](../slices-inverse-generation/archive/project/experiments/P30_constrained_curriculum) · [代码](../slices-inverse-generation/archive/project/experiments/P30_constrained_curriculum/src/mask30.py) · [配置](../slices-inverse-generation/archive/project/experiments/P30_constrained_curriculum/config) · [评价](../slices-inverse-generation/archive/project/experiments/P30_constrained_curriculum/src/analysis30.py) · [依据](../slices-inverse-generation/archive/project/experiments/P30_constrained_curriculum/reports/P30_decoding_novelty_analysis.md) · [报告](../slices-inverse-generation/archive/project/experiments/P30_constrained_curriculum/reports/P30_decision.md)。见原结论

- 24 worker 实测 C0/C2/C3 为 77.24 / 173.89 / 104.24 个合理唯一结构/分钟 。相同 CPU 工位下 C2/C0 为 2.25×。C2/C3 重构服务总和分别 1432.9/1394.5 秒，C2 前缀候选约束耗时 2.56 秒。节点和闭合筛查是轻段，重构服务是主要 CPU 负载；并行后 GPU 生成、读权重、队列 drain 共同决定整段墙钟。54 请求缩放从单 worker 19…  
- C3 相对 C2 的合理率差 +3.67 [+1.67, +6.00] pp，完整流水线时长比 1.74×。按合理唯一/分钟，保留 C2 作为效率优先策略。  
- C0/C2/C3 的合理结构分别为 83/247/258 / 300 ，合理唯一为 83/246/257 / 300 。C2−C0 合理率差 +54.67 [+49.00, +60.33] pp。Seed 42/43/44 的 C2−C0 合理增量为 51, 53, 60 个/100。  
P30-A STOP。P30-B STOP。未启动 714 更新扩展或联合训练。


#### P30 · P30_constrained_decoding P30-A 原始六臂证据

[目录](../slices-inverse-generation/archive/project/experiments/P30_constrained_decoding) · [报告](../slices-inverse-generation/archive/project/experiments/P30_constrained_decoding/README.md)。见原结论

P30-A 原始六臂证据  
主报告在 P30_constrained_curriculum。  
已保存六臂逐批原始 token、所有后处理状态、资源遥测、54 请求计时复跑和首次失败记录。


#### P31 · P31_dpp_dpo P31 最终判定

[目录](../slices-inverse-generation/archive/project/experiments/P31_dpp_dpo) · [代码](../slices-inverse-generation/archive/project/experiments/P31_dpp_dpo/src/test_official31.py) · [配置](../slices-inverse-generation/archive/project/experiments/P31_dpp_dpo/config) · [评价](../slices-inverse-generation/archive/project/experiments/P31_dpp_dpo/src/test_official31.py) · [依据](../slices-inverse-generation/archive/project/experiments/P31_dpp_dpo/reports/P31_preference_data_audit.md) · [报告](../slices-inverse-generation/archive/project/experiments/P31_dpp_dpo/reports/P31_decision.md)。见原结论

9. DPO 的 C0/C2 生成收益未核查。  
7. DPO 相对 MLE 未核查。  
PoolDPP 结构适配 STOP。DPO 数据门 BLOCKED，本阶段 STOP。两项均未放行新增 GPU、多种子训练和联合实验。


#### P32 · P32_mrt_graph_dbs P32｜独立决策

[目录](../slices-inverse-generation/archive/project/experiments/P32_mrt_graph_dbs) · [代码](../slices-inverse-generation/archive/project/experiments/P32_mrt_graph_dbs/src/audit32.py) · [配置](../slices-inverse-generation/archive/project/experiments/P32_mrt_graph_dbs/config) · [评价](../slices-inverse-generation/archive/project/experiments/P32_mrt_graph_dbs/src/audit32.py) · [报告](../slices-inverse-generation/archive/project/experiments/P32_mrt_graph_dbs/reports/P32_decision.md)。见原结论

【由数据推断】M3 在至少一个冻结解码模式未超过同预算 RFT 的合理唯一产出，未通过放行证据。 见全对照区间以及属性与多样性护栏。独立风险机制的论文主张需要跨 Seed 和跨池的可重复生成收益。 公平对照  
MRT STOP。Graph-aware DBS STOP。


#### P33 · P33_exact_speculative_decoding P33｜独立判定

[目录](../slices-inverse-generation/archive/project/experiments/P33_exact_speculative_decoding) · [代码](../slices-inverse-generation/archive/project/experiments/P33_exact_speculative_decoding/src/runner33.py) · [配置](../slices-inverse-generation/archive/project/experiments/P33_exact_speculative_decoding/config) · [评价](../slices-inverse-generation/archive/project/experiments/P33_exact_speculative_decoding/src/audit_artifacts33.py) · [依据](../slices-inverse-generation/archive/project/experiments/P33_exact_speculative_decoding/reports/P33_novelty_analysis.md) · [报告](../slices-inverse-generation/archive/project/experiments/P33_exact_speculative_decoding/reports/P33_decision.md)。见原结论

【已直接核查】批量 verifier 在 314 个真实位置的支持集与普通 C2 一致。最大 GPU 概率 TV 9.09e-07。回滚、首 EOS、数值边界和可枚举完整序列通过。实现复用了原模型权重和 C2 mask。  
算法精确性 PASS。推理工程 CONDITIONAL GO。论文独立核心算法 STOP。


#### P34 · P34_mapelites_grpo P34｜独立裁决

[目录](../slices-inverse-generation/archive/project/experiments/P34_mapelites_grpo) · [代码](../slices-inverse-generation/archive/project/experiments/P34_mapelites_grpo/src/eval_frozen34.py) · [配置](../slices-inverse-generation/archive/project/experiments/P34_mapelites_grpo/config) · [评价](../slices-inverse-generation/archive/project/experiments/P34_mapelites_grpo/src/eval_frozen34.py) · [报告](../slices-inverse-generation/archive/project/experiments/P34_mapelites_grpo/reports/P34_decision.md)。见原结论

【由数据推断】只在收藏格子数、平均结构距离和合理唯一产出共同通过时，才支持跨 Seed 扩展。论文保持 C2 约束机制及其多样性边界，第二核心点尚缺验证。当前未达到独立 GO 的方向不进入组合。  
【由数据推断】两条路线独立判定。单训练 Seed 的三个条件池只确认有限搜索条件。GRPO 候选组有奖励差只提供训练信号，需要在同预算下比较合理唯一结构、几何和属性代理。  
MAP-Elites STOP。GRPO STOP。


#### P35 · P35_factorized_structured_head P35 最终判定

[目录](../slices-inverse-generation/archive/project/experiments/P35_factorized_structured_head) · [代码](../slices-inverse-generation/archive/project/experiments/P35_factorized_structured_head/src/stats35.py) · [配置](../slices-inverse-generation/archive/project/experiments/P35_factorized_structured_head/config) · [评价](../slices-inverse-generation/archive/project/experiments/P35_factorized_structured_head/src/stats35.py) · [依据](../slices-inverse-generation/archive/project/experiments/P35_factorized_structured_head/reports/P35_novelty_audit.md) · [报告](../slices-inverse-generation/archive/project/experiments/P35_factorized_structured_head/reports/P35_decision.md)。STOP

STOP。 语法、序列化、概率路由和因果合同通过。真实冻结主干上，U/V 指针在三个种子均明显弱于普通端点分类，完整结构头也弱于原始头和近等参数平坦头。  
P35 可作为论文中可复用的输出层对照与阴性消融，当前不能当作第二个独立创新点。机器决策 · 设计与门禁 · 逐种子结果 · 相关工作


#### P36 · P36_constrained_decoding_distillation P36 最终判断

[目录](../slices-inverse-generation/archive/project/experiments/P36_constrained_decoding_distillation) · [代码](../slices-inverse-generation/archive/project/experiments/P36_constrained_decoding_distillation/src/sample36.py) · [配置](../slices-inverse-generation/archive/project/experiments/P36_constrained_decoding_distillation/config) · [评价](../slices-inverse-generation/archive/project/experiments/P36_constrained_decoding_distillation/src/eval36.py) · [依据](../slices-inverse-generation/archive/project/experiments/P36_constrained_decoding_distillation/reports/P36_novelty_audit.md) · [报告](../slices-inverse-generation/archive/project/experiments/P36_constrained_decoding_distillation/reports/P36_decision.md)。STOP

5. K4 非法质量相对 K0 的配对变化见上表。该结果不构成对每条学生生成前缀的零违例保证。  
STOP_AFTER_PILOT。 形成能单训练 seed 42，完整 K0–K4 对照。以 96 请求和 24 验证条件组的配对结果判定。Hard KD FAIL，Soft KD FAIL，替代直接 C2 FAIL。  
2. Hard 比 RFT 的合理唯一差为 -6.25 [-16.67, +4.17] pp；对 MLE 和 RFT 的合取门 FAIL。


#### P37 · P37_on_policy_distillation P37 最终判断

[目录](../slices-inverse-generation/archive/project/experiments/P37_on_policy_distillation) · [代码](../slices-inverse-generation/archive/project/experiments/P37_on_policy_distillation/src/train37.py) · [配置](../slices-inverse-generation/archive/project/experiments/P37_on_policy_distillation/config) · [训练相关](../slices-inverse-generation/archive/project/experiments/P37_on_policy_distillation/src/train37.py) · [评价](../slices-inverse-generation/archive/project/experiments/P37_on_policy_distillation/src/eval_cpu37.py) · [依据](../slices-inverse-generation/archive/project/experiments/P37_on_policy_distillation/reports/P37_novelty_audit.md) · [报告](../slices-inverse-generation/archive/project/experiments/P37_on_policy_distillation/reports/P37_decision.md)。STOP

STOP_AFTER_PILOT。 这是 Seed 42 单次 Pilot，在每臂、每种解码 128 请求上作出的放行判断。CPU、同前缀监督和冻结教师合同通过。以等监督 Token、等更新的 K4 对比 K1–K3，并计在线前向和抽样成本。正式三 Seed 资格为 FAIL。三 Seed 正式实验、K5 及 Prefix-only 均未启动。


#### P38 · P38_token_level_diversity_attribution P38 最终判断

[目录](../slices-inverse-generation/archive/project/experiments/P38_token_level_diversity_attribution) · [代码](../slices-inverse-generation/archive/project/experiments/P38_token_level_diversity_attribution/src/core38.py) · [配置](../slices-inverse-generation/archive/project/experiments/P38_token_level_diversity_attribution/config) · [评价](../slices-inverse-generation/archive/project/experiments/P38_token_level_diversity_attribution/src/replay38.py) · [依据](../slices-inverse-generation/archive/project/experiments/P38_token_level_diversity_attribution/reports/P38_novelty_analysis.md) · [报告](../slices-inverse-generation/archive/project/experiments/P38_token_level_diversity_attribution/reports/P38_decision.md)。GO

GO_FOR_P39_PILOT。 冻结的 C2 在历史配对请求中增加合理与唯一结构数量，同时收窄了合理端点间几何分布。真实合法动作干预给出有限条件下的因果对比，不能把整个 C2–C0 多样性差额归给某个 Token 或生成阶段。P39 在本轮未运行。


#### P39 · P39_eos_boundary_branching P39 最终判定

[目录](../slices-inverse-generation/archive/project/experiments/P39_eos_boundary_branching) · [代码](../slices-inverse-generation/archive/project/experiments/P39_eos_boundary_branching/src/core39.py) · [配置](../slices-inverse-generation/archive/project/experiments/P39_eos_boundary_branching/config) · [评价](../slices-inverse-generation/archive/project/experiments/P39_eos_boundary_branching/src/analyze39.py) · [依据](../slices-inverse-generation/archive/project/experiments/P39_eos_boundary_branching/reports/P39_novelty_audit.md) · [报告](../slices-inverse-generation/archive/project/experiments/P39_eos_boundary_branching/reports/P39_decision.md)。STOP

P39 的数据覆盖固定双分支候选。阈值通过才满足自适应概率门控的前提。当前 Confirmatory 路径 未执行；任何训练 Seed 扩展需遵守研究顺序。论文中固定 EBBD 最多作结构约束下的机制及搜索对照；通用算法新颖性及等独立采样收益需独立证据。  
整体几何门失败。等量 B2−B1 的几何点差为 +0.0054，结构池重抽的差值区间为 [-0.0020, +0.0124]。正式三 Seed 阶段和自适应门控均未启动。  
STOP。 本判定只覆盖训练 seed 42 的新前缀独立 Pilot。每臂各 256 条，涉及三个任务，按父请求配对。


#### P40 · P40_condition_hierarchical_generation P40 判定：CONDITIONAL GO（CPU 限定）

[目录](../slices-inverse-generation/archive/project/experiments/P40_condition_hierarchical_generation) · [代码](../slices-inverse-generation/archive/project/experiments/P40_condition_hierarchical_generation/src/core40.py) · [配置](../slices-inverse-generation/archive/project/experiments/P40_condition_hierarchical_generation/config) · [评价](../slices-inverse-generation/archive/project/experiments/P40_condition_hierarchical_generation/src/reports40.py) · [依据](../slices-inverse-generation/archive/project/experiments/P40_condition_hierarchical_generation/reports/P40_hierarchical_generation_survey.md) · [报告](../slices-inverse-generation/archive/project/experiments/P40_condition_hierarchical_generation/reports/P40_decision.md)。见原结论

冻结模型诊断 PASS，组成之外形成能结构增量门 FAIL，粗计划验证预测门 PASS，P41 正式训练及 GPU Pilot 暂停。 如果后续只做一项 CPU 验证，优先测试“全局粗结构计划→局部 SLICES”，重点问自然闭合是否改善；条件 AdaLN 作为待证备选。  
1. 模型用到了形成能。 同 prefix、晶系和真实序列下，近目标相对远目标提高每 Token 似然 .0820 [.0695,.0952] nat（原权重）。真实条件相对批内置换提高 .0541 [.0394,.0699]。归一化权重方向相同。  
2. 原生输入是属性流最前端的线性向量。 条件从首层注意进入普通 Token。原生现有路径未发现数值口径错误。  
5. 组成混杂明显。 C2 的 P0 代理差 +1.2949 [1.1484,1.4319] eV/atom，P1 组成差 +1.4819，P0−P1 为 −.1870 [−.3010,−.0634]，没有通过预设结构门。不能据残差推断改变几何造成反向属性作用。


#### P41 · P41_coarse_to_fine_generation P41 最终判定

[目录](../slices-inverse-generation/archive/project/experiments/P41_coarse_to_fine_generation) · [代码](../slices-inverse-generation/archive/project/experiments/P41_coarse_to_fine_generation/src/test_plan_decode41.py) · [配置](../slices-inverse-generation/archive/project/experiments/P41_coarse_to_fine_generation/config) · [评价](../slices-inverse-generation/archive/project/experiments/P41_coarse_to_fine_generation/src/test_plan_decode41.py) · [依据](../slices-inverse-generation/archive/project/experiments/P41_coarse_to_fine_generation/reports/P41_novelty_audit.md) · [报告](../slices-inverse-generation/archive/project/experiments/P41_coarse_to_fine_generation/reports/P41_decision.md)。STOP

STOP。保留粗结构计划的离线预测结果。冻结生成 Pilot 与 P42 训练均未放行。  
1. 可预测。 仅用形成能和任务提供的晶系，加条件的联合 NLL 可优于晶系基线和全局频率。P8 的联合 Top-1 准确率约 39.1%，预测仍有显著不确定性。


#### P42 · P42_composition_residual_identifiability P42 最终决策

[目录](../slices-inverse-generation/archive/project/experiments/P42_composition_residual_identifiability) · [代码](../slices-inverse-generation/archive/project/experiments/P42_composition_residual_identifiability/src/model42.py) · [配置](../slices-inverse-generation/archive/project/experiments/P42_composition_residual_identifiability/config) · [评价](../slices-inverse-generation/archive/project/experiments/P42_composition_residual_identifiability/src/audit42.py) · [依据](../slices-inverse-generation/archive/project/experiments/P42_composition_residual_identifiability/reports/P42_novelty_audit.md) · [报告](../slices-inverse-generation/archive/project/experiments/P42_composition_residual_identifiability/reports/P42_decision.md)。见原结论

选择 P43-D 数据扩展与标签核查。 对现有数据上的组成残差生成作 STOP 判定。当前只容许扩数据、查计算协议及做留出可辨识性复核。P43-A、P43-B、P43-C 未选，也未设生成备选。  
7. 【由数据推断】现有模型未得到经强对照的稳定结构残差信号。全局两段校正有总体收益，匹配两段控制后没有独立结构增益。几何距离与组内绝对差相关，方向排序未有稳定结论。  
4. 【已直接核查】27 组成的组内形成能极差中位数 .0131 eV/atom，95% CI [.0046,.0208]，最大 .0678。29 对中 14/11/4/0 分别落入四个预定分箱。


#### P43 · P43_structured_sequence_research P43 最终决策｜GO-B

[目录](../slices-inverse-generation/archive/project/experiments/P43_structured_sequence_research) · [代码](../slices-inverse-generation/archive/project/experiments/P43_structured_sequence_research/scripts/predict43.py) · [配置](../slices-inverse-generation/archive/project/experiments/P43_structured_sequence_research/config) · [评价](../slices-inverse-generation/archive/project/experiments/P43_structured_sequence_research/scripts/audit43.py) · [依据](../slices-inverse-generation/archive/project/experiments/P43_structured_sequence_research/reports/P43_literature_and_open_source_audit.md) · [报告](../slices-inverse-generation/archive/project/experiments/P43_structured_sequence_research/reports/P43_decision.md)。见原结论

【已直接核查】2,141/2,141 条回环并对照 P18 解析，另有 B 的 24,668/24,668 条回环。B 输入 3,546,122 个词元，压缩为 1,526,000 个全局事件，减少 56.97%。去噪因果输入打包通过 5,705 条真实结构掩码和 415 边界测试。未训练项目 Transformer，未运行新生成，GPU 使用 0。  
只放行 P44 单训练 Seed Pilot 的设计。主方向为 D3 完整结构事件去噪。第二独立方向暂缺合格证据。


#### P44 · P44_grammar_aware_event_denoising P44 最终判定｜STOP

[目录](../slices-inverse-generation/archive/project/experiments/P44_grammar_aware_event_denoising) · [代码](../slices-inverse-generation/archive/project/experiments/P44_grammar_aware_event_denoising/src/sample44.py) · [配置](../slices-inverse-generation/archive/project/experiments/P44_grammar_aware_event_denoising/config) · [训练相关](../slices-inverse-generation/archive/project/experiments/P44_grammar_aware_event_denoising/src/train44.py) · [评价](../slices-inverse-generation/archive/project/experiments/P44_grammar_aware_event_denoising/src/replay44.py) · [依据](../slices-inverse-generation/archive/project/experiments/P44_grammar_aware_event_denoising/reports/P44_novelty_audit.md) · [报告](../slices-inverse-generation/archive/project/experiments/P44_grammar_aware_event_denoising/reports/P44_decision.md)。见原结论

三个训练臂全部执行完，只有一个训练 Seed。 C2 合理唯一为 M0 103/128, M1 101/128, M2 104/128。恢复 NLL 门为 PASS，统一条件真实前缀的 NLL 门为 FAIL。两个比较中所有保护条件同时通过才可放行。完整的配对区间以预注册标准解释。  
本轮只涉及工程形成能条件任务和冻结代理。失配、失败、两套解码、全部三个模型权重和 optimizer 状态均保留。【已直接核查】没有启动 Seed 43/44、D5 Transformer、DFT 或新的架构。实验无条件和条件两个阶段中，M0 的 B 标签为等数量抽样，未比较完全相同 wall 上的全标签 MLE。结构划分按晶体组，无法声称化学族外推。全套重构及物性代理不能替代 DFT 验证。


#### P45 · P45_advanced_sequence_architecture P45 最终决策｜STOP

[目录](../slices-inverse-generation/archive/project/experiments/P45_advanced_sequence_architecture) · [代码](../slices-inverse-generation/archive/project/experiments/P45_advanced_sequence_architecture/src/sample45.py) · [配置](../slices-inverse-generation/archive/project/experiments/P45_advanced_sequence_architecture/config) · [训练相关](../slices-inverse-generation/archive/project/experiments/P45_advanced_sequence_architecture/src/train45.py) · [评价](../slices-inverse-generation/archive/project/experiments/P45_advanced_sequence_architecture/src/check45.py) · [依据](../slices-inverse-generation/archive/project/experiments/P45_advanced_sequence_architecture/reports/P45_novelty_audit.md) · [报告](../slices-inverse-generation/archive/project/experiments/P45_advanced_sequence_architecture/reports/P45_decision.md)。见原结论

标准 K3 为 STOP。 固定一组训练 Seed 的全部端点完整保存。EA1 已执行，相对标准 K=3 的判定为 STOP。 Mamba Hybrid 和 Latent Generation 只到技术研究与设计，未训练。论文创新仍取决于严格的实际端点收益和独立训练 Seed 的复核，而非开源方法迁移。


#### P46 · P46_mtp_k2_replication P46 最终判定｜INCONCLUSIVE

[目录](../slices-inverse-generation/archive/project/experiments/P46_mtp_k2_replication) · [代码](../slices-inverse-generation/archive/project/experiments/P46_mtp_k2_replication/src/sample46.py) · [配置](../slices-inverse-generation/archive/project/experiments/P46_mtp_k2_replication/config) · [训练相关](../slices-inverse-generation/archive/project/experiments/P46_mtp_k2_replication/src/train46.py) · [评价](../slices-inverse-generation/archive/project/experiments/P46_mtp_k2_replication/src/check46.py) · [依据](../slices-inverse-generation/archive/project/experiments/P46_mtp_k2_replication/reports/P46_novelty_audit.md) · [报告](../slices-inverse-generation/archive/project/experiments/P46_mtp_k2_replication/reports/P46_decision.md)。见原结论

P46 最终判定｜INCONCLUSIVE  
【由数据推断】按预注册判定，算法原创等级为 A。  
无预注册明确 STOP 项。


#### P47 · P47_constraint_aware_mtp P47 最终判定｜STOP

[目录](../slices-inverse-generation/archive/project/experiments/P47_constraint_aware_mtp) · [代码](../slices-inverse-generation/archive/project/experiments/P47_constraint_aware_mtp/src/sample47.py) · [配置](../slices-inverse-generation/archive/project/experiments/P47_constraint_aware_mtp/config) · [训练相关](../slices-inverse-generation/archive/project/experiments/P47_constraint_aware_mtp/src/train47.py) · [评价](../slices-inverse-generation/archive/project/experiments/P47_constraint_aware_mtp/src/check47.py) · [依据](../slices-inverse-generation/archive/project/experiments/P47_constraint_aware_mtp/reports/P47_diversity_novelty_analysis.md) · [报告](../slices-inverse-generation/archive/project/experiments/P47_constraint_aware_mtp/reports/P47_decision.md)。见原结论

三 Seed 43/44/45 预案为 MLE、标准 K2、单 Seed 中最强非约束感知对照与 A6，每臂 C0/C2 500，采用新请求。仅达到预注册门才提请独立确认。若停止，优先归档权重与失败证据，再讨论 Attention–Mamba-2 等独立路线。  
- C0 与标准 MTP 的区间上界低于 +3 pp


#### P48 · P48_mtp_auxiliary_task_optimization P48｜最终判定

[目录](../slices-inverse-generation/archive/project/experiments/P48_mtp_auxiliary_task_optimization) · [代码](../slices-inverse-generation/archive/project/experiments/P48_mtp_auxiliary_task_optimization/src/sample48.py) · [配置](../slices-inverse-generation/archive/project/experiments/P48_mtp_auxiliary_task_optimization/config) · [训练相关](../slices-inverse-generation/archive/project/experiments/P48_mtp_auxiliary_task_optimization/src/train48.py) · [评价](../slices-inverse-generation/archive/project/experiments/P48_mtp_auxiliary_task_optimization/src/evaluate48.py) · [依据](../slices-inverse-generation/archive/project/experiments/P48_mtp_auxiliary_task_optimization/reports/P48_mechanism_and_novelty.md) · [报告](../slices-inverse-generation/archive/project/experiments/P48_mtp_auxiliary_task_optimization/reports/P48_decision.md)。STOP

STOP，未进入新算法的独立 Pilot。 固定权重敏感性和真实梯度诊断已完成。两种机制均未同时满足各自的冻结放行条件。  
开发固定对照 W3。本轮不自动启动多 seed。总占卡 0.27975 GPU·h。  
没有 GP/S 的新增训练、独立生成效应、等计算收益或跨种子结论。P46 的跨 seed 局部 C2 收益和原 INCONCLUSIVE 保持。


#### P49 · P49_sequential_mtp P49｜最终判定 STOP

[目录](../slices-inverse-generation/archive/project/experiments/P49_sequential_mtp) · [代码](../slices-inverse-generation/archive/project/experiments/P49_sequential_mtp/src/sample49.py) · [配置](../slices-inverse-generation/archive/project/experiments/P49_sequential_mtp/config) · [训练相关](../slices-inverse-generation/archive/project/experiments/P49_sequential_mtp/src/train49.py) · [评价](../slices-inverse-generation/archive/project/experiments/P49_sequential_mtp/src/evaluate49.py) · [依据](../slices-inverse-generation/archive/project/experiments/P49_sequential_mtp/reports/P49_novelty_audit.md) · [报告](../slices-inverse-generation/archive/project/experiments/P49_sequential_mtp/reports/P49_decision.md)。STOP

完整 20 问的架构、因果与出发点见架构及因果审计。位置效应见结构分析。M4/M5、C0/C2、形成能与材料产出差见生成，几何和训练外见匹配，成本与等时点见效率。  
STOP 。Seed 42，7 个权重 × 两个 C0/C2 单元 × 每单元 500 条。


#### P50 · P50_mtp_future_supervision_research P50 最终判定 STOP

[目录](../slices-inverse-generation/archive/project/experiments/P50_mtp_future_supervision_research) · [代码](../slices-inverse-generation/archive/project/experiments/P50_mtp_future_supervision_research/src/sample50.py) · [配置](../slices-inverse-generation/archive/project/experiments/P50_mtp_future_supervision_research/config) · [训练相关](../slices-inverse-generation/archive/project/experiments/P50_mtp_future_supervision_research/src/train50.py) · [评价](../slices-inverse-generation/archive/project/experiments/P50_mtp_future_supervision_research/src/evaluate50.py) · [依据](../slices-inverse-generation/archive/project/experiments/P50_mtp_future_supervision_research/reports/P50_novelty_audit.md) · [报告](../slices-inverse-generation/archive/project/experiments/P50_mtp_future_supervision_research/reports/P50_final_decision.md)。见原结论

完成 14,000 条正式请求，覆盖 28 个权重×解码单元。共用 Seed 42、500 条成对请求/单元、50 个请求组。实际持卡 0.895709 GPU·h（含失败冒烟），只使用 compute-2 物理 GPU 0。  
- 第一端点 U 的 H1 top-1 相对标准 K=2 提高 0.70 pp，多角色同时区间 [0.09, 1.30]。同曝光远引用区间含零，等时点远引用提高 1.17 pp，同时区间 [0.16, 2.25]。C0 只较 K=2 提高 2.80 pp，较 W3 提高 0.40 pp；C2 和训练集外唯一率退化，主任务 NLL 护栏失效。已据此停止，加结构目标的 T5 未放行。  
- 验证排序损失 5.212 → 2.250，目标顺位关联 -0.008 → 0.516。真正首现位置的学习信号受到 FP16 并列影响，语料上 94.06% 的真实位置 TOP 首分并列。


#### P51 · P51_mtp_forensic_audit 下一阶段准入

[目录](../slices-inverse-generation/archive/project/experiments/P51_mtp_forensic_audit) · [代码](../slices-inverse-generation/archive/project/experiments/P51_mtp_forensic_audit/src/run51.py) · [评价](../slices-inverse-generation/archive/project/experiments/P51_mtp_forensic_audit/src/figure_qa/validate_figure.py) · [依据](../slices-inverse-generation/archive/project/experiments/P51_mtp_forensic_audit/reports/P51_MuToR_novelty_audit.md) · [报告](../slices-inverse-generation/archive/project/experiments/P51_mtp_forensic_audit/reports/P51_next_research_decision.md)。CONDITIONAL GO

同 Seed、共同初始化、相同 2,000 步排程、batch、优化器、词表、窗口 4096、EOS 和原生头，唯一干预是 V0 目标舍入改为 FP32/V2。用同期 V0 作精度对照，K=2、W3 作强护栏对照；新独立请求清单全臂共享，预算与采样条件预先冻结。U/V/period/远引用用同一种指标及同时区间，报告 H1 和 C0/C2 全请求分母。沿用 P50 的主任务、双解码、新颖性、几何、代理和时间门。若结构预测不能改…


#### P52 · P52_top_fp32_precision P52 最终决定

[目录](../slices-inverse-generation/archive/project/experiments/P52_top_fp32_precision) · [代码](../slices-inverse-generation/archive/project/experiments/P52_top_fp32_precision/src/sample52.py) · [配置](../slices-inverse-generation/archive/project/experiments/P52_top_fp32_precision/config) · [训练相关](../slices-inverse-generation/archive/project/experiments/P52_top_fp32_precision/src/train52.py) · [评价](../slices-inverse-generation/archive/project/experiments/P52_top_fp32_precision/src/evaluate52.py) · [依据](../slices-inverse-generation/archive/project/experiments/P52_top_fp32_precision/reports/P52_diversity_novelty_analysis.md) · [报告](../slices-inverse-generation/archive/project/experiments/P52_top_fp32_precision/reports/P52_decision.md)。见原结论

C · STOP 。预注册首现排序学习门未过。保留生成和分 Seed 证据，关闭当前精度修复路线。  
C2 的代理均值由一个极端 Be4N3 预测显著拉高。其冻结代理为 -13,857.993 eV/atom。保留预注册结果后另做事后敏感性，同步移除 Seed 42 两臂的同一请求时，FP32−FP16 的 C2 MAE 差为 +0.0059 eV/atom。没有稳定的代理误差改善证据。STOP 同时由排序与结构产出门支持。属性报告


#### P53 · P53_periodic_graph_relation_prediction P53 最终判定

[目录](../slices-inverse-generation/archive/project/experiments/P53_periodic_graph_relation_prediction) · [代码](../slices-inverse-generation/archive/project/experiments/P53_periodic_graph_relation_prediction/src/audit53.py) · [配置](../slices-inverse-generation/archive/project/experiments/P53_periodic_graph_relation_prediction/data/protocol.md) · [评价](../slices-inverse-generation/archive/project/experiments/P53_periodic_graph_relation_prediction/src/audit53.py) · [依据](../slices-inverse-generation/archive/project/experiments/P53_periodic_graph_relation_prediction/reports/P53_novelty_audit.md) · [报告](../slices-inverse-generation/archive/project/experiments/P53_periodic_graph_relation_prediction/reports/P53_decision.md)。CONDITIONAL GO

1–8. SLICES 由带元素节点和整数电压边组成，原生构图与规则核对均已执行。真实视图在唯一同图表映射下可保持完整边多重集。节点重编号、边顺序、方向取负、基改变和坐标包裹均通过显式证书及物理回代。任意无证书跨基或超胞图没有全局规范化保证。真实相同完整图的两个早期前缀经常提交了不同边。  
9–13. 逐前缀无损恢复已提交关系。未发现尾部泄漏。将完整余边关系用作监督是合规的。轻量探针证明现有前缀的拓扑超出同组成、晶系与规模等简单特征的预测信息，不代表对新模型或生成的收益。  
17–20. 不放行 GPU。先验证真正共享部分图的视图能否达到同信息配对门，并对联合关系输出和等容量的独立边际做 CPU 证伪。若只能在人工固定对应上得到一致，或联合机制没有增量，关闭当前关系辅助线。标准 K=2 保留。


#### P54 · P54_incremental_periodic_relation P54 最终判定

[目录](../slices-inverse-generation/archive/project/experiments/P54_incremental_periodic_relation) · [代码](../slices-inverse-generation/archive/project/experiments/P54_incremental_periodic_relation/src/report54.py) · [配置](../slices-inverse-generation/archive/project/experiments/P54_incremental_periodic_relation/data/protocol.md) · [评价](../slices-inverse-generation/archive/project/experiments/P54_incremental_periodic_relation/src/report54.py) · [依据](../slices-inverse-generation/archive/project/experiments/P54_incremental_periodic_relation/reports/P54_novelty_audit.md) · [报告](../slices-inverse-generation/archive/project/experiments/P54_incremental_periodic_relation/reports/P54_decision.md) · [复现](../slices-inverse-generation/archive/project/experiments/P54_incremental_periodic_relation/reports/P54_P53_reproduction.md)。STOP

STOP。P55 GPU Pilot 不放行。 旧早期门 FAIL。R2 相对强基线没有通过任何固定位置的预写效应门，当前增量关系监督路线停止。 历史 P53、P46 判定均保留。  
1–3. 四阶段位置、稳定起点和第 8 边逐晶体影响详见 主结果 和 强基线比较。


#### P55 · P55_constraint_triggered_mtp P55 最终决策

[目录](../slices-inverse-generation/archive/project/experiments/P55_constraint_triggered_mtp) · [代码](../slices-inverse-generation/archive/project/experiments/P55_constraint_triggered_mtp/src/report55.py) · [配置](../slices-inverse-generation/archive/project/experiments/P55_constraint_triggered_mtp/data/protocol.md) · [评价](../slices-inverse-generation/archive/project/experiments/P55_constraint_triggered_mtp/src/report55.py) · [报告](../slices-inverse-generation/archive/project/experiments/P55_constraint_triggered_mtp/reports/P55_decision.md)。STOP

STOP。P56 新算法训练未放行。 已测证据没有同时支持三个 Seed 的独立约束交互及特异 H2 转移。关闭当前 CTAP-MTP 路线。 P46 的三 Seed C2 局部增益和冻结 INCONCLUSIVE 保留。  
1–3. 高/低中压力的下一词配对 NLL、真实效果阈值和三个方向见上表及 位置分析。Eos 或端点收益不能替代全体强度对比。


#### P56 · P56_innovation_discovery P56 最终判定

[目录](../slices-inverse-generation/archive/project/experiments/P56_innovation_discovery) · [代码](../slices-inverse-generation/archive/project/experiments/P56_innovation_discovery/src/reports.py) · [配置](../slices-inverse-generation/archive/project/experiments/P56_innovation_discovery/protocol.md) · [评价](../slices-inverse-generation/archive/project/experiments/P56_innovation_discovery/src/reports.py) · [依据](../slices-inverse-generation/archive/project/experiments/P56_innovation_discovery/reports/P56_hybrid_novelty_audit.md) · [报告](../slices-inverse-generation/archive/project/experiments/P56_innovation_discovery/reports/P56_decision.md)。CONDITIONAL GO

1–6. 中位 127/133 Token 适合研究结构建模，现有核心注意力交互占比不足以直接归因加速。留出 21.19% 的真实 U/V 引用超过 128。纯状态模型有召回风险，H5 保留原显式注意力和地址表。普通交替较好复现，但方法重叠直接。已核查成熟的上游实现，目标环境内核未验。 A 定义 · A 实证  
7–12. P20 主要缺同组成硬负例及真实条件覆盖。P56 的局部根构造有明确因果边界，第 8 边只有 3/872 个留出视图，唯一局部映射为 0。固定见证变换可严格验证，强基线以外的学习信息不可推定。 B  
CONDITIONAL GO。先核验 H5 的生产接入，不放行 P57 单 Seed 正式训练。 第一顺位 A5 语法寻址的 SSM 残差记忆。第二顺位 C1 双预算瓶颈调度。两者作用于不同阶段。B 线覆盖不足，归档。现有证据未建立第二核心算法。


#### P57 · P57_grammar_addressed_ssm_memory P57-A 判定 · GO

[目录](../slices-inverse-generation/archive/project/experiments/P57_grammar_addressed_ssm_memory) · [代码](../slices-inverse-generation/archive/project/experiments/P57_grammar_addressed_ssm_memory/src/model_cache.py) · [配置](../slices-inverse-generation/archive/project/experiments/P57_grammar_addressed_ssm_memory/configs) · [评价](../slices-inverse-generation/archive/project/experiments/P57_grammar_addressed_ssm_memory/P57B/src/analyze.py) · [依据](../slices-inverse-generation/archive/project/experiments/P57_grammar_addressed_ssm_memory/reports/P57A_baseline_identity.md) · [报告](../slices-inverse-generation/archive/project/experiments/P57_grammar_addressed_ssm_memory/reports/P57A_decision.md)。见原结论

H20 工程门通过，可以申请 P57-B 单 Seed Pilot。 compute-2 物理 GPU 0，UUID GPU-REDACTED ，4 次累计持卡 107.25 秒，0.029791 GPU·h。  
前两次实跑均通过 CUDA 核和零门，停在整模参考夹具。首次混用了 CPU 地址索引和 CUDA 张量，第二次缺读出函数导入。修复后让 CPU 与 H20 共用同一参考函数，再在原物理卡复核。每次失败和持卡计入封存。 首次日志 · 第二次日志


#### P58 · P58_adaptive_compute_allocation P58 决策

[目录](../slices-inverse-generation/archive/project/experiments/P58_adaptive_compute_allocation) · [代码](../slices-inverse-generation/archive/project/experiments/P58_adaptive_compute_allocation/src/run.py) · [配置](../slices-inverse-generation/archive/project/experiments/P58_adaptive_compute_allocation/manifests) · [评价](../slices-inverse-generation/archive/project/experiments/P58_adaptive_compute_allocation/src/check_split_overlap.py) · [依据](../slices-inverse-generation/archive/project/experiments/P58_adaptive_compute_allocation/reports/P58_novelty_audit.md) · [报告](../slices-inverse-generation/archive/project/experiments/P58_adaptive_compute_allocation/reports/P58_decision.md)。STOP

P58 决策  
缺逐候选 GPU active-time 与真实多动作轨迹属于不可估计，即使较弱的后缀位置代理某一预算点为正也不放行。C0/C2 的历史判定与标准 K=2 的证据范围不重判。 预算政策对比 · 覆盖 · 文献边界  
STOP。历史日志不支持固定实测 GPU 预算的 Prefix 闭环回放，不放行 P59。


#### P59 · P59_flowllm_crystalflow_adaptation P59 最终决定

[目录](../slices-inverse-generation/archive/project/experiments/P59_flowllm_crystalflow_adaptation) · [代码](../slices-inverse-generation/archive/project/experiments/P59_flowllm_crystalflow_adaptation/cpu_tests/test_math.py) · [配置](../slices-inverse-generation/archive/project/experiments/P59_flowllm_crystalflow_adaptation/configs) · [评价](../slices-inverse-generation/archive/project/experiments/P59_flowllm_crystalflow_adaptation/cpu_tests/test_math.py) · [依据](../slices-inverse-generation/archive/project/experiments/P59_flowllm_crystalflow_adaptation/reports/P59_novelty_boundary.md) · [报告](../slices-inverse-generation/archive/project/experiments/P59_flowllm_crystalflow_adaptation/reports/P59_decision.md) · [复现](../slices-inverse-generation/archive/project/experiments/P59_flowllm_crystalflow_adaptation/reports/P59_flowllm_reproduction.md)。STOP

STOP。冻结本轮证据，P60 GPU Pilot 不放行。 已完成真配对与官方最小 CPU 复现。独立决定项为严格配对不足、原子映射常见多解、原生提图中间实证换边、官方接口缺固定 SLICES 周期边，以及相对已有几何精修未得到独立机制证据。0 GPU·h。


#### P60 · P60_structure_aware_discrete_diffusion P60 最终判定

[目录](../slices-inverse-generation/archive/project/experiments/P60_structure_aware_discrete_diffusion) · [代码](../slices-inverse-generation/archive/project/experiments/P60_structure_aware_discrete_diffusion/src/edit60.py) · [配置](../slices-inverse-generation/archive/project/experiments/P60_structure_aware_discrete_diffusion/configs) · [训练相关](../slices-inverse-generation/archive/project/experiments/P60_structure_aware_discrete_diffusion/src/train60.py) · [评价](../slices-inverse-generation/archive/project/experiments/P60_structure_aware_discrete_diffusion/src/analyze60.py) · [依据](../slices-inverse-generation/archive/project/experiments/P60_structure_aware_discrete_diffusion/reports/P60_novelty_audit.md) · [报告](../slices-inverse-generation/archive/project/experiments/P60_structure_aware_discrete_diffusion/reports/P60_decision.md)。STOP

STOP。P61 三 Seed 未放行。 已完成真实单 Seed 端到端训练、4,000 条正式主/诊断生成、同后端结构评价和配对统计。累计 0.104313 GPU·h。弱证据不外推为离散扩散整体结论。


#### P61 · P61C_structure_constrained_joint_denoising STOP · P61-C 科学判定

[目录](../slices-inverse-generation/archive/project/experiments/P61C_structure_constrained_joint_denoising) · [代码](../slices-inverse-generation/archive/project/experiments/P61C_structure_constrained_joint_denoising/src/run61.py) · [配置](../slices-inverse-generation/archive/project/experiments/P61C_structure_constrained_joint_denoising/configs) · [评价](../slices-inverse-generation/archive/project/experiments/P61C_structure_constrained_joint_denoising/src/stats61.py) · [依据](../slices-inverse-generation/archive/project/experiments/P61C_structure_constrained_joint_denoising/reports/P61C_novelty_boundary.md) · [报告](../slices-inverse-generation/archive/project/experiments/P61C_structure_constrained_joint_denoising/reports/P61C_decision.md)。见原结论

【已直接核查】冻结六个对照臂各 500 条，实际每臂生成 480 条，完成重构评分 460 条。第 24 批已生成但尚无整批评分收据，第 25 批未发出。单独列出未计分项，不用未观察值替代结果。共同初始 C2 池完成 500 条，全部在线预算流在中断前已独立结算。main:A0:0465 日志打开后超过 337.4 秒仍未返回，随后终止本轮进程，避免继续持卡空等。冻结的后端样本计时值 90 秒，超时未使该样本及时返回，确切卡点…  
10. 【已直接核查】联合因子只利用这一条边和其余可写槽数的覆盖下界。未实现多边全局补全。开发 A5 仅 1/64 末端覆盖失败，低于 A6 准入门。


#### P62 · P62_serialization_marginal_likelihood P62 · GO

[目录](../slices-inverse-generation/archive/project/experiments/P62_serialization_marginal_likelihood) · [代码](../slices-inverse-generation/archive/project/experiments/P62_serialization_marginal_likelihood/src/train62.py) · [配置](../slices-inverse-generation/archive/project/experiments/P62_serialization_marginal_likelihood/configs) · [训练相关](../slices-inverse-generation/archive/project/experiments/P62_serialization_marginal_likelihood/src/train62.py) · [评价](../slices-inverse-generation/archive/project/experiments/P62_serialization_marginal_likelihood/src/analyze62.py) · [依据](../slices-inverse-generation/archive/project/experiments/P62_serialization_marginal_likelihood/reports/P62_diversity_novelty_analysis.md) · [报告](../slices-inverse-generation/archive/project/experiments/P62_serialization_marginal_likelihood/reports/P62_final_decision.md)。GO

原版 EML 的同数据损失隔离最干净，可优先复验其 C2 收益。先控制近似硬选择与有效梯度视图数，再比较三训练 Seed。B2 在本队列为 393 个，冻结 K2 参考为 405 个，尚无超过 K2 的证据。TLS 对预选 A1 的 GO 成立。它对 BFS 的独立增量区间含零，因此复验应保留 BFS 同图、同预算对照。TLS 对 A1 的 C0 退化使主张限于 C2 部署。B3 使优化权重更均匀，保留为消融。当前不组合两个机…  
GO ，A3 相对 A1 的 C2 训练集外合理唯一差 4.20 pp，95% CI [0.80, 5.00]，族校正区间 [0.20, 5.60]。合理率差 5.60 pp，95% CI [2.80, 8.60]。几何保留比 1.0100。共同请求代理 MAE 差 0.03064 eV/atom，C0 训练集外合理唯一差 -6.80 pp [-7.00, -1.20]。冻结门结果为 实际效应 PASS、区间 PASS、合理率…


#### P63 · P63_eml_multiseed_mechanism_attribution Replication · FAIL

[目录](../slices-inverse-generation/archive/project/experiments/P63_eml_multiseed_mechanism_attribution) · [代码](../slices-inverse-generation/archive/project/experiments/P63_eml_multiseed_mechanism_attribution/src/train63.py) · [配置](../slices-inverse-generation/archive/project/experiments/P63_eml_multiseed_mechanism_attribution/configs) · [训练相关](../slices-inverse-generation/archive/project/experiments/P63_eml_multiseed_mechanism_attribution/src/train63.py) · [评价](../slices-inverse-generation/archive/project/experiments/P63_eml_multiseed_mechanism_attribution/src/analyze63.py) · [依据](../slices-inverse-generation/archive/project/experiments/P63_eml_multiseed_mechanism_attribution/reports/P63_k2_baseline_comparison.md) · [报告](../slices-inverse-generation/archive/project/experiments/P63_eml_multiseed_mechanism_attribution/reports/P63_replication_decision.md)。见原结论

Replication · FAIL  
结果依照训练前封存门槛。FAIL 指预设门无法满足且有反证或护栏破坏，INCONCLUSIVE 指本轮无法确认。未显著差异不构成等价证据。


#### P64 · P64_distribution_preserving_finetuning P64-DPFT · CONDITIONAL GO

[目录](../slices-inverse-generation/archive/project/experiments/P64_distribution_preserving_finetuning) · [代码](../slices-inverse-generation/archive/project/experiments/P64_distribution_preserving_finetuning/src/generate64.py) · [配置](../slices-inverse-generation/archive/project/experiments/P64_distribution_preserving_finetuning/configs) · [评价](../slices-inverse-generation/archive/project/experiments/P64_distribution_preserving_finetuning/src/analyze64.py) · [依据](../slices-inverse-generation/archive/project/experiments/P64_distribution_preserving_finetuning/reports/P64_novelty_boundary.md) · [报告](../slices-inverse-generation/archive/project/experiments/P64_distribution_preserving_finetuning/reports/P64_final_decision.md)。见原结论

3. 同一面板起点与末步的匹配率分别见机制表。C2 的匹配与生成重复独立记录。  
6. 开发固定 KS1000。正式 A5 相对 A3 库外差 -0.33 pp，居中 95% [-1.28, 0.65]。  
1. 在同一诊断请求中观察到结构复现和去重产出的变化，固定前缀 MLE/K2 末步 raw KL 分别 0.5491/0.4786。当前设计未分离数据宽度、学习率和灾难性遗忘。  
当前融合恢复了新颖产出并有代理联合端点的正向信号。三目标评价门不足，后续只允许独立核查评价可靠性和效应。


#### P65 · P65_evaluation_reliability_audit P65 研究决策｜评价证据 INCONCLUSIVE，TLS 优先申请复验

[目录](../slices-inverse-generation/archive/project/experiments/P65_evaluation_reliability_audit) · [代码](../slices-inverse-generation/archive/project/experiments/P65_evaluation_reliability_audit/src/test_resample65.py) · [配置](../slices-inverse-generation/archive/project/experiments/P65_evaluation_reliability_audit/manifests) · [评价](../slices-inverse-generation/archive/project/experiments/P65_evaluation_reliability_audit/src/test_resample65.py) · [依据](../slices-inverse-generation/archive/project/experiments/P65_evaluation_reliability_audit/reports/P65_novelty_recalculation.md) · [报告](../slices-inverse-generation/archive/project/experiments/P65_evaluation_reliability_audit/reports/P65_research_decision.md)。见原结论

【由数据推断】 真实属性条件控制未确认。 P0 确有几何信息与同组成排序信号。外部绝对误差、窗口误判和上游训练及 DFT 任务身份缺口，限制其为代理。P64 历史结果保留，WiSE-FT 不升级为独立算法，Temperature 留作成熟推理对照。第二个算法候选的最小下一步是 TLS 三训练 Seed 独立复验，BFS 为必须项。当前无训练与生成授权。  
3. 【已直接核查】 MP-20 同组成的 1,013 组、2,575 对中，小差值排序有可测信号。 0.10 eV/atom 的对为 0。  
2. 【由数据推断】 不能说主要依赖组成。外部 B1 绝对 MAE 优于 P0 点估计，区间含零，而固定组的相对排序远离随机。


#### P66 · P66_tls_multiseed_replication P66 最终判定 · STOP

[目录](../slices-inverse-generation/archive/project/experiments/P66_tls_multiseed_replication) · [代码](../slices-inverse-generation/archive/project/experiments/P66_tls_multiseed_replication/src/run66.py) · [配置](../slices-inverse-generation/archive/project/experiments/P66_tls_multiseed_replication/configs) · [评价](../slices-inverse-generation/archive/project/experiments/P66_tls_multiseed_replication/src/eval66.py) · [依据](../slices-inverse-generation/archive/project/experiments/P66_tls_multiseed_replication/reports/P66_novelty_results.md) · [报告](../slices-inverse-generation/archive/project/experiments/P66_tls_multiseed_replication/reports/P66_final_decision.md)。见原结论

7. 共同原序+随机视图平均验证 NLL 差 -0.27857。负差为改善，各模型本视图单列。  
4. 相对原序+随机等价增强，C2 严格库外 0.00 pp，95% 请求组区间 [-1.23, 1.24]。该比较属描述性。  
【由数据推断】主比较 TLS 对 BFS。C2 严格训练暴露库外合理唯一差 2.47 pp ，请求组 95% [1.25, 3.65] ，训练 Seed 95% [-4.42, 9.36] 。每 Seed 正式 500 请求。独立性、预测变化、采样结果和原生图证书分开报告。  
3. 主终点 TLS−BFS 2.47 pp，95% 请求组区间 [1.25, 3.65]，冻结综合判定 STOP。


#### P67 · P67_node_reference_aware_serialization P67 STOP

[目录](../slices-inverse-generation/archive/project/experiments/P67_node_reference_aware_serialization) · [代码](../slices-inverse-generation/archive/project/experiments/P67_node_reference_aware_serialization/tests/test_nrls67.py) · [配置](../slices-inverse-generation/archive/project/experiments/P67_node_reference_aware_serialization/configs) · [评价](../slices-inverse-generation/archive/project/experiments/P67_node_reference_aware_serialization/tests/test_nrls67.py) · [依据](../slices-inverse-generation/archive/project/experiments/P67_node_reference_aware_serialization/reports/P67_novelty_boundary.md) · [报告](../slices-inverse-generation/archive/project/experiments/P67_node_reference_aware_serialization/reports/P67_final_decision.md)。见原结论

【已直接核查】平均真实引用距离对简单基线 Degree 的增益为 0.00% （完全相等）。P95 未降，≥128 Token 的比例略增。图语义与 C2 校验通过，真实三维回环存在确定的未匹配和单侧失败。CPU 门已阻止 GPU，实耗 0 GPU·h 。


#### P68 · P68_conditional_transformer_vae P68 STOP

[目录](../slices-inverse-generation/archive/project/experiments/P68_conditional_transformer_vae) · [代码](../slices-inverse-generation/archive/project/experiments/P68_conditional_transformer_vae/src/stats68.py) · [配置](../slices-inverse-generation/archive/project/experiments/P68_conditional_transformer_vae/configs) · [评价](../slices-inverse-generation/archive/project/experiments/P68_conditional_transformer_vae/src/stats68.py) · [依据](../slices-inverse-generation/archive/project/experiments/P68_conditional_transformer_vae/reports/P68_novelty_boundary.md) · [报告](../slices-inverse-generation/archive/project/experiments/P68_conditional_transformer_vae/reports/P68_final_decision.md)。见原结论

单训练 Seed 501。无论某些指标点估计的方向如何，本轮潜变量机制门的 KL 与活跃维均失败。A3 相对 A2 同条件、同组成 覆盖 10 层，每臂 30，主差 0.00009，95% [-0.007, 0.024]。相对 A2 严格库外差 -2.20 pp，中心化 95% [-4.42, 0.18]。


#### P69 · P69_constraint_aware_diverse_decoding P69 STOP

[目录](../slices-inverse-generation/archive/project/experiments/P69_constraint_aware_diverse_decoding) · [代码](../slices-inverse-generation/archive/project/experiments/P69_constraint_aware_diverse_decoding/src/stats69.py) · [配置](../slices-inverse-generation/archive/project/experiments/P69_constraint_aware_diverse_decoding/configs) · [评价](../slices-inverse-generation/archive/project/experiments/P69_constraint_aware_diverse_decoding/src/stats69.py) · [依据](../slices-inverse-generation/archive/project/experiments/P69_constraint_aware_diverse_decoding/reports/P69_related_work.md) · [报告](../slices-inverse-generation/archive/project/experiments/P69_constraint_aware_diverse_decoding/reports/P69_final_decision.md) · [复现](../slices-inverse-generation/archive/project/experiments/P69_constraint_aware_diverse_decoding/reports/P69_algorithm_reproduction.md)。见原结论

在线 CADD 未达到预先冻结的 CPU 覆盖门。已完成真实共同候选池、固定请求和重排序评估。两个 Track 各自保留分母、GPU 费用和结果，后处理效果没有归因于在线约束反馈。  
9. 精确已提交边数对齐可行。相对进度和重排序存在可测偏差，越过已观测前缀不具备证明。  
2. 原温度与 T1.08 的严格库外差为 6.80 pp，95% [4.41, 8.81]。冻结推理参考仍需与这些实测收益和指标取舍并读。


#### P70 · P70_structural_diversity_root_cause P70 最终裁决及 25 项回答

[目录](../slices-inverse-generation/archive/project/experiments/P70_structural_diversity_root_cause) · [代码](../slices-inverse-generation/archive/project/experiments/P70_structural_diversity_root_cause/figures/sample_size.py) · [配置](../slices-inverse-generation/archive/project/experiments/P70_structural_diversity_root_cause/configs) · [评价](../slices-inverse-generation/archive/project/experiments/P70_structural_diversity_root_cause/src/stats70.py) · [依据](../slices-inverse-generation/archive/project/experiments/P70_structural_diversity_root_cause/reports/P70_graph_novelty_analysis.md) · [报告](../slices-inverse-generation/archive/project/experiments/P70_structural_diversity_root_cause/reports/P70_final_decision.md)。见原结论

按任务 H1–H6 的标准，结论归入 H6（INCONCLUSIVE）。整体等量几何差已复现，可以量化 C2 新增端点造成的目录集中，但还无法定位具体生成机制。  
【已直接核查】同一 P30-A 的 300 个配对请求，合理率 83/300 → 247/300（+54.67 pp），去重 83→246。原目录距离 0.451206→0.350773。等量后相对 -22.02%。P16 计数 101/244 单列。  
【由数据推断】当前最强解释是目录成员发生变化：C2 把 C0 未通过的许多请求转成合格端点。共同成功端点的分布很接近，而新增端点彼此更近。结构大小标准化后点差接近零，该条件比较在成功端点中重新取样，无法证实大小、组成、图拓扑或三维坐标的独立因果份额。原冻结距离差的 96.8% 落在加权 RDF 分量，这是数值分解。


#### P71 · P71_composition_topology_geometry_diagnosis 分层根因判定

[目录](../slices-inverse-generation/archive/project/experiments/P71_composition_topology_geometry_diagnosis) · [代码](../slices-inverse-generation/archive/project/experiments/P71_composition_topology_geometry_diagnosis/src/generate71.py) · [配置](../slices-inverse-generation/archive/project/experiments/P71_composition_topology_geometry_diagnosis/configs) · [评价](../slices-inverse-generation/archive/project/experiments/P71_composition_topology_geometry_diagnosis/src/replay71.py) · [依据](../slices-inverse-generation/archive/project/experiments/P71_composition_topology_geometry_diagnosis/reports/P71_novelty_results.md) · [报告](../slices-inverse-generation/archive/project/experiments/P71_composition_topology_geometry_diagnosis/reports/P71_root_cause_decision.md)。INCONCLUSIVE

INCONCLUSIVE。 本轮覆盖门结论适用于组成和同拓扑几何的机制归因。历史整体混合分解独立成立。  
【已直接核查】上述新增结构均相对所观察的 C0 目录作定义。完整 C0 作主对照，同条件同节点是支持更窄的敏感性。两臂总成功数不同，因此不能将经验未见等同于在 C0 生成分布上概率为零。


#### P72 · P72_fixed_budget_topology_coverage 第二核心算法的准入决定

[目录](../slices-inverse-generation/archive/project/experiments/P72_fixed_budget_topology_coverage) · [代码](../slices-inverse-generation/archive/project/experiments/P72_fixed_budget_topology_coverage/src/audit72.py) · [配置](../slices-inverse-generation/archive/project/experiments/P72_fixed_budget_topology_coverage/configs) · [评价](../slices-inverse-generation/archive/project/experiments/P72_fixed_budget_topology_coverage/src/audit72.py) · [依据](../slices-inverse-generation/archive/project/experiments/P72_fixed_budget_topology_coverage/reports/P72_topology_novelty.md) · [报告](../slices-inverse-generation/archive/project/experiments/P72_fixed_budget_topology_coverage/reports/P72_second_innovation_decision.md)。见原结论

H3 适用于精确 E2 覆盖。H4/H6 适用于同组成和同拓扑机制。H5 的 GPU 同步服务部分成立，端到端独立优势未核实。  
P69 E2 使用已有的去完全重复边证书域，与 P72 P71 原始重边域分开。上述结果来自固定候选池选择，不能归到生成模型训练。


#### P73 · P73_c2_failure_mechanism_audit P73 裁决与 25 项回答

[目录](../slices-inverse-generation/archive/project/experiments/P73_c2_failure_mechanism_audit) · [代码](../slices-inverse-generation/archive/project/experiments/P73_c2_failure_mechanism_audit/src/stats73.py) · [配置](../slices-inverse-generation/archive/project/experiments/P73_c2_failure_mechanism_audit/manifests) · [评价](../slices-inverse-generation/archive/project/experiments/P73_c2_failure_mechanism_audit/src/stats73.py) · [报告](../slices-inverse-generation/archive/project/experiments/P73_c2_failure_mechanism_audit/reports/P73_final_decision.md)。STOP

STOP 把通用 FFAD 作为 P74 主线。GO 仅限 CPU 图—重构接口根因研究。 历史中明确有 34 条 C2 合法动作引发的 EOS 不可达路径。精确检查足以给出最小修正。主体失败是下游图—重构接口，其中 145 个通过原生检查的断连商图全部重构失败，不能用同一个 EOS 保留规则解决。  
18. 1,466 条完成序列及有限状态对照零误拒。原生其他图条件一律用见证或 UNKNOWN，域外不保证。  
本轮的两种局部修复证书都未执行生成。按 34 个窗口失败全转化估计的理论上限是 +2.27 pp，实际提升未知。不能将分流后的失败更名当作结构产出收益。


#### P74 · P74_disconnected_graph_reconstruction_audit 第二核心算法尚未确定

[目录](../slices-inverse-generation/archive/project/experiments/P74_disconnected_graph_reconstruction_audit) · [代码](../slices-inverse-generation/archive/project/experiments/P74_disconnected_graph_reconstruction_audit/src/reports74.py) · [配置](../slices-inverse-generation/archive/project/experiments/P74_disconnected_graph_reconstruction_audit/manifests) · [评价](../slices-inverse-generation/archive/project/experiments/P74_disconnected_graph_reconstruction_audit/src/reports74.py) · [依据](../slices-inverse-generation/archive/project/experiments/P74_disconnected_graph_reconstruction_audit/reports/P74_novelty_boundary.md) · [报告](../slices-inverse-generation/archive/project/experiments/P74_disconnected_graph_reconstruction_audit/reports/P74_second_innovation_decision.md)。见原结论

理由是尺寸问题真实且可修，但只能计算组件内部规范坐标族。公共晶胞与组件间相对坐标需要额外信息。P74 给出了确切机制和受控反例，尚无独立对照收益。  
接口修复 GO。带独立几何信息的组件原型 CONDITIONAL GO。由原图唯一恢复完整几何 STOP。


#### P75 · P75_component_aware_reconstruction 第二核心算法裁决

[目录](../slices-inverse-generation/archive/project/experiments/P75_component_aware_reconstruction) · [代码](../slices-inverse-generation/archive/project/experiments/P75_component_aware_reconstruction/src/reports75.py) · [配置](../slices-inverse-generation/archive/project/experiments/P75_component_aware_reconstruction/manifests) · [评价](../slices-inverse-generation/archive/project/experiments/P75_component_aware_reconstruction/src/reports75.py) · [依据](../slices-inverse-generation/archive/project/experiments/P75_component_aware_reconstruction/reports/P75_related_work.md) · [报告](../slices-inverse-generation/archive/project/experiments/P75_component_aware_reconstruction/reports/P75_second_innovation_decision.md)。见原结论

第二核心算法裁决  
145 个图不存在已验证的物理共同晶胞或跨分量真值。接口可正确保存族和判定条件，无法从当前图恢复唯一合并晶体。没有独立算法对照收益。第一算法 C2 原固定请求收益保持，第二核心算法继续未定。  
多分量参数接口 CONDITIONAL GO。EOS 工程补丁 GO。GFN-FF 域保护 GO，三例完整几何仍待解决。P76 纯图几何算法 STOP。


#### P76 · P76R_bsp_evaluation_and_training P76-R 最终研究决定

[目录](../slices-inverse-generation/archive/project/experiments/P76R_bsp_evaluation_and_training) · [代码](../slices-inverse-generation/archive/project/experiments/P76R_bsp_evaluation_and_training/src/predict76r.py) · [配置](../slices-inverse-generation/archive/project/experiments/P76R_bsp_evaluation_and_training/configs) · [评价](../slices-inverse-generation/archive/project/experiments/P76R_bsp_evaluation_and_training/src/stats76r.py) · [报告](../slices-inverse-generation/archive/project/experiments/P76R_bsp_evaluation_and_training/reports/P76R_final_decision.md)。见原结论

选择协议中的情况三。保留同协议独立评价集和结构信号。暂停当前属性生成路线，本轮不继续重复数据审计。BSP 保留为算法假设，当前没有用于升格论文第二核心算法的生成效应证据。  
EVALUATION_BLOCKED — BSP NOT EXPERIMENTALLY TESTED


#### P76 · P76X_bsp_exploratory_pilot P76-X 最终裁决

[目录](../slices-inverse-generation/archive/project/experiments/P76X_bsp_exploratory_pilot) · [代码](../slices-inverse-generation/archive/project/experiments/P76X_bsp_exploratory_pilot/src/trainx.py) · [配置](../slices-inverse-generation/archive/project/experiments/P76X_bsp_exploratory_pilot/configs) · [训练相关](../slices-inverse-generation/archive/project/experiments/P76X_bsp_exploratory_pilot/src/trainx.py) · [评价](../slices-inverse-generation/archive/project/experiments/P76X_bsp_exploratory_pilot/src/reportx.py) · [报告](../slices-inverse-generation/archive/project/experiments/P76X_bsp_exploratory_pilot/reports/P76X_final_decision.md)。INCONCLUSIVE

INCONCLUSIVE。 完成 4 个单 Seed 训练臂、6 个正式生成臂和 4 个等算力臂。总计 0.8488 GPU·h。  
等算力下，两种代理对 BSP 相对 MLE 的点估计方向相反。  
主窗口请求级配对比较，BSP−MLE 的 ALIGNN 联合产出 -5.00 [-8.69, -1.35] pp，P0 -2.33 [-4.78, +0.22] pp。等时下分别为 -0.33 [-4.94, +3.73] pp 和 +4.67 [+1.54, +7.54] pp。


#### P76 · P76_bidirectional_structure_property_mattergpt P76 最终决定

[目录](../slices-inverse-generation/archive/project/experiments/P76_bidirectional_structure_property_mattergpt) · [代码](../slices-inverse-generation/archive/project/experiments/P76_bidirectional_structure_property_mattergpt/src/analyze_alignn.py) · [配置](../slices-inverse-generation/archive/project/experiments/P76_bidirectional_structure_property_mattergpt/configs) · [评价](../slices-inverse-generation/archive/project/experiments/P76_bidirectional_structure_property_mattergpt/src/analyze_alignn.py) · [依据](../slices-inverse-generation/archive/project/experiments/P76_bidirectional_structure_property_mattergpt/reports/P76_related_work_and_adaptation.md) · [报告](../slices-inverse-generation/archive/project/experiments/P76_bidirectional_structure_property_mattergpt/reports/P76_final_decision.md)。STOP

STOP 在独立评价准入。 BSP 小规模 CPU 接口通过，训练、生成和 P77 均未启动。历史 C2 的固定请求效率证据保留。


#### P77 · P77_finetuning_capability_retention P77 最终裁决

[目录](../slices-inverse-generation/archive/project/experiments/P77_finetuning_capability_retention) · [代码](../slices-inverse-generation/archive/project/experiments/P77_finetuning_capability_retention/src/generate77.py) · [配置](../slices-inverse-generation/archive/project/experiments/P77_finetuning_capability_retention/configs) · [评价](../slices-inverse-generation/archive/project/experiments/P77_finetuning_capability_retention/src/analyze77.py) · [报告](../slices-inverse-generation/archive/project/experiments/P77_finetuning_capability_retention/reports/P77_final_decision.md)。CONDITIONAL GO

CONDITIONAL GO，仅复核普通早停。 完成 Step 250、500、1000 四臂各 300 条新配对生成，复用已锁定的 Step 0 和 2000。两张 compute-2 H20 实际持卡合计 0.2948 GPU·h，低于 2 上限。全流程无 MatterGPT 梯度更新。  
BSP 的严格库外率和 ALIGNN 联合率从 Step 250 的 87.33% / 45.33% 到 Step 500 的 87.33% / 52.67%，至 Step 2000 为 61.00% / 37.33%。与同目标冻结对照相比，Step 500 的双代理联合产出有正向信号。两个有竞争力的早期时点对比仍不确定。  
首个严格库外下降且中心化 95% 区间上界低于零的已测步号，MLE 250、K=2 500、BSP 250、Shuffled 250。这给出可见时间区间，更早的真实起点未知。


#### P78 · P78_independent_early_stopping_validation P78 最终裁决

[目录](../slices-inverse-generation/archive/project/experiments/P78_independent_early_stopping_validation) · [代码](../slices-inverse-generation/archive/project/experiments/P78_independent_early_stopping_validation/src/generate78.py) · [配置](../slices-inverse-generation/archive/project/experiments/P78_independent_early_stopping_validation/configs) · [评价](../slices-inverse-generation/archive/project/experiments/P78_independent_early_stopping_validation/src/stats78.py) · [报告](../slices-inverse-generation/archive/project/experiments/P78_independent_early_stopping_validation/reports/P78_final_decision.md)。STOP

开发实际 1700 请求，正式六臂 3000 请求，另有等步机制匹配时另计，实际新测试 3500 请求。合计 0.3651 GPU·h。本轮只使用已存权重。  
新请求相对冻结的 BSP 联合差为 ALIGNN +3.80 [+1.37, +6.17] pp、P0 +4.20 [+2.47, +5.87] pp，严格库外 -5.00 [-6.94, -2.94] pp。相对早停 K=2 为 ALIGNN -3.20 [-6.15, -0.15] pp、P0 +0.60 [-1.04, +2.56] pp。CI 为请求组中心化 95% 区间，原始区间见结果。  
STOP。STOP-BSP。STOP-PCF（当前不放行）。


#### P79 · P79_lora_low_resource_conditional_generation P79 最终决定

[目录](../slices-inverse-generation/archive/project/experiments/P79_lora_low_resource_conditional_generation) · [代码](../slices-inverse-generation/archive/project/experiments/P79_lora_low_resource_conditional_generation/src/train79.py) · [配置](../slices-inverse-generation/archive/project/experiments/P79_lora_low_resource_conditional_generation/configs) · [训练相关](../slices-inverse-generation/archive/project/experiments/P79_lora_low_resource_conditional_generation/src/train79.py) · [评价](../slices-inverse-generation/archive/project/experiments/P79_lora_low_resource_conditional_generation/src/stats79.py) · [报告](../slices-inverse-generation/archive/project/experiments/P79_lora_low_resource_conditional_generation/reports/P79_final_decision.md)。CONDITIONAL GO

CONDITIONAL GO 。同数据性能门通过的适配器为 无。25% 数据 LoRA-K2 的非劣效门未通过。  
A4−B2 的 ALIGNN 联合产出差为 -1.40 pp ，95% CI [-4.31, +1.50]，预设非劣效下界为 −2 pp。A4−A2 为 +1.60 pp ，95% CI [-1.13, +4.27]。本轮联合产出最高的冻结对照为 Frozen T1.08，命中联合率 44.80%。


#### P80 · P80_lora_k2_low_resource_replication P80 复验裁决

[目录](../slices-inverse-generation/archive/project/experiments/P80_lora_k2_low_resource_replication) · [代码](../slices-inverse-generation/archive/project/experiments/P80_lora_k2_low_resource_replication/src/train80.py) · [配置](../slices-inverse-generation/archive/project/experiments/P80_lora_k2_low_resource_replication/configs) · [训练相关](../slices-inverse-generation/archive/project/experiments/P80_lora_k2_low_resource_replication/src/train80.py) · [评价](../slices-inverse-generation/archive/project/experiments/P80_lora_k2_low_resource_replication/src/stats80.py) · [报告](../slices-inverse-generation/archive/project/experiments/P80_lora_k2_low_resource_replication/reports/P80_final_decision.md)。STOP

LoRA25−Full100 的 ALIGNN 联合产出差 -6.13 pp，训练组 95% CI [-10.91, -1.36]，−2 pp 非劣效合同未通过。Full25−Full100 为 -2.00 pp，训练组 95% CI [-12.99, +8.99]。相对强冻结温度基线为 +6.47 pp，训练组 95% CI [+5.89, +7.04]。  
STOP 。LoRA25−Full25 的严格库外合理唯一率为 +4.27 pp，训练组 95% CI [-7.66, +16.19]，正向组数 2/3。同数据 ALIGNN 联合产出差 -4.13 pp，训练组 95% CI [-11.20, +2.93]。


#### P81 · P81_supervised_data_scaling P81 · 通过探索性数据规模门

[目录](../slices-inverse-generation/archive/project/experiments/P81_supervised_data_scaling) · [代码](../slices-inverse-generation/archive/project/experiments/P81_supervised_data_scaling/src/train81.py) · [配置](../slices-inverse-generation/archive/project/experiments/P81_supervised_data_scaling/configs) · [训练相关](../slices-inverse-generation/archive/project/experiments/P81_supervised_data_scaling/src/train81.py) · [评价](../slices-inverse-generation/archive/project/experiments/P81_supervised_data_scaling/src/stats81.py) · [报告](../slices-inverse-generation/archive/project/experiments/P81_supervised_data_scaling/reports/P81_final_decision.md)。见原结论

恢复 24,522 个可用双标签结构并完成四档 MLE/K2。训练、开发生成、主测试和基准在 compute-2 GPU0 上执行。等预算面板在 GPU5，条件响应在 GPU7。总持卡 0.87525 GPU·h。以下差值以百分点给出，95% CI 只反映固定训练模型之间的生成请求差异。  
本次通过的是 D20000 MLE 的规模门。两个模型在主目标附近都产生更多同时满足结构、共同库外和代理命中的候选。K2 的库外护栏未通过。MLE 在等 2M Token 高度受限时反而较弱，数据收益依赖学习预算。两种大数据模型相对 Frozen T1.08 都损失库外合理唯一产出，两目标响应斜率也比各自小数据选中点低。因此本轮支持目标窗口内的产出改善，尚未确认更强的通用条件控制能力。


#### P82 · P82_large_scale_conditional_control_replication P82 · INCONCLUSIVE

[目录](../slices-inverse-generation/archive/project/experiments/P82_large_scale_conditional_control_replication) · [代码](../slices-inverse-generation/archive/project/experiments/P82_large_scale_conditional_control_replication/src/core82.py) · [配置](../slices-inverse-generation/archive/project/experiments/P82_large_scale_conditional_control_replication/configs) · [训练相关](../slices-inverse-generation/archive/project/experiments/P82_large_scale_conditional_control_replication/src/train82.py) · [评价](../slices-inverse-generation/archive/project/experiments/P82_large_scale_conditional_control_replication/src/analysis82.py) · [报告](../slices-inverse-generation/archive/project/experiments/P82_large_scale_conditional_control_replication/reports/P82_final_decision.md)。见原结论

17. 普通早停后的显著库外损失门为 未通过。实际结构差及 95% 区间见上表。  
1. 对 18 pp 的复验看实际效应，三 Seed 大 MLE−小 MLE 为 -8.00, +8.20, -2.40 pp，平均 -0.73 [-21.17, +19.71]。相对 P81 点估计的差异保留。  
九个训练任务与三 Seed 正式主窗口、四目标、条件置换、独立 NLL、同前缀概率诊断和两种预算完成。compute-2 物理 GPU0、6 合计 0.98035 GPU·h。大 MLE 三 Seed 联合产出分别 40.20, 48.40, 39.40%。下一方向为 复核标准 K2 的等预算收益 。  
16. 主窗口联合产出已分为合理、唯一、库外和代理目标命中四部分；组成 Ridge 与 ALIGNN−Ridge 的响应一并报告。代理结构残差不能分离组成、训练和评价器的影响。


#### P83 · P83_k2_equal_budget_independent_validation STOP · P83 K2 等预算独立复核

[目录](../slices-inverse-generation/archive/project/experiments/P83_k2_equal_budget_independent_validation) · [代码](../slices-inverse-generation/archive/project/experiments/P83_k2_equal_budget_independent_validation/src/core83.py) · [配置](../slices-inverse-generation/archive/project/experiments/P83_k2_equal_budget_independent_validation/configs) · [评价](../slices-inverse-generation/archive/project/experiments/P83_k2_equal_budget_independent_validation/src/stats83.py) · [报告](../slices-inverse-generation/archive/project/experiments/P83_k2_equal_budget_independent_validation/reports/P83_final_decision.md)。见原结论

5400 条全新生成请求。主终点 B3 的 K2−MLE 差为 +0.33 pp，训练 Seed 级 95% CI [-28.46, +29.13]。历史三个训练 Seed 原样复用，推断针对全新的生成请求。  
停止以 K2 为第二创新点继续叠加模块。把标准 K2 保留为成熟训练基线。 目前不能把标准 K2 写成第二创新点。P82 的 INCONCLUSIVE 和历史判定保留。形成能结论限于冻结 ALIGNN 与 P0 代理。


#### P85 · P85_transformer_architecture_benchmark P85 · STOP

[目录](../slices-inverse-generation/archive/project/experiments/P85_transformer_architecture_benchmark) · [代码](../slices-inverse-generation/archive/project/experiments/P85_transformer_architecture_benchmark/src/core85.py) · [配置](../slices-inverse-generation/archive/project/experiments/P85_transformer_architecture_benchmark/configs) · [训练相关](../slices-inverse-generation/archive/project/experiments/P85_transformer_architecture_benchmark/src/train85.py) · [评价](../slices-inverse-generation/archive/project/experiments/P85_transformer_architecture_benchmark/src/stats85.py) · [依据](../slices-inverse-generation/archive/project/experiments/P85_transformer_architecture_benchmark/reports/P85_related_work_and_implementation.md) · [报告](../slices-inverse-generation/archive/project/experiments/P85_transformer_architecture_benchmark/reports/P85_final_decision.md)。见原结论

下一步候选 无。四个现有函数保持适配未获得足够的生成准入证据。停止该阶段架构叠加。 本轮未启动后继训练。保留 C2 第一算法候选与标准 MLE、K2 强基线。  
训练 Seed 8501，任务为 −1.00±0.35 eV/atom，主要指标为冻结 ALIGNN 联合产出率。相同 D20000 tape 从 MatterGPT 初始化微调。已核对 6 个正式训练臂，P85 持卡 0.90119 GPU·h。


#### P86 · P86_large_scale_transformer_innovation_search P86 · GO FOR INDEPENDENT REPLICATION

[目录](../slices-inverse-generation/archive/project/experiments/P86_large_scale_transformer_innovation_search) · [代码](../slices-inverse-generation/archive/project/experiments/P86_large_scale_transformer_innovation_search/src/core86.py) · [配置](../slices-inverse-generation/archive/project/experiments/P86_large_scale_transformer_innovation_search/configs) · [训练相关](../slices-inverse-generation/archive/project/experiments/P86_large_scale_transformer_innovation_search/src/train86.py) · [评价](../slices-inverse-generation/archive/project/experiments/P86_large_scale_transformer_innovation_search/src/stats86.py) · [依据](../slices-inverse-generation/archive/project/experiments/P86_large_scale_transformer_innovation_search/reports/P86_literature_catalog.md) · [报告](../slices-inverse-generation/archive/project/experiments/P86_large_scale_transformer_innovation_search/reports/P86_final_decision.md)。见原结论

- C0 提升且同请求 C2 下降 无。C2 交互差上差为正且区间支持 AdaMTP、MTPCurriculumReverse、HyperConnections、DyT、MTPCurriculumForward、FSP、AttnRes、xIELU、HiRes、mHC。合理唯一、共同库外、两个代理及训练集匹配见 生成报告。  
- 相对 K2 选步联合至少 +3 pp 且区间支持 AdaMTP、SATFormer、MTPCurriculumReverse、MegaEMA、VWN、Differential、Engram。这是相同请求和独立开发选步比较。参数匹配、等时与等监督要分别解读。


#### P87 · P87_positive_transformer_candidate_replication P87 · CONDITIONAL GO

[目录](../slices-inverse-generation/archive/project/experiments/P87_positive_transformer_candidate_replication) · [代码](../slices-inverse-generation/archive/project/experiments/P87_positive_transformer_candidate_replication/src/train87_impl.py) · [配置](../slices-inverse-generation/archive/project/experiments/P87_positive_transformer_candidate_replication/configs) · [训练相关](../slices-inverse-generation/archive/project/experiments/P87_positive_transformer_candidate_replication/src/train87_impl.py) · [评价](../slices-inverse-generation/archive/project/experiments/P87_positive_transformer_candidate_replication/src/eval87.py) · [报告](../slices-inverse-generation/archive/project/experiments/P87_positive_transformer_candidate_replication/reports/P87_final_decision.md)。见原结论

- SATFormer 稳定收益、同权重关门与匹配均值静态干预分别由实际准入与机制报告提供。旧 P86/ResFormer 只作背景。  
2. AdaMTP 对 K2 -0.87 [-1.90, +0.17] pp。强基线护栏 False。  
- AdaMTP 的 P86 +10 pp 复验见主比较，K2 与 P0 证据和冷、摊销、实付三种成本分开。等更新时钟只比较更新过程。  
5. SATFormer 的独立生成复验 +0.13 [-12.29, +12.56] pp，STOP。


#### P88 · P88_adamtp_structure_aware_mechanism P88 · GO

[目录](../slices-inverse-generation/archive/project/experiments/P88_adamtp_structure_aware_mechanism) · [代码](../slices-inverse-generation/archive/project/experiments/P88_adamtp_structure_aware_mechanism/src/train88.py) · [配置](../slices-inverse-generation/archive/project/experiments/P88_adamtp_structure_aware_mechanism/configs) · [训练相关](../slices-inverse-generation/archive/project/experiments/P88_adamtp_structure_aware_mechanism/src/train88.py) · [评价](../slices-inverse-generation/archive/project/experiments/P88_adamtp_structure_aware_mechanism/src/evaluate88.py) · [报告](../slices-inverse-generation/archive/project/experiments/P88_adamtp_structure_aware_mechanism/reports/P88_final_decision.md)。见原结论

1. P87 V/周期的历史保留率按原锚点口径复现。按实际辅助目标对齐后的频率在机制表另列。  
11. 上面两个对照的 P0 差分别为 +0.00 [-2.33, +2.34] 和 +0.33 [-2.21, +2.79] pp。  
2. 不同角色熵的分布、合法支持以及计数均可追溯。单一绝对熵排序不足以解释按相邻差切组。


#### P89 · P89_fixedcoverage_multiseed_validation P89 · STOP

[目录](../slices-inverse-generation/archive/project/experiments/P89_fixedcoverage_multiseed_validation) · [代码](../slices-inverse-generation/archive/project/experiments/P89_fixedcoverage_multiseed_validation/src/models_readout.py) · [配置](../slices-inverse-generation/archive/project/experiments/P89_fixedcoverage_multiseed_validation/manifests) · [评价](../slices-inverse-generation/archive/project/experiments/P89_fixedcoverage_multiseed_validation/src/audit89.py) · [依据](../slices-inverse-generation/archive/project/experiments/P89_fixedcoverage_multiseed_validation/reports/P89_reference_uncertainty.md) · [报告](../slices-inverse-generation/archive/project/experiments/P89_fixedcoverage_multiseed_validation/reports/P89_final_decision.md)。见原结论

P89 · STOP  
实际持卡 1.97385 GPU·h。三个训练 Seed 每格 500。区间分别反映已训练权重下的请求噪声和跨训练 Seed 波动。每轮重抽在同一个请求批内配对并重算去重。重中心将抽样统计量的中心移到正式点估计，其原始百分位另存。


#### P90 · P90_beyond_mtp_transformer_component_search P90 第一阶段 · PILOT STOP

[目录](../slices-inverse-generation/archive/project/experiments/P90_beyond_mtp_transformer_component_search) · [代码](../slices-inverse-generation/archive/project/experiments/P90_beyond_mtp_transformer_component_search/src/models90.py) · [配置](../slices-inverse-generation/archive/project/experiments/P90_beyond_mtp_transformer_component_search/configs) · [训练相关](../slices-inverse-generation/archive/project/experiments/P90_beyond_mtp_transformer_component_search/src/train90.py) · [评价](../slices-inverse-generation/archive/project/experiments/P90_beyond_mtp_transformer_component_search/src/check90.py) · [依据](../slices-inverse-generation/archive/project/experiments/P90_beyond_mtp_transformer_component_search/reports/P90_literature_catalog.md) · [报告](../slices-inverse-generation/archive/project/experiments/P90_beyond_mtp_transformer_component_search/reports/P90_final_decision.md)。见原结论

- 原始模型现代工程项是因果 SDPA、增量 KV 和 Pre-LN。两独立 8 层流仍用传统有偏置多头、GELU 和学习式绝对位置。输入输出矩阵不绑定。参数、激活和来源见架构审计。  
共 52 篇在窗口内核实正文，训练 19 个组件及 MLE/K2 两对照。正式 C2 6,900 个逻辑请求和 6,900 个实际请求。Seed 9001，持卡 2.73053 GPU·h 。所有结论限于当前快照与形成能代理。FIRE 的正式 ALIGNN 为 55.33%，相对 MLE +2.33 [-1.17, +5.83] pp，相对 K2 +1.33 [-2.45, +4.88] pp。


#### P91 · P91_moe_attention_architecture_research P91 第一阶段 · PILOT STOP

[目录](../slices-inverse-generation/archive/project/experiments/P91_moe_attention_architecture_research) · [代码](../slices-inverse-generation/archive/project/experiments/P91_moe_attention_architecture_research/src/models91.py) · [配置](../slices-inverse-generation/archive/project/experiments/P91_moe_attention_architecture_research/configs) · [训练相关](../slices-inverse-generation/archive/project/experiments/P91_moe_attention_architecture_research/src/train91.py) · [评价](../slices-inverse-generation/archive/project/experiments/P91_moe_attention_architecture_research/src/check91.py) · [依据](../slices-inverse-generation/archive/project/experiments/P91_moe_attention_architecture_research/reports/P91_moe_literature_and_implementation.md) · [报告](../slices-inverse-generation/archive/project/experiments/P91_moe_attention_architecture_research/reports/P91_final_decision.md)。见原结论

- 原始模型现代工程项是因果 SDPA、增量 KV 和 Pre-LN。两独立 8 层流仍用传统有偏置多头、GELU 和学习式绝对位置。输入输出矩阵不绑定。参数、激活和来源见架构审计。  
共 16 篇在窗口内核实正文，训练 7 个组件及 MLE/K2 两对照。正式 C2 3,300 个逻辑请求和 3,300 个实际请求。Seed 9101，持卡 1.21194 GPU·h 。所有结论限于当前快照与形成能代理。TalkPostLate 的正式 ALIGNN 为 49.00%，相对 MLE +2.33 [-0.92, +5.08] pp，相对 K2 -7.67 [-11.80, -3.47] pp。


#### P92 · P92_structured_transformer_architecture P92 · PILOT STOP

[目录](../slices-inverse-generation/archive/project/experiments/P92_structured_transformer_architecture) · [代码](../slices-inverse-generation/archive/project/experiments/P92_structured_transformer_architecture/src/models92.py) · [配置](../slices-inverse-generation/archive/project/experiments/P92_structured_transformer_architecture/configs) · [训练相关](../slices-inverse-generation/archive/project/experiments/P92_structured_transformer_architecture/src/train92.py) · [评价](../slices-inverse-generation/archive/project/experiments/P92_structured_transformer_architecture/src/check92.py) · [依据](../slices-inverse-generation/archive/project/experiments/P92_structured_transformer_architecture/reports/P92_literature_catalog.md) · [报告](../slices-inverse-generation/archive/project/experiments/P92_structured_transformer_architecture/reports/P92_final_decision.md)。见原结论

P92 · PILOT STOP  
实际持卡 0.56295 GPU·h。单训练 Seed 9201，正式每臂 300。按 Seed 的独立复验未执行。代理区间不支持 DFT 结论。


#### P93 · P93_pra_k2_synergy_validation P93 · CONDITIONAL GO

[目录](../slices-inverse-generation/archive/project/experiments/P93_pra_k2_synergy_validation) · [代码](../slices-inverse-generation/archive/project/experiments/P93_pra_k2_synergy_validation/src/train93.py) · [配置](../slices-inverse-generation/archive/project/experiments/P93_pra_k2_synergy_validation/configs) · [训练相关](../slices-inverse-generation/archive/project/experiments/P93_pra_k2_synergy_validation/src/train93.py) · [评价](../slices-inverse-generation/archive/project/experiments/P93_pra_k2_synergy_validation/src/report93.py) · [依据](../slices-inverse-generation/archive/project/experiments/P93_pra_k2_synergy_validation/reports/P93_long_range_reference_analysis.md) · [报告](../slices-inverse-generation/archive/project/experiments/P93_pra_k2_synergy_validation/reports/P93_final_decision.md)。见原结论

PRA×K2 的统计协同门禁通过为 False。完整时钟对照 +9.67 pp，Seed 95% [+5.87, +13.46]。总持卡 1.464980 GPU·h。三 Seed 足以完成规定复验，区间仍可能宽。代理结果不支持 DFT 或材料稳定性结论。


#### P94 · P94_pra_structure_property_attribution P94 最终裁决 · STOP

[目录](../slices-inverse-generation/archive/project/experiments/P94_pra_structure_property_attribution) · [代码](../slices-inverse-generation/archive/project/experiments/P94_pra_structure_property_attribution/src/analysis94.py) · [配置](../slices-inverse-generation/archive/project/experiments/P94_pra_structure_property_attribution/manifests) · [评价](../slices-inverse-generation/archive/project/experiments/P94_pra_structure_property_attribution/src/analysis94.py) · [报告](../slices-inverse-generation/archive/project/experiments/P94_pra_structure_property_attribution/reports/P94_final_decision.md)。见原结论

【已直接核查】PRA 可复验的收益出现在原生图通过后的最终 CIF 和合理唯一结构产出。PRA 的 ALIGNN 联合收益主要由库外结构数带动。K2 加入 PRA 后对两个代理的固定窗口增益跨 Seed 不稳，现有条件置换不识别自由生成的多目标控制。指针作用有局部反事实证据，尚无法连接到可独立改善联合产出的机制。P94 全程 CPU， 0 GPU·h 。  
2. 【已直接核查】≥9 个 CIF 原子贡献两路净增的 +55/+42，≤4 与 5–8 的细分见结构分层。基线本来偏大结构。  
6. 【已直接核查】裸指针 Top-1 随候选组增大下降，均匀基准也下降。候选数对最终质量的独立作用当前无法识别。


#### P95 · P95_reconstruction_property_bottleneck_attribution P95 最终裁决 · GO 仅限后端工程建议

[目录](../slices-inverse-generation/archive/project/experiments/P95_reconstruction_property_bottleneck_attribution) · [代码](../slices-inverse-generation/archive/project/experiments/P95_reconstruction_property_bottleneck_attribution/src/analyse95.py) · [配置](../slices-inverse-generation/archive/project/experiments/P95_reconstruction_property_bottleneck_attribution/manifests) · [评价](../slices-inverse-generation/archive/project/experiments/P95_reconstruction_property_bottleneck_attribution/src/analyse95.py) · [报告](../slices-inverse-generation/archive/project/experiments/P95_reconstruction_property_bottleneck_attribution/reports/P95_final_decision.md)。INCONCLUSIVE

7. 【由数据推断】固定后端观察增量精确为 +54/+45。模型改变了序列分布，其他后端下的独立模型收益无法识别。  
10. 【由数据推断】结构净增多数来自 ≥9 位点，基线也偏大。节点规模的因果差异未隔离。  
【已直接核查】同一后端上，PRA 减少了进入重构的断连图，这一项解释两组 CIF 净增中的 49/54 和 22/45。同输入 CPU 回放和维度证书均复现 P74 路径。是否改善真实形成能为 INCONCLUSIVE / REAL_PROPERTY_CONTROL_UNRESOLVED 。PRA 仍作为消融，第二算法创新未确立，P96 仅有一个后端工程候选。0 GPU·h。  
16. 【当前无法识别】P76R 精确率与 P93 两代理差异说明不确定，不能转移误差率到新端点。


#### P96 · P96_component_aware_backend_repair P96 最终裁决

[目录](../slices-inverse-generation/archive/project/experiments/P96_component_aware_backend_repair) · [代码](../slices-inverse-generation/archive/project/experiments/P96_component_aware_backend_repair/src/run_matrix96.py) · [配置](../slices-inverse-generation/archive/project/experiments/P96_component_aware_backend_repair/manifests) · [评价](../slices-inverse-generation/archive/project/experiments/P96_component_aware_backend_repair/src/check_optional96.py) · [报告](../slices-inverse-generation/archive/project/experiments/P96_component_aware_backend_repair/reports/P96_final_decision.md)。见原结论

2. 【已直接核查】通过分量森林、环空间与去根入射构造完整方程。相容 RHS 由新的约束计算。  
4. 【已直接核查】199/199。在当前观测下，相对几何全部欠定。  
【已直接核查】图方程修复、断连参数族、旧正常端点、数值守卫、48 例回放和 8,100 个历史请求全量身份评估已完成。P96 可用于新实验的 CPU 重构，连通精修必须用外部进程时限。两处历史挂起保留为 TIMEOUT，修复后时限在正常和挂起控制均复核。  
12. 【已直接核查】16 个参数族和 8 个显式缺格基数值失败，均复现。


#### P97 · P97_multitarget_pra_k2_validation P97 最终研究裁决

[目录](../slices-inverse-generation/archive/project/experiments/P97_multitarget_pra_k2_validation) · [代码](../slices-inverse-generation/archive/project/experiments/P97_multitarget_pra_k2_validation/src/generate97.py) · [配置](../slices-inverse-generation/archive/project/experiments/P97_multitarget_pra_k2_validation/manifests) · [评价](../slices-inverse-generation/archive/project/experiments/P97_multitarget_pra_k2_validation/src/admission_reports97.py) · [报告](../slices-inverse-generation/archive/project/experiments/P97_multitarget_pra_k2_validation/reports/P97_final_decision.md)。STOP

1. 12 个冻结权重在 CPU 严格载入并通过不同原尺度标量的同前缀 logits 检查。  
STOP 。本轮缺乏足够的跨目标属性联合收益。结构产生能力按单独对照保留为消融证据。


#### P98 · P98_pra_algorithmic_novelty_audit P98 最终裁决

[目录](../slices-inverse-generation/archive/project/experiments/P98_pra_algorithmic_novelty_audit) · [代码](../slices-inverse-generation/archive/project/experiments/P98_pra_algorithmic_novelty_audit/src/audit98.py) · [配置](../slices-inverse-generation/archive/project/experiments/P98_pra_algorithmic_novelty_audit/manifests) · [评价](../slices-inverse-generation/archive/project/experiments/P98_pra_algorithmic_novelty_audit/src/audit98.py) · [依据](../slices-inverse-generation/archive/project/experiments/P98_pra_algorithmic_novelty_audit/reports/P98_pointer_related_work.md) · [报告](../slices-inverse-generation/archive/project/experiments/P98_pra_algorithmic_novelty_audit/reports/P98_final_decision.md)。CONDITIONAL GO

表一 算法机制。表二 近邻机制对照。表三 三 Seed 结构。表四 指针端点。表五 计算效率。  
CONDITIONAL GO，将 PRA 保留为 L2 的 SLICES 结构化任务适配。现阶段第二核心算法创新不放行，PRA-K2 保留为组合消融。 P93/P96 的收益出现在固定 C2、结构评价合同和形成能目标的比较中。四目标证据对 K2 的增量较小，P97 的单位推理时间产出更低。


#### P99 · P99_legal_endpoint_probability_calibration P99 最终裁决

[目录](../slices-inverse-generation/archive/project/experiments/P99_legal_endpoint_probability_calibration) · [代码](../slices-inverse-generation/archive/project/experiments/P99_legal_endpoint_probability_calibration/src/audit99.py) · [配置](../slices-inverse-generation/archive/project/experiments/P99_legal_endpoint_probability_calibration/manifests) · [评价](../slices-inverse-generation/archive/project/experiments/P99_legal_endpoint_probability_calibration/src/audit99.py) · [依据](../slices-inverse-generation/archive/project/experiments/P99_legal_endpoint_probability_calibration/reports/P99_algorithmic_novelty_assessment.md) · [报告](../slices-inverse-generation/archive/project/experiments/P99_legal_endpoint_probability_calibration/reports/P99_final_decision.md)。见原结论

数据准入 LEVEL C，BLOCKED_INSUFFICIENT_HISTORICAL_LOGITS。停止推进当前固定质量混合进入 P100 自由生成。 compute-2 CPU 核验了同权重的 Gate、裸指针完整分布、C2 支持、节点身份及词表真值概率。原词表完整候选分布和完整融合 logits 缺失。条件质量和裸头可以复算，固定质量混合的候选排序与 α 未执行。  
2. Pointer Scores。 原始 QK 点积与 Q/K 张量未持久化；PRA 保存完整裸指针概率。log 概率仅确定分数的相对差，不能恢复原始数值。


#### P100 · P100_node_identity_reference_query P100 最终裁决

[目录](../slices-inverse-generation/archive/project/experiments/P100_node_identity_reference_query) · [代码](../slices-inverse-generation/archive/project/experiments/P100_node_identity_reference_query/src/train100.py) · [配置](../slices-inverse-generation/archive/project/experiments/P100_node_identity_reference_query/manifests) · [训练相关](../slices-inverse-generation/archive/project/experiments/P100_node_identity_reference_query/src/train100.py) · [评价](../slices-inverse-generation/archive/project/experiments/P100_node_identity_reference_query/src/evaluate100.py) · [依据](../slices-inverse-generation/archive/project/experiments/P100_node_identity_reference_query/reports/P100_algorithmic_novelty_assessment.md) · [报告](../slices-inverse-generation/archive/project/experiments/P100_node_identity_reference_query/reports/P100_final_decision.md)。GO

GO，限 NIAM 节点身份预测机制。 在三份冻结 PRA-MLE 主干和 200 个独立测试结构上，NIAM 相比 B0 的裸指针 Top‑1 改善 +0.5465 pp ，Seed 95% CI [+0.4612,+0.6318] 。相对同参数控制为 +0.2140 pp ，区间 [+0.1133,+0.3148] 。节点 NLL 相对同参数对照降低 0.0030 nats ，三个 Seed 同向。原 Gate 读出的 T…  
7. 旧隐藏态有足够信息吗？ 同一隐藏态上 B0 由 30.33% 提到 57.41% Top‑1，表明可提取大量身份信息。仍有检索误差，不能由当前数据区分表示上限与读出上限。


#### P101 · P101_niam_free_generation_validation P101 最终裁决

[目录](../slices-inverse-generation/archive/project/experiments/P101_niam_free_generation_validation) · [代码](../slices-inverse-generation/archive/project/experiments/P101_niam_free_generation_validation/src/generate101.py) · [配置](../slices-inverse-generation/archive/project/experiments/P101_niam_free_generation_validation/manifests) · [评价](../slices-inverse-generation/archive/project/experiments/P101_niam_free_generation_validation/src/evaluate101.py) · [依据](../slices-inverse-generation/archive/project/experiments/P101_niam_free_generation_validation/reports/P101_algorithmic_novelty_assessment.md) · [报告](../slices-inverse-generation/archive/project/experiments/P101_niam_free_generation_validation/reports/P101_final_decision.md)。STOP

STOP 。自由生成未显示同时超过 B0 与同参数对照的可重复收益，独立教师前缀中的裸指针收益不足以支持第二创新点。


#### P102 · P102_periodic_graph_identifiability_transformer P102 最终裁决

[目录](../slices-inverse-generation/archive/project/experiments/P102_periodic_graph_identifiability_transformer) · [代码](../slices-inverse-generation/archive/project/experiments/P102_periodic_graph_identifiability_transformer/src/predictive_baselines.py) · [配置](../slices-inverse-generation/archive/project/experiments/P102_periodic_graph_identifiability_transformer/manifests) · [评价](../slices-inverse-generation/archive/project/experiments/P102_periodic_graph_identifiability_transformer/src/report102.py) · [依据](../slices-inverse-generation/archive/project/experiments/P102_periodic_graph_identifiability_transformer/reports/P102_literature_review.md) · [报告](../slices-inverse-generation/archive/project/experiments/P102_periodic_graph_identifiability_transformer/reports/P102_final_decision.md)。STOP

199/199 个案例的弧方程满秩。其相对平移分别有 3、6、9 个自由度，对应 191、7、1 个族。物理观测合同下均未测共同晶胞、跨分量位置或多原子分量内部度量。真实几何可识别性没有可靠双类标签。冻结 P96 后端成功作为单独终点，加入整数周期子群特征后，原生接受子队列的 Logistic AUROC 在 P93 从 0.9781 到 0.9844、P101 从 0.9917 到 0.9923。两队列的总体 AUROC 均…  
15. CST。 精确拓扑状态工程可行。当前没有独立几何标签和额外生成收益证据，不能证明使用 Transformer 比直接计算状态有优势。  
STOP。当前裸 SLICES 与冻结档案支持精确拓扑诊断，但不足以支持独立的几何可识别性 Transformer。P103 准入候选为 0。


#### P103 · P103_equivalence_rollout_transformer P103 最终裁决 · STOP

[目录](../slices-inverse-generation/archive/project/experiments/P103_equivalence_rollout_transformer) · [代码](../slices-inverse-generation/archive/project/experiments/P103_equivalence_rollout_transformer/src/checkpoint_provenance.py) · [配置](../slices-inverse-generation/archive/project/experiments/P103_equivalence_rollout_transformer/manifests) · [评价](../slices-inverse-generation/archive/project/experiments/P103_equivalence_rollout_transformer/src/checkpoint_provenance.py) · [依据](../slices-inverse-generation/archive/project/experiments/P103_equivalence_rollout_transformer/reports/P103_literature_review.md) · [报告](../slices-inverse-generation/archive/project/experiments/P103_equivalence_rollout_transformer/reports/P103_final_decision.md)。见原结论

没有候选通过 P104 准入。 同一结构的合法 SLICES 序列化确实会改变冻结模型的教师强制似然。历史训练中降低这种差异没有带来可靠的自由生成收益。13,500 条自由生成记录也不足以识别合法动作出错后如何传播。P103 使用 0 GPU·h ，没有新模型前向、训练、模型生成、CIF 重构或性质评价。


#### P104 · P104_equivalence_aware_transformer_pilot P104 最终裁决 · STOP

[目录](../slices-inverse-generation/archive/project/experiments/P104_equivalence_aware_transformer_pilot) · [代码](../slices-inverse-generation/archive/project/experiments/P104_equivalence_aware_transformer_pilot/src/generate104.py) · [配置](../slices-inverse-generation/archive/project/experiments/P104_equivalence_aware_transformer_pilot/manifests) · [评价](../slices-inverse-generation/archive/project/experiments/P104_equivalence_aware_transformer_pilot/src/evaluation.py) · [依据](../slices-inverse-generation/archive/project/experiments/P104_equivalence_aware_transformer_pilot/reports/P104_baseline_sensitivity_recheck.md) · [报告](../slices-inverse-generation/archive/project/experiments/P104_equivalence_aware_transformer_pilot/reports/P104_final_decision.md)。见原结论

2. 历史 6,904/6,904 通过归档周期图证书，其中 25 条符合本轮的更窄变换。  
REVA 改善了重排序表示，但合理唯一率的三 Seed 均差为负。 收口本次 REVA，并归档同结构重排序的似然收益与相应结构端点。P105 不放行，保留同等算力的冻结 C2、MLE、K2 和 P96 作为其它研究的对照。


#### P105 · P105_equivalence_class_marginal_likelihood P105 最终裁决 · STOP

[目录](../slices-inverse-generation/archive/project/experiments/P105_equivalence_class_marginal_likelihood) · [代码](../slices-inverse-generation/archive/project/experiments/P105_equivalence_class_marginal_likelihood/src/common105.py) · [配置](../slices-inverse-generation/archive/project/experiments/P105_equivalence_class_marginal_likelihood/manifests) · [依据](../slices-inverse-generation/archive/project/experiments/P105_equivalence_class_marginal_likelihood/reports/P105_ecml_related_work.md) · [报告](../slices-inverse-generation/archive/project/experiments/P105_equivalence_class_marginal_likelihood/reports/P105_final_decision.md)。见原结论

1. 固定首 EOS、有界词表/长度和相同条件下，以严格 E2 电压图等价映射的全部合法序列原像定义。E1 把晶胞图表固定。  
8. 有限和随添加合格项上升，未知覆盖会混入结构排序，平分 K 不校正完整类质量，结构组应等权并限制对照同 K。  
固定两视图平均 log mass 差 -0.94764 nats，三个训练 Seed 的 95% CI [-1.36538, -0.52991]。三 Seed 原序仍占主导。算术质量差对少量结构高度敏感，Seed 区间跨零。档案恢复与数值计算在 compute-2 CPU 完成，GPU 0。  
13. 已知两视图可算而无需 IS。大域合成 K=64 均匀平均 ESS≈63.28，仍漏主模式约 98.85%，实用全类方差不能认证。


#### P106 · P106_second_innovation_large_scale_search P106 · STOP

[目录](../slices-inverse-generation/archive/project/experiments/P106_second_innovation_large_scale_search) · [代码](../slices-inverse-generation/archive/project/experiments/P106_second_innovation_large_scale_search/src/build_literature.py) · [配置](../slices-inverse-generation/archive/project/experiments/P106_second_innovation_large_scale_search/manifests) · [依据](../slices-inverse-generation/archive/project/experiments/P106_second_innovation_large_scale_search/reports/P106_literature_review.md) · [报告](../slices-inverse-generation/archive/project/experiments/P106_second_innovation_large_scale_search/reports/P106_final_decision.md)。见原结论

2. 瓶颈优先级 和 生成漏斗。  
7. K2 解决了什么？ 为现有训练提供平行未来两步辅助监督和匹配后的强基线，独立等预算终点优越性未确认。  
本轮没有可放行的第二个独立算法。 历史发现支持三个值得写清的问题：属性控制和评估无法充分区分、合法周期图到唯一几何存在信息缺口，以及现有解码批次浪费了可定位的一部分工作。第一项缺可靠真实条件监督，第二项有不可辨识性，第三项有明确工程入口但已有强先例。综合评分最高并不能改变硬门；本轮未安排新的 GPU 试验。


#### P107 · P107_c2_aware_active_row_scheduling P107 最终裁决

[目录](../slices-inverse-generation/archive/project/experiments/P107_c2_aware_active_row_scheduling) · [代码](../slices-inverse-generation/archive/project/experiments/P107_c2_aware_active_row_scheduling/src/continuous_batching.py) · [配置](../slices-inverse-generation/archive/project/experiments/P107_c2_aware_active_row_scheduling/manifests) · [评价](../slices-inverse-generation/archive/project/experiments/P107_c2_aware_active_row_scheduling/src/benchmark.py) · [依据](../slices-inverse-generation/archive/project/experiments/P107_c2_aware_active_row_scheduling/reports/P107_algorithmic_novelty_assessment.md) · [报告](../slices-inverse-generation/archive/project/experiments/P107_c2_aware_active_row_scheduling/reports/P107_final_decision.md)。STOP

STOP 新算法路线。工程 GO，保留 B2。静态基线工程门通过项为 B2, B3。 同一设备实际使用 0.166150 GPU·h 。P106 历史裁决保持。  
1. 能。371,176/747,000 = 49.6889%。


#### P108 · P108_b2_grouped_prefix_drift P108 最终裁决

[目录](../slices-inverse-generation/archive/project/experiments/P108_b2_grouped_prefix_drift) · [代码](../slices-inverse-generation/archive/project/experiments/P108_b2_grouped_prefix_drift/src/archive_audit.py) · [配置](../slices-inverse-generation/archive/project/experiments/P108_b2_grouped_prefix_drift/manifests) · [评价](../slices-inverse-generation/archive/project/experiments/P108_b2_grouped_prefix_drift/src/archive_audit.py) · [依据](../slices-inverse-generation/archive/project/experiments/P108_b2_grouped_prefix_drift/reports/P108_related_work.md) · [报告](../slices-inverse-generation/archive/project/experiments/P108_b2_grouped_prefix_drift/reports/P108_final_decision.md)。见原结论

1. 实际 B2。 P107 源码以每迭代补入和 FIFO 年龄排序维持最多 20 个活跃槽，不按 C2 预测阶段优先级排程。C2 仍逐请求约束。  
14. 普通 KL 能否解决。 当前无真实训练对照。两成员 SSDC 已是 JS。普通 KL、边序增广、早停都应是强基线。  
B2 工程 CPU PASS，真实 GPU 上线验收待授权。Grouped Prefix Drift 的 P109 训练准入 BLOCKED。 SSDC 作为独立一致性损失停止申报。CGDR 缺可靠的条件后继分布。PDTR 延续 P106 C11，现有证据不足以证明比分组之外的普通 KL 或早停更好。compute-2 实际 0 GPU·h 。


#### P109 · P109_frozen_same_state_prediction P109 裁决 · CONDITIONAL GO

[目录](../slices-inverse-generation/archive/project/experiments/P109_frozen_same_state_prediction) · [代码](../slices-inverse-generation/archive/project/experiments/P109_frozen_same_state_prediction/src/predict_pairs.py) · [配置](../slices-inverse-generation/archive/project/experiments/P109_frozen_same_state_prediction/manifests) · [评价](../slices-inverse-generation/archive/project/experiments/P109_frozen_same_state_prediction/src/analyze_pairs.py) · [报告](../slices-inverse-generation/archive/project/experiments/P109_frozen_same_state_prediction/reports/P109_GO_STOP_Decision.md)。见原结论

科学假设通过独立结构复核。 冻结模型在相同已建周期图、条件、预测位置和合法支持下，改变边序即可改变下一词分布。Pilot 为 0.1562 [0.1365, 0.1766] nat，独立 237 结构为 0.1653 [0.1424, 0.1888] nat，均超过 A–A 的 0 与预设 0.010 nat。结论覆盖本次模型、边序扰动和认证前缀。两批合计 483/493 个配对在原序和变序的归档下一词都是 EOS，主要支持终…  
若继续，使用小规模冻结同状态 A/B 双路完成，配对相同续采 RNG。预先按照是否 EOS 就绪、图阶段和结构 ID 分层，固定 C0/C2 分开分析。先量化 P96 有效结构、合理唯一、周期图多样性和独立属性代理的请求级差，并判定较大的预干预 JS 是否预测更差而不是同样有效的另一表示。只有出现可信端点关系，才讨论可对照的训练目标。即使那时也需对照普通 JS/KL 和边序增强。B2 是独立工程验收。


#### P110 · P110_paired_free_completion P110 裁决 · STOP

[目录](../slices-inverse-generation/archive/project/experiments/P110_paired_free_completion) · [代码](../slices-inverse-generation/archive/project/experiments/P110_paired_free_completion/src/analyze110.py) · [配置](../slices-inverse-generation/archive/project/experiments/P110_paired_free_completion/manifests) · [评价](../slices-inverse-generation/archive/project/experiments/P110_paired_free_completion/src/analyze110.py) · [报告](../slices-inverse-generation/archive/project/experiments/P110_paired_free_completion/reports/P110_GO_STOP_Decision.md)。见原结论

主要终点为独立 237 结构的 C2-Greedy，B−A。以结构簇为单位，保持全请求分母，未启动三 Seed 训练或修改正式模型。最小有意义差 ±5 pp。Holm 的两个检验分别为合理有效 CIF 与形成能代理命中。  
工程门独立通过。使用冻结 checkpoint，Pilot 只验证执行并提供效应方向对照。独立主要区间完全位于实用带内为 True，三采样种子在某主要量上存在同方向 ≥5 pp 的证据为 False。只有主终点跨过实用门槛、Holm 与方向合同全部成立才放行训练方法设计。模型、属性、条件和历史阈值未改变。C2 采样三条配对流的形成能代理差同方向，合并差 -2.95 [-5.06, -1.13] pp。C0 采样的对应差 -6.…  
稀少不一致时，百分位区间可能退化。下表另用精确二项上界约束不一致率；该上界也覆盖绝对风险差的上限，不用于替换原判据。


#### P111 · P111_diversity_preserving_generation P111 裁决

[目录](../slices-inverse-generation/archive/project/experiments/P111_diversity_preserving_generation) · [代码](../slices-inverse-generation/archive/project/experiments/P111_diversity_preserving_generation/src/select111.py) · [配置](../slices-inverse-generation/archive/project/experiments/P111_diversity_preserving_generation/manifests) · [评价](../slices-inverse-generation/archive/project/experiments/P111_diversity_preserving_generation/src/stats111.py) · [报告](../slices-inverse-generation/archive/project/experiments/P111_diversity_preserving_generation/reports/P111_GO_STOP_Decision.md)。GO

主结果来自同一 checkpoint 的 160 个独立组成，每个组成三个配对推理流。基准 D2 与 D3/D4 等候选池、等 R。判定使用 10% 主指标增益、Holm 校正、唯一率 95% 下界≥0、四项质量同时下界≥−2 pp 和同 K 成本护栏。样本少于建议 300，实际区间精度示例如下。  
相同 K 下优先 D4。K4 的部署成本按同池截取估算。D4 的联合命中由 K4 的 70.42% 变为 K8 的 76.53%。若进入 P112，应先在独立、未提供原子声明的生成请求上测试适用范围，再以同 K、同 R 作对照；本轮 GO 不直接支持修改默认推理策略。


#### P112 · P112_algorithm_combination_reva_audit P112 研究裁决及论文定位

[目录](../slices-inverse-generation/archive/project/experiments/P112_algorithm_combination_reva_audit) · [代码](../slices-inverse-generation/archive/project/experiments/P112_algorithm_combination_reva_audit/src/core112.py) · [配置](../slices-inverse-generation/archive/project/experiments/P112_algorithm_combination_reva_audit/manifests) · [评价](../slices-inverse-generation/archive/project/experiments/P112_algorithm_combination_reva_audit/src/analysis112.py) · [依据](../slices-inverse-generation/archive/project/experiments/P112_algorithm_combination_reva_audit/reports/P112_PRA_K2_Factorial_Review.md) · [报告](../slices-inverse-generation/archive/project/experiments/P112_algorithm_combination_reva_audit/reports/P112_Final_Innovation_Decision.md)。见原结论

1. C2 排第一，保留为领域算法贡献。 任务特定机制是周期图节点可寻址、动态覆盖预算和 EOS 可行状态。P16 合理结构 +47.7 pp，三训练 Seed 方向一致，串行端到端门未通过。它可以立为生成有效性算法贡献，保留吞吐和多样性局限。通用语法 masking 已有文献。  
2. K2 作为强基线，停止申报独立创新。 支持部分固定预算下的联合产出。等训练时钟的独立主结果 +0.33 pp、区间宽且 Seed 方向不同。标准目标也与公开工作重合。  
4. D4 组合。 K2 CONDITIONAL GO, PRA GO。D4 已在另一个模型的共池上跨过全部预注册护栏，作为论文的第二个应用研究贡献最清楚。 MaxMin 本身属于既有子集选择。独立学术价值来自强基线下的跨模型验证、质量和多样性归因，不能称为一种新 Transformer 或通用优化器。


#### P113 · P113_pra_k2_d4_triple_combination P113 裁决

[目录](../slices-inverse-generation/archive/project/experiments/P113_pra_k2_d4_triple_combination) · [代码](../slices-inverse-generation/archive/project/experiments/P113_pra_k2_d4_triple_combination/src/core113.py) · [配置](../slices-inverse-generation/archive/project/experiments/P113_pra_k2_d4_triple_combination/manifests) · [评价](../slices-inverse-generation/archive/project/experiments/P113_pra_k2_d4_triple_combination/src/evaluate113.py) · [报告](../slices-inverse-generation/archive/project/experiments/P113_pra_k2_d4_triple_combination/reports/P113_GO_STOP_Decision.md)。GO

G111 相对同池 G110 的同组成距离差 +0.04267（+83.95%），95% CI [0.0295, 0.0573]。唯一有效率差 +7.906 pp，95% CI [5.1282, 10.8974]。质量四护栏同时下界（合理、形成能、带隙参考、联合）依次为 0.000, 0.000, -1.282, -1.282 pp，非劣效通过 True。e3 与绝对质量须同时查看。  
几何三阶交互为 -0.00505，目标 95% CI [-0.0135, 0.0031]、训练 seed 95% CI [-0.0144, 0.0043]。PRA×K2 的联合属性交互为 -1.496 pp，目标 CI [-3.8996, 0.8013]。相对 G101/G011 的实用优势、可替换性或成本不足均保留各自裁决，三阶与工程组合效用分别报告。现有结果未建立跨目标与训练 seed 均可靠的正三阶协同。 默认建议保留更…


#### P114 · P114_c2_k2_incremental_benefit P114 裁决

[目录](../slices-inverse-generation/archive/project/experiments/P114_c2_k2_incremental_benefit) · [代码](../slices-inverse-generation/archive/project/experiments/P114_c2_k2_incremental_benefit/src/core114.py) · [配置](../slices-inverse-generation/archive/project/experiments/P114_c2_k2_incremental_benefit/manifests) · [评价](../slices-inverse-generation/archive/project/experiments/P114_c2_k2_incremental_benefit/src/replay114.py) · [报告](../slices-inverse-generation/archive/project/experiments/P114_c2_k2_incremental_benefit/reports/P114_GO_STOP_Decision.md)。CONDITIONAL GO

1. 兼容性通过。 K2 推理主头使用 C2 的原状态机与原词表，完整回放有 0 个违规端点及 EOS 决策。  
CONDITIONAL GO，保留 K2 作训练增强对照。默认系统沿用 MLE 或 PRA-MLE 主干配合 C2 和 D4。  
2. K2 的收益出现在全候选池。 合理 CIF +2.32 pp，训练 seed 95% CI [+0.12, +4.52]，三个 seed 同向；联合代理命中 +2.00 pp。这是等更新、等主标签的实测差异。


#### P115 · P115_c2_d4_integrated_validation P115 最终裁决

[目录](../slices-inverse-generation/archive/project/experiments/P115_c2_d4_integrated_validation) · [代码](../slices-inverse-generation/archive/project/experiments/P115_c2_d4_integrated_validation/src/core115.py) · [配置](../slices-inverse-generation/archive/project/experiments/P115_c2_d4_integrated_validation/manifests) · [评价](../slices-inverse-generation/archive/project/experiments/P115_c2_d4_integrated_validation/src/analyze115.py) · [报告](../slices-inverse-generation/archive/project/experiments/P115_c2_d4_integrated_validation/reports/P115_GO_STOP_Decision.md)。GO

5. 按已封存门槛将 C2+MLE+D4 作为论文完整方法，PRA-MLE+C2+D4 作为跨模型验证，转入撰写。  
2. D4 的多样性门 C0 为 PASS ，C2 为 PASS 。在 C2 同池相对距离 +78.79%，绝对 95% CI [+0.02849, +0.05470]。质量护栏的最低同时下界 -0.75 pp，C2 质量 PASS，C0 质量 PASS。  
1. C2 全池合理 CIF 变化 +16.59 pp，目标 95% CI [+12.30, +21.23]，合格候选/池变化 +0.52885。


#### P116 · P116_independent_target_generalization P116 GO / STOP

[目录](../slices-inverse-generation/archive/project/experiments/P116_independent_target_generalization) · [代码](../slices-inverse-generation/archive/project/experiments/P116_independent_target_generalization/src/run116_aligned.py) · [配置](../slices-inverse-generation/archive/project/experiments/P116_independent_target_generalization/manifests) · [评价](../slices-inverse-generation/archive/project/experiments/P116_independent_target_generalization/src/analyze116.py) · [报告](../slices-inverse-generation/archive/project/experiments/P116_independent_target_generalization/reports/P116_GO_STOP_Decision.md)。GO

P116 GO / STOP  
D4 在同一 C2 池的平均指纹距离从 0.09677 到 0.14767，相对 +52.60%；唯一有效结构率从 93.06% 到 98.00%。联合命中代理同时下界为 −0.955 pp，高于预定 −2 pp。不同权重的同目标双向 E3 合并后，D4 与 D2 分别选出 1053 和 991 个全局唯一有效端点。角度次指标方向一致。几何交互 +0.01214，95% CI [0.00624,0.01858]，Holm p=…  
GO 。C2 候选池合理率门为 True。D4 两候选池的多样性、唯一性与质量门见 统计。目标泛化范围为冻结外部 Alexandria 窗口和审计覆盖内未见组成，未见元素不适用。P117 物理结论另立，不改变 P115 代理结果。


#### P117 · P117_independent_physical_quality P117 GO / STOP

[目录](../slices-inverse-generation/archive/project/experiments/P117_independent_physical_quality) · [代码](../slices-inverse-generation/archive/project/experiments/P117_independent_physical_quality/src/report117.py) · [配置](../slices-inverse-generation/archive/project/experiments/P117_independent_physical_quality/manifests) · [评价](../slices-inverse-generation/archive/project/experiments/P117_independent_physical_quality/src/report117.py) · [报告](../slices-inverse-generation/archive/project/experiments/P117_independent_physical_quality/P117_GO_STOP_Decision.md)。CONDITIONAL GO

P117 GO / STOP  
CONDITIONAL GO 。有效独立 MLIP 配对 6/12，弛豫后保持几何区分 6/6；预设能量/硬异常 STOP 护栏触发=False。D2 / D4 两侧各自收敛 9/12 与 6/12。 D4 的终态能量在 6/6 个双收敛对子中更高，均值 +0.0933 eV/atom，95% 区间 [0.04755487375789194, 0.16146098242865628]。 当前小样本无法支持物理非劣，结构更多样时…


#### P118 · P118_ablation_complexity P118 未识别及不扩大边界

[目录](../slices-inverse-generation/archive/project/experiments/P118_ablation_complexity) · [代码](../slices-inverse-generation/archive/project/experiments/P118_ablation_complexity/src/replay118.py) · [配置](../slices-inverse-generation/archive/project/experiments/P118_ablation_complexity/P118_replay_protocol.md) · [评价](../slices-inverse-generation/archive/project/experiments/P118_ablation_complexity/src/replay118.py) · [报告](../slices-inverse-generation/archive/project/experiments/P118_ablation_complexity/P118_Missing_Evidence.md)。见原结论

- D4 拆分共用候选池与同一个分数、距离和代理，无法回答新的生成分布。不同 R 比例受等数学分母的离散性限制；选择回退的槽填满效应与可用比例分报。  
- 已有 C1/N1 能分开识别 EOS 规则及节点上限；闭合预算净差、仅动态端点差与二者的交互缺少独立对照。若评审要求逐一因果拆分，在独立 Validation 上从 C2 各撤一次并保持冻结权重、共同原生安全失败规则、相同请求；当前主张限整策略。


#### P119 · P119_thesis_evidence_consolidation 最终研究与论文裁决

[目录](../slices-inverse-generation/archive/project/experiments/P119_thesis_evidence_consolidation) · [代码](../slices-inverse-generation/archive/project/experiments/P119_thesis_evidence_consolidation/src/consolidate119.py) · [依据](../slices-inverse-generation/archive/project/experiments/P119_thesis_evidence_consolidation/P119_Novelty_Boundary.md) · [报告](../slices-inverse-generation/archive/project/experiments/P119_thesis_evidence_consolidation/P119_Final_Decision.md)。见原结论

默认实现 MLE+C2+D4。可停止算法搜索并进入论文定稿。固定组成的实际结构生成收益和等池选择已在两套目标协议下支持。  
- 保留对照。 PRA-MLE 支撑 D4 跨池，K2 训练增强不取代默认 MLE，REVA 与 Grouped Prefix Drift 留作未确认和停止证据，B2 放工程节。


#### P120 · P120_periodic_geometry_feasibility P120 裁决

[目录](../slices-inverse-generation/archive/project/experiments/P120_periodic_geometry_feasibility) · [代码](../slices-inverse-generation/archive/project/experiments/P120_periodic_geometry_feasibility/src/geometry_data120.py) · [配置](../slices-inverse-generation/archive/project/experiments/P120_periodic_geometry_feasibility/manifests) · [依据](../slices-inverse-generation/archive/project/experiments/P120_periodic_geometry_feasibility/P120_Literature_Review.md) · [报告](../slices-inverse-generation/archive/project/experiments/P120_periodic_geometry_feasibility/P120_GO_STOP_Decision.md)。CONDITIONAL GO

CONDITIONAL GO，执行十方向 CPU Pilot。 A 的自然多峰仅 21 组并独立留出 3 组，停止真实训练。J 的历史成本证据保留，允许零新增模型调用的检查。F/C 的数学证据可进一步核验，B、D、E、G、H、I 需要实测与强对照。E1/E3 身份未核查，按可核实时点使用原生对照与新拟合对照。P120 GPU 为 0。


#### P121 · P121_periodic_geometry_pilots P121 最终裁决

[目录](../slices-inverse-generation/archive/project/experiments/P121_periodic_geometry_pilots) · [代码](../slices-inverse-generation/archive/project/experiments/P121_periodic_geometry_pilots/src/run121.py) · [配置](../slices-inverse-generation/archive/project/experiments/P121_periodic_geometry_pilots/manifests) · [评价](../slices-inverse-generation/archive/project/experiments/P121_periodic_geometry_pilots/src/report121.py) · [报告](../slices-inverse-generation/archive/project/experiments/P121_periodic_geometry_pilots/P121_GO_STOP_Decision.md)。STOP

STOP：十个方案均未获得第二创新点或 GPU 扩展的准入。 A1/C2 仍冻结，D4 仍按 P119 保存为选择算法的独立证据；本轮没有重判两者。P120 和 P121 合计 0 GPU·h，无新增正式模型训练、MLIP 弛豫或 DFT。  
- D/E：96 Token 上可保住 99% 成功时捕获的失败不足 20%。体积代理相对组成有收益，但手工周期图强对照下区间跨零。  
- A：25,225 条带真实 CIF 的序列中只有 21 个完整同条件多几何组，测试只占 3 组。合成覆盖不能支持真实晶体分布学习。


#### P122 · P122_20_algorithm_discovery P122 第一阶段裁决

[目录](../slices-inverse-generation/archive/project/experiments/P122_20_algorithm_discovery) · [代码](../slices-inverse-generation/archive/project/experiments/P122_20_algorithm_discovery/I01_residual_geometry_transformer/src/model122.py) · [配置](../slices-inverse-generation/archive/project/experiments/P122_20_algorithm_discovery/I01_residual_geometry_transformer/Algorithm_Design.md) · [训练相关](../slices-inverse-generation/archive/project/experiments/P122_20_algorithm_discovery/I01_residual_geometry_transformer/src/train122.py) · [评价](../slices-inverse-generation/archive/project/experiments/P122_20_algorithm_discovery/I01_residual_geometry_transformer/src/evaluate122.py) · [依据](../slices-inverse-generation/archive/project/experiments/P122_20_algorithm_discovery/P122_Literature_Comparison.md) · [报告](../slices-inverse-generation/archive/project/experiments/P122_20_algorithm_discovery/P122_Overall_Decision.md)。见原结论

- I02 若仅把双向节点边传播移到此处，公开 GPTrans 的机制已覆盖。当前可具体追问的是，保留同一端点对的多个整数平移边，能否修复现有聚合丢失的周期方向信息。这一问题须先做可构造的同局部统计、不同几何标签反例，并与已有边通道做强对照。该入口问题尚未测试，登记为待机制准入。  
- 同一 Transformer 把坐标直接回归改为残差后，持出误差从 0.13515 到 0.02987。GNN 残差为 0.02980，关边 Transformer 为 0.02975，原生 Stage 1 为 0.02684，原生 Stage 2 为 0.02151。严格结构匹配从原生 Stage 1 的 21/105 降到 I01 的 4/105。支持残差是更强的学习对照，未达到周期边/Transformer 独立增量…  
- 复用 500 个历史原生请求，495 个真 CIF 成功注册，独立持出 105（104 组成组），数据和五臂训练齐全。参数严格各 32,385。数据、物理量和执行日志可追溯。  
I01 STOP。暂不进入 I02 训练。 本轮按用户要求先关完 I01，再裁决 I02。属 20 方向活动的首轮交付，其他方向按登记状态保留，不作未经实验的最终总裁决。


#### P123 · P123_periodic_multi_edge_audit P123 裁决

[目录](../slices-inverse-generation/archive/project/experiments/P123_periodic_multi_edge_audit) · [代码](../slices-inverse-generation/archive/project/experiments/P123_periodic_multi_edge_audit/src/replay123.py) · [配置](../slices-inverse-generation/archive/project/experiments/P123_periodic_multi_edge_audit/manifests) · [评价](../slices-inverse-generation/archive/project/experiments/P123_periodic_multi_edge_audit/src/replay123.py) · [依据](../slices-inverse-generation/archive/project/experiments/P123_periodic_multi_edge_audit/P123_Literature_Audit.md) · [报告](../slices-inverse-generation/archive/project/experiments/P123_periodic_multi_edge_audit/P123_GO_STOP_Decision.md)。CONDITIONAL GO

CONDITIONAL GO。保留周期多边的 CPU 研究问题，尚未获得 I02-B 模型实验准入。


#### P124 · P124_gauge_consistent_multi_edge_geometry P124 最终裁决

[目录](../slices-inverse-generation/archive/project/experiments/P124_gauge_consistent_multi_edge_geometry) · [代码](../slices-inverse-generation/archive/project/experiments/P124_gauge_consistent_multi_edge_geometry/src/check124.py) · [配置](../slices-inverse-generation/archive/project/experiments/P124_gauge_consistent_multi_edge_geometry/manifests) · [评价](../slices-inverse-generation/archive/project/experiments/P124_gauge_consistent_multi_edge_geometry/src/check124.py) · [依据](../slices-inverse-generation/archive/project/experiments/P124_gauge_consistent_multi_edge_geometry/P124_Literature_Novelty_Audit.md) · [报告](../slices-inverse-generation/archive/project/experiments/P124_gauge_consistent_multi_edge_geometry/P124_GO_STOP_Decision.md) · [复现](../slices-inverse-generation/archive/project/experiments/P124_gauge_consistent_multi_edge_geometry/P124_Counterexample_Reproduction.md)。CONDITIONAL GO

真值长度诊断的价值在于约束方向。实际 GFN 长度与注册 CIF 有差异，简化求解也冻结原子坐标、改了晶胞自由度并丢掉角与斥力。这些区别解释为何增秩没有直接转化为稳定几何收益。发现共现的诊断特征没有被写成单案因果。详见 失败病例 和 共同单点。


#### P125 · P125_i02_multiedge_neural_learning P125 I02-B 裁决

[目录](../slices-inverse-generation/archive/project/experiments/P125_i02_multiedge_neural_learning) · [代码](../slices-inverse-generation/archive/project/experiments/P125_i02_multiedge_neural_learning/src/model125.py) · [配置](../slices-inverse-generation/archive/project/experiments/P125_i02_multiedge_neural_learning/manifests) · [训练相关](../slices-inverse-generation/archive/project/experiments/P125_i02_multiedge_neural_learning/src/train125.py) · [评价](../slices-inverse-generation/archive/project/experiments/P125_i02_multiedge_neural_learning/src/evaluate125.py) · [报告](../slices-inverse-generation/archive/project/experiments/P125_i02_multiedge_neural_learning/P125_GO_STOP_Decision.md)。STOP

P125 I02-B 裁决  
【已直接核查】在 182 条严格配对的新持出中，完整周期多重边相对七维摘要的 RMS 改善为 +0.041%，配对 95% CI [+0.022%, +0.064%]。完整表示远低于 5% 放行线。严重原生退化门同时触发，B1 相对 Stage 1 全 182 连续配对的 RMS 改善为 -11.192%，95% CI [-15.783%, -8.020%]，负号表示退化。严格匹配由 Stage 1 的 47/182 降至 3…  
STOP。归档 I02-B。


#### P126 · P126_i03_cycle_space_token_transformer I03 Cycle-Space Token Transformer

[目录](../slices-inverse-generation/archive/project/experiments/P126_i03_cycle_space_token_transformer) · [代码](../slices-inverse-generation/archive/project/experiments/P126_i03_cycle_space_token_transformer/src/run126.py) · [配置](../slices-inverse-generation/archive/project/experiments/P126_i03_cycle_space_token_transformer/manifests) · [评价](../slices-inverse-generation/archive/project/experiments/P126_i03_cycle_space_token_transformer/src/test126.py) · [报告](../slices-inverse-generation/archive/project/experiments/P126_i03_cycle_space_token_transformer/GO_STOP_Decision.md)。STOP

【已直接核查】120 个独立持出，比较局部边特征与周期循环投影。CPU 3/3 合格。环空间投影满足换规约与换方向等变、自镜像及真实输入梯度均通过。  
【已直接核查】B1 相对 B0 RMS 改善 +0.394%，配对 95% CI [+0.185%, +0.638%]，未达到 5% 的实际收益线。B1 的 RMS 相对 Stage 1 变化为 +10.648%，正号表示更差。两臂等初始权重等更新，每臂 40,569 参数。模型含校准分别 6.374 s 和 6.220 s。GPU·h 为 0。


#### P127 · P127_i04_topology_sparse_attention I04 拓扑稀疏 Attention

[目录](../slices-inverse-generation/archive/project/experiments/P127_i04_topology_sparse_attention) · [代码](../slices-inverse-generation/archive/project/experiments/P127_i04_topology_sparse_attention/src/pilot127.py) · [配置](../slices-inverse-generation/archive/project/experiments/P127_i04_topology_sparse_attention/manifests) · [报告](../slices-inverse-generation/archive/project/experiments/P127_i04_topology_sparse_attention/GO_STOP_Decision.md)。STOP

【已直接核查】117 个独立持出，比较全图与 2-hop Attention。CPU 拓扑、远距屏蔽、断连、批间隔离与梯度通过。固定 128 条候选中 117 条认证，11 条失败全部保留。独立新面板排除了 P125 及 I03 全部暴露组合。  
【已直接核查】B1 相对 B0 RMS 改善 -0.369%，配对 95% CI [-0.662%, -0.117%]，未达到 5% 的实际收益线。B1 的 RMS 相对 Stage 1 变化为 +8.931%，正号表示更差。两臂等初始权重等更新，每臂 40,009 参数。模型含校准分别 7.504 s 和 7.420 s。GPU·h 为 0。


#### P128-P133 · P128_P133_remaining_algorithm_discovery P134 最终裁决

[目录](../slices-inverse-generation/archive/project/experiments/P128_P133_remaining_algorithm_discovery) · [代码](../slices-inverse-generation/archive/project/experiments/P128_P133_remaining_algorithm_discovery/src/fit.py) · [配置](../slices-inverse-generation/archive/project/experiments/P128_P133_remaining_algorithm_discovery/manifests) · [训练相关](../slices-inverse-generation/archive/project/experiments/P128_P133_remaining_algorithm_discovery/src/fit.py) · [评价](../slices-inverse-generation/archive/project/experiments/P128_P133_remaining_algorithm_discovery/src/checks.py) · [依据](../slices-inverse-generation/archive/project/experiments/P128_P133_remaining_algorithm_discovery/P134_Literature_Novelty_Audit.md) · [报告](../slices-inverse-generation/archive/project/experiments/P128_P133_remaining_algorithm_discovery/P134_GO_STOP_Decision.md)。STOP

【已直接核查】在共享 Discovery 上，原生 Stage 1 RMS 0.02009，Stage 2 为 0.01453。9 个预先指定的主学习候选有晶胞点估计改善但坐标没有达到 5% 改善。I06 的等变 GNN 控制为 0.01938、严格匹配 87/277，双流 Transformer 对它的主比较为 -1.707% [-3.573%, +0.253%]。这个控制可作更强的已有方法基线。  
STOP。 双门成立的正式候选 0 个。完整 20 项裁决 {'STOP': 19, 'CONDITIONAL GO': 1}。Final Holdout 的 288 个候选身份仍封存。未启动正式三 Seed。


#### P135-P140 · P135_P140_d4_algorithm_enhancement P135 裁决

[目录](../slices-inverse-generation/archive/project/experiments/P135_P140_d4_algorithm_enhancement) · [代码](../slices-inverse-generation/archive/project/experiments/P135_P140_d4_algorithm_enhancement/src/audit_campaign.py) · [配置](../slices-inverse-generation/archive/project/experiments/P135_P140_d4_algorithm_enhancement/manifests) · [评价](../slices-inverse-generation/archive/project/experiments/P135_P140_d4_algorithm_enhancement/src/audit_campaign.py) · [依据](../slices-inverse-generation/archive/project/experiments/P135_P140_d4_algorithm_enhancement/P139_Preference_Dataset_Audit.md) · [报告](../slices-inverse-generation/archive/project/experiments/P135_P140_d4_algorithm_enhancement/P135_GO_STOP_Decision.md)。见原结论

D401、D402、D405 均 STOP。精确组合对最小距离有可测的小增量，真实等价唯一率受到固定池上限约束。保留精确算法作为今后的 K8/R3 强基线，并同时保存 D4 作为已验证系统的默认选择器。


#### P141-P145 · P141_P145_transformer_property_learning P145 · 最终阶段裁决

[目录](../slices-inverse-generation/archive/project/experiments/P141_P145_transformer_property_learning) · [代码](../slices-inverse-generation/archive/project/experiments/P141_P145_transformer_property_learning/src/model141.py) · [配置](../slices-inverse-generation/archive/project/experiments/P141_P145_transformer_property_learning/manifests) · [训练相关](../slices-inverse-generation/archive/project/experiments/P141_P145_transformer_property_learning/src/train141.py) · [评价](../slices-inverse-generation/archive/project/experiments/P141_P145_transformer_property_learning/src/check141.py) · [依据](../slices-inverse-generation/archive/project/experiments/P141_P145_transformer_property_learning/P145_Literature_Novelty_Audit.md) · [报告](../slices-inverse-generation/archive/project/experiments/P141_P145_transformer_property_learning/P145_GO_STOP_Decision.md)。见原结论

5. 自由生成以 Raw、D2、D4 双重检查，系统指标可见表和逐种子证据。  
2. T01 独立算法门 False，普通条件对比与固定 margin 的对照均有效运行。  
1. 双条件数值能改变预测，当前自由端点的平均形成能轴效应 +0.0007 eV/atom 与带隙轴效应 +0.0170 eV 都有宽的配对区间。  
12. Final 保持封存，需要两道门后才可启动正式队列。单 Seed 效应不足不作为机制在所有省略场景中无效的证明。


#### P146 · P146_mattergpt_learning_capacity_diagnosis 阶段判定与 17 项答复

[目录](../slices-inverse-generation/archive/project/experiments/P146_mattergpt_learning_capacity_diagnosis) · [代码](../slices-inverse-generation/archive/project/experiments/P146_mattergpt_learning_capacity_diagnosis/src/train146.py) · [配置](../slices-inverse-generation/archive/project/experiments/P146_mattergpt_learning_capacity_diagnosis/manifests) · [训练相关](../slices-inverse-generation/archive/project/experiments/P146_mattergpt_learning_capacity_diagnosis/src/train146.py) · [评价](../slices-inverse-generation/archive/project/experiments/P146_mattergpt_learning_capacity_diagnosis/src/eval146.py) · [报告](../slices-inverse-generation/archive/project/experiments/P146_mattergpt_learning_capacity_diagnosis/P146_GO_STOP_Decision.md)。INCONCLUSIVE

【已直接核查】 MatterGPT 在 32/128 条可信数据上通过拟合，并在广池验证 NLL 从 1.0748 降至 0.8618。学习能力判定 LEARNING_CAPACITY_CONFIRMED。稳定双属性控制仍受数据与评价条件限制。T01 系统进入下一阶段需要同时满足三个独立损失对照和结果护栏。实际研究状态包括 DATA_LIMITED（同组成形成能支撑不足）与 PHYSICAL_EVALUATION_LIMITE…


#### P147-P153 · P147_P153_next_generation_algorithm_discovery 放行裁决和协议问题

[目录](../slices-inverse-generation/archive/project/experiments/P147_P153_next_generation_algorithm_discovery) · [代码](../slices-inverse-generation/archive/project/experiments/P147_P153_next_generation_algorithm_discovery/src/core153.py) · [配置](../slices-inverse-generation/archive/project/experiments/P147_P153_next_generation_algorithm_discovery/manifests) · [训练相关](../slices-inverse-generation/archive/project/experiments/P147_P153_next_generation_algorithm_discovery/src/train_codec153.py) · [评价](../slices-inverse-generation/archive/project/experiments/P147_P153_next_generation_algorithm_discovery/src/eval153.py) · [依据](../slices-inverse-generation/archive/project/experiments/P147_P153_next_generation_algorithm_discovery/P153_Literature_Novelty_Audit.md) · [报告](../slices-inverse-generation/archive/project/experiments/P147_P153_next_generation_algorithm_discovery/P153_GO_STOP_Decision.md)。见原结论

本轮没有方向同时通过独立算法门与实际系统门。N05 只保留独立、低预算复验资格。正式三 Seed 未获放行。  
5. N07 相对 BPE 的生成步改善实际存在，但合理率、唯一性和属性护栏未保住。  
7. N08 当前稳态瓶颈在 CPU 服务。历史 P33 端到端唯一率速度下降。


#### P154-P158 · P154_P158_high_potential_refinement P158 综合裁决

[目录](../slices-inverse-generation/archive/project/experiments/P154_P158_high_potential_refinement) · [代码](../slices-inverse-generation/archive/project/experiments/P154_P158_high_potential_refinement/src/core158.py) · [配置](../slices-inverse-generation/archive/project/experiments/P154_P158_high_potential_refinement/manifests) · [评价](../slices-inverse-generation/archive/project/experiments/P154_P158_high_potential_refinement/src/analyse158.py) · [依据](../slices-inverse-generation/archive/project/experiments/P154_P158_high_potential_refinement/P158_Literature_Novelty_Audit.md) · [报告](../slices-inverse-generation/archive/project/experiments/P154_P158_high_potential_refinement/P158_GO_STOP_Decision.md)。见原结论

本轮没有路线通过两个研究门，没有路线获得正式三 Seed 确认资格。


#### P159 · P159_periodic_event_transformer_confirmation P159 最终裁决

[目录](../slices-inverse-generation/archive/project/experiments/P159_periodic_event_transformer_confirmation) · [代码](../slices-inverse-generation/archive/project/experiments/P159_periodic_event_transformer_confirmation/src/core159.py) · [配置](../slices-inverse-generation/archive/project/experiments/P159_periodic_event_transformer_confirmation/manifests) · [训练相关](../slices-inverse-generation/archive/project/experiments/P159_periodic_event_transformer_confirmation/src/training159.py) · [评价](../slices-inverse-generation/archive/project/experiments/P159_periodic_event_transformer_confirmation/src/analysis159.py) · [依据](../slices-inverse-generation/archive/project/experiments/P159_periodic_event_transformer_confirmation/P159_Fair_Baseline_Audit.md) · [报告](../slices-inverse-generation/archive/project/experiments/P159_periodic_event_transformer_confirmation/P159_GO_STOP_Decision.md)。INCONCLUSIVE

P159 最终裁决  
源码可逆性、原 C2 合法转移和本轮独立 CPU 实测可用。完整非劣、H20 峰值显存、实际 H20 训练加速和跨 Seed 推断仍需对应证据。形成能及带隙均属代理。  
INCONCLUSIVE。P160 未放行。


#### P159 · P159_supplementary_validation P159-S 第二创新点裁决

[目录](../slices-inverse-generation/archive/project/experiments/P159_supplementary_validation) · [代码](../slices-inverse-generation/archive/project/experiments/P159_supplementary_validation/src/core159.py) · [配置](../slices-inverse-generation/archive/project/experiments/P159_supplementary_validation/manifests) · [训练相关](../slices-inverse-generation/archive/project/experiments/P159_supplementary_validation/src/fit.py) · [评价](../slices-inverse-generation/archive/project/experiments/P159_supplementary_validation/src/check_integrity.py) · [依据](../slices-inverse-generation/archive/project/experiments/P159_supplementary_validation/P159S_Literature_Novelty_Audit.md) · [报告](../slices-inverse-generation/archive/project/experiments/P159_supplementary_validation/P159S_GO_STOP_Decision.md)。INCONCLUSIVE

论文可保留经支持域认证的固定边无损表示、显式原词 C2 转移、本轮 H20 观测的主干及壁钟范围，以及近压缩对照和字段消融的边界。第二独立算法点仍未放行。形成能与带隙命中以代理限定，相关工作已有通用图事件生成和全局/局部层次。  
INCONCLUSIVE。P160 未解锁。 A1/C2 作为第一创新保持冻结。


#### P160-P166 · P160_P166_graph_algorithm_discovery P166 最终裁决

[目录](../slices-inverse-generation/archive/project/experiments/P160_P166_graph_algorithm_discovery) · [代码](../slices-inverse-generation/archive/project/experiments/P160_P166_graph_algorithm_discovery/src/core166.py) · [配置](../slices-inverse-generation/archive/project/experiments/P160_P166_graph_algorithm_discovery/manifests) · [评价](../slices-inverse-generation/archive/project/experiments/P160_P166_graph_algorithm_discovery/src/report166.py) · [依据](../slices-inverse-generation/archive/project/experiments/P160_P166_graph_algorithm_discovery/P166_Literature_Novelty_Audit.md) · [报告](../slices-inverse-generation/archive/project/experiments/P160_P166_graph_algorithm_discovery/P166_GO_STOP_Decision.md)。见原结论

STOP 本批第二创新点确认。 七项的具体测试分支为 STOP，N12 与 N18 为 INCONCLUSIVE，N11 的生产剪枝为 IMPLEMENTATION_BLOCKED。C2 继续作为已冻结创新点，D4 维持冻结的系统与评价角色。没有候选通过独立机制和同预算实际收益两道门。


#### P167-P173 · P167_P173_computer_science_repositioning P173 最终裁决

[目录](../slices-inverse-generation/archive/project/experiments/P167_P173_computer_science_repositioning) · [代码](../slices-inverse-generation/archive/project/experiments/P167_P173_computer_science_repositioning/src/core173.py) · [配置](../slices-inverse-generation/archive/project/experiments/P167_P173_computer_science_repositioning/manifests) · [评价](../slices-inverse-generation/archive/project/experiments/P167_P173_computer_science_repositioning/src/audit173.py) · [依据](../slices-inverse-generation/archive/project/experiments/P167_P173_computer_science_repositioning/P173_Formal_Methods_Review.md) · [报告](../slices-inverse-generation/archive/project/experiments/P167_P173_computer_science_repositioning/P173_GO_STOP_Decision.md)。见原结论

STOP 本批第二创新点搜索，转论文定稿和导师确认。 九个方向 STOP，S03 INCONCLUSIVE，P172 未放行。成果可写为 C2 的精确定义、失败归因、整线瓶颈与结构级概率边界。只有取得强基线上的独立收益才重开。


#### P174-P179 · P174_P179_periodic_gain_graph_diffusion PGD-Diff 最终裁决

[目录](../slices-inverse-generation/archive/project/experiments/P174_P179_periodic_gain_graph_diffusion) · [代码](../slices-inverse-generation/archive/project/experiments/P174_P179_periodic_gain_graph_diffusion/src/core179.py) · [配置](../slices-inverse-generation/archive/project/experiments/P174_P179_periodic_gain_graph_diffusion/manifests) · [评价](../slices-inverse-generation/archive/project/experiments/P174_P179_periodic_gain_graph_diffusion/src/report179.py) · [依据](../slices-inverse-generation/archive/project/experiments/P174_P179_periodic_gain_graph_diffusion/P179_Literature_Novelty_Audit.md) · [报告](../slices-inverse-generation/archive/project/experiments/P174_P179_periodic_gain_graph_diffusion/P179_GO_STOP_Decision.md)。见原结论

1. 冻结真实 24,324 条无损通过，源端与后端两层有符号边定义明确。  
15. NOT_RUN，没有等 FLOPs 对比。  
IMPLEMENTATION_BLOCKED。 真实反向域未认证，P177/P178 为 NOT_RUN。当前可以写的是周期图建模的正确性、选规–遮蔽的形式化边界和冻结验证反例。尚未取得可部署的独立算法或同预算结构收益，因此不作为第二创新点放行。  
6. 原生单关系 DiGress 不足以表示；多通道适配可表示固定图表，质量充分性未实测。


#### P180-P184 · P180_P184_gauge_feasible_discrete_diffusion STOP

[目录](../slices-inverse-generation/archive/project/experiments/P180_P184_gauge_feasible_discrete_diffusion) · [代码](../slices-inverse-generation/archive/project/experiments/P180_P184_gauge_feasible_discrete_diffusion/src/model184.py) · [配置](../slices-inverse-generation/archive/project/experiments/P180_P184_gauge_feasible_discrete_diffusion/prereg.md) · [训练相关](../slices-inverse-generation/archive/project/experiments/P180_P184_gauge_feasible_discrete_diffusion/src/train184.py) · [评价](../slices-inverse-generation/archive/project/experiments/P180_P184_gauge_feasible_discrete_diffusion/src/analyze184.py) · [依据](../slices-inverse-generation/archive/project/experiments/P180_P184_gauge_feasible_discrete_diffusion/P184_Literature_Novelty_Audit.md) · [报告](../slices-inverse-generation/archive/project/experiments/P180_P184_gauge_feasible_discrete_diffusion/P184_GO_STOP_Decision.md)。见原结论

Gate 0 正确性通过。B6 在真实数据保有与 B5 完全相同的已验证样本路径，说明加速可以确信来自求解实现。反向约束比 B4 终端投影多通过部分候选，B6 对 B4 的合理 CIF 差 +5.27 pp，95% CI [+3.32, +7.62] pp，唯一合理率差 +4.69 pp，95% CI [+2.73, +7.03] pp。对 B1 的合理 CIF 差却为 -8.59 pp，95% CI [-14.84, -2.…  
两条学习曲线均完成 6,000 次训练更新。全队列 64 个新模型未见组成，每臂 512 个请求。验证预算选择 B1 8 步及 B2 32 步，匹配更新的曲线另列。等前向 FLOPs 与估计的共同时钟见 质量表。同组成几何差在 63 个可配对组成上计算，见同一张表。推理先过原生和 C2，然后用冻结的 P96，失败均保留在 512 分母中。


#### P185-P189 · P185_P189_periodic_multiedge_diffusion INCONCLUSIVE

[目录](../slices-inverse-generation/archive/project/experiments/P185_P189_periodic_multiedge_diffusion) · [代码](../slices-inverse-generation/archive/project/experiments/P185_P189_periodic_multiedge_diffusion/src/sample189.py) · [配置](../slices-inverse-generation/archive/project/experiments/P185_P189_periodic_multiedge_diffusion/prereg.md) · [训练相关](../slices-inverse-generation/archive/project/experiments/P185_P189_periodic_multiedge_diffusion/src/train189.py) · [评价](../slices-inverse-generation/archive/project/experiments/P185_P189_periodic_multiedge_diffusion/src/analyze189.py) · [依据](../slices-inverse-generation/archive/project/experiments/P185_P189_periodic_multiedge_diffusion/P189_Literature_Novelty_Audit.md) · [报告](../slices-inverse-generation/archive/project/experiments/P185_P189_periodic_multiedge_diffusion/P189_GO_STOP_Decision.md)。见原结论

Gate 0 在已实现定义域内通过。Gate 1 未放行，Gate 2 只有数学测试通过且模型部分 NOT_RUN。Gate 3 未通过。Gate 4、P188、公平 C2和双属性、AR-Diff、Confirmation 均 NOT_RUN。没有更改 C2 或 P96，也没有解封 P146 Final。  
- 周期组 vs iid 同架构的合理唯一 CIF 差 +1.37 pp，95% CI [-3.12, +5.86] pp。  
观察区间未同时满足 +3pp 与护栏，现有固定训练 Seed 的证据不足以确认实际增益。裁决限定本轮一次继续训练的网络、数据及推理预算。


#### P190-P194 · P190_P194_node_coverage_constrained_diffusion STOP — 当前基线的终端覆盖修复不放行

[目录](../slices-inverse-generation/archive/project/experiments/P190_P194_node_coverage_constrained_diffusion) · [代码](../slices-inverse-generation/archive/project/experiments/P190_P194_node_coverage_constrained_diffusion/src/audit190.py) · [配置](../slices-inverse-generation/archive/project/experiments/P190_P194_node_coverage_constrained_diffusion/prereg.md) · [评价](../slices-inverse-generation/archive/project/experiments/P190_P194_node_coverage_constrained_diffusion/src/audit190.py) · [依据](../slices-inverse-generation/archive/project/experiments/P190_P194_node_coverage_constrained_diffusion/P190_failure_attribution/P190_Strong_Baseline_Audit.md) · [报告](../slices-inverse-generation/archive/project/experiments/P190_P194_node_coverage_constrained_diffusion/P194/GO_STOP_Decision.md)。见原结论

P191 简单补边/度数/训练对照，P192 动态可行性和 CCSS 的模型试验不放行。本文裁决只涉及本协议所识别的失败修复空间。学习改变整个生成分布、使用更少逆步或缩短重建耗时须各自取得独立证据。不存在预先登记且通过的此类附加假设。附件最后一条在 §7.6 截断，后续 P193/P194 未取得可执行规格。总 GPU 用量 0。  
B3 的所有失败即使全部修复，合理率上限为 3.71 pp。限制为终端覆盖缺陷后，最宽松仅 1.17 pp 。B4 的覆盖收益上限为 2.93 pp ，同样小于 +3 pp。若修复零开销、覆盖缺陷全部转成新合理唯一 CIF，固定时长的最大相对产出增量分别是 1.48% 和 3.60% ，均小于 +10%。无需依赖成本外推才能作此停止判断。


#### P195-P199 · P195_P199_property_conditioned_diffusion P195–P199 结论

[目录](../slices-inverse-generation/archive/project/experiments/P195_P199_property_conditioned_diffusion) · [代码](../slices-inverse-generation/archive/project/experiments/P195_P199_property_conditioned_diffusion/src/analyze.py) · [配置](../slices-inverse-generation/archive/project/experiments/P195_P199_property_conditioned_diffusion/data/prereg.md) · [评价](../slices-inverse-generation/archive/project/experiments/P195_P199_property_conditioned_diffusion/src/analyze.py) · [依据](../slices-inverse-generation/archive/project/experiments/P195_P199_property_conditioned_diffusion/reports/P199_Literature_Novelty_Audit.md) · [报告](../slices-inverse-generation/archive/project/experiments/P195_P199_property_conditioned_diffusion/reports/P199_GO_STOP_Decision.md)。见原结论

【已直接核查】固定组成 Task A 的 RAW 合格唯一率，D1 51.56%，MatterGPT+C2 50.78%。自由组成 Task B 的 D3 57.03%，MatterGPT+C2 43.75%。每组 16 个目标、128 条请求。强基线同条件且共享评估。候选比较的 3pp 和 10% 门槛未转用于事后挑选基础模型。  
第二创新点暂不放行。普通双属性条件扩散和同条件 MatterGPT 对照均完成 Pilot。


#### P200-P205 · P200_P205_downstream_aware_composition_generation P205 下游成功率感知组成生成裁决

[目录](../slices-inverse-generation/archive/project/experiments/P200_P205_downstream_aware_composition_generation) · [代码](../slices-inverse-generation/archive/project/experiments/P200_P205_downstream_aware_composition_generation/src/eval200.py) · [配置](../slices-inverse-generation/archive/project/experiments/P200_P205_downstream_aware_composition_generation/data/prereg.md) · [评价](../slices-inverse-generation/archive/project/experiments/P200_P205_downstream_aware_composition_generation/src/eval200.py) · [依据](../slices-inverse-generation/archive/project/experiments/P200_P205_downstream_aware_composition_generation/P205_final_decision/P205_Literature_Novelty_Audit.md) · [报告](../slices-inverse-generation/archive/project/experiments/P200_P205_downstream_aware_composition_generation/P205_final_decision/P205_GO_STOP_Decision.md) · [复现](../slices-inverse-generation/archive/project/experiments/P200_P205_downstream_aware_composition_generation/P205_final_decision/P205_P197_Reproduction.md)。INCONCLUSIVE

- P201 固定图条件的独立组成响应，形成能 0.776 [0.451, 1.075] ，带隙 0.241 [-0.092, 0.606] 。这是终点参考模型的代理斜率。  
- 原生 D3 相对 MatterGPT+C2 的 32 新目标差 +3.12 [-2.73, 8.59] pp ；原 16 目标 256 条请求全部精确复放。  
INCONCLUSIVE，本轮不放行第二创新点。 原生两流程的新目标差区间含 0，P202 未解锁。


#### P206-P210 · P206_P210_downstream_distribution_guidance P208 放行

[目录](../slices-inverse-generation/archive/project/experiments/P206_P210_downstream_distribution_guidance) · [代码](../slices-inverse-generation/archive/project/experiments/P206_P210_downstream_distribution_guidance/src/train207.py) · [配置](../slices-inverse-generation/archive/project/experiments/P206_P210_downstream_distribution_guidance/data/prereg.md) · [训练相关](../slices-inverse-generation/archive/project/experiments/P206_P210_downstream_distribution_guidance/src/train207.py) · [评价](../slices-inverse-generation/archive/project/experiments/P206_P210_downstream_distribution_guidance/src/eval206.py) · [依据](../slices-inverse-generation/archive/project/experiments/P206_P210_downstream_distribution_guidance/reports/P210_Literature_Novelty_Audit.md) · [报告](../slices-inverse-generation/archive/project/experiments/P206_P210_downstream_distribution_guidance/reports/P208_GO_STOP_Decision.md)。见原结论

HOLD。冻结预测机制和探索性真实生成门按上文区分。


#### P216-P220 · P216_P220_ar_fixed_k2 裁决

[目录](../slices-inverse-generation/archive/project/experiments/P216_P220_ar_fixed_k2) · [代码](../slices-inverse-generation/archive/project/experiments/P216_P220_ar_fixed_k2/src/analyze_pilot.py) · [配置](../slices-inverse-generation/archive/project/experiments/P216_P220_ar_fixed_k2/manifests) · [评价](../slices-inverse-generation/archive/project/experiments/P216_P220_ar_fixed_k2/src/analyze_pilot.py) · [依据](../slices-inverse-generation/archive/project/experiments/P216_P220_ar_fixed_k2/P220_Literature_Novelty_Audit.md) · [报告](../slices-inverse-generation/archive/project/experiments/P216_P220_ar_fixed_k2/P220_GO_STOP_Decision.md)。见原结论

BUDGET_LIMITED（无可用空闲 H20） 。P216 源码审计和 P217 CPU 原型合同通过。2026-12-05 17:52（Asia/Shanghai）复核后，compute-1 和 compute-2 都有八张 H20 被进程占用。compute-2 已可访问，最少占用的 0 卡也有两个 CUDA 用户进程。按本轮空闲资源合同，P218 GPU Pilot、P219 正式确认、D4 组合和质量护栏验证全部为…  
资格状态尚未建立。不能从工程合同推出端到端收益，也不能将资源门写成算法的阴性结果。P157 已直接检验同前缀分支与独立采样，未建立等预算增量。因此只有新加的原目标参考保护与双目标偏移在同候选数及实测端到端同预算强对照下取得独立收益，并经质量护栏与独立目标确认，才能讨论第二创新点。当前只可报告为已实现的推理迁移原型。


#### P220-P224 · P220_P224_thesis_convergence P222 原创性裁决

[目录](../slices-inverse-generation/archive/project/experiments/P220_P224_thesis_convergence) · [代码](../slices-inverse-generation/archive/project/experiments/P220_P224_thesis_convergence/P220_Build_Matrix.py) · [配置](../slices-inverse-generation/archive/project/experiments/P220_P224_thesis_convergence/P220_P224_User_Protocol.md) · [依据](../slices-inverse-generation/archive/project/experiments/P220_P224_thesis_convergence/P222_C2_Novelty_Audit.md) · [报告](../slices-inverse-generation/archive/project/experiments/P220_P224_thesis_convergence/P222_GO_STOP_Decision.md)。见原结论

窄主张可写。 C2 的整策略计算机算法证据最强。MatterGen 路线的两项属于不同的推理操作，可以组织为两个方法章节。Fixed-K2 的等预算脉冲独立增量与 RC-NFGD 的等调用窗口净效应均未闭合，且两项都有直接先例。学位创新点能否认定须由导师和适用规章裁定。D4 保留系统身份。详见 主张矩阵。


#### P225-P246 · P225_P246_twenty_algorithm_discovery I01 INCONCLUSIVE

[目录](../slices-inverse-generation/archive/project/experiments/P225_P246_twenty_algorithm_discovery) · [代码](../slices-inverse-generation/archive/project/experiments/P225_P246_twenty_algorithm_discovery/src/evaluate_campaign.py) · [配置](../slices-inverse-generation/archive/project/experiments/P225_P246_twenty_algorithm_discovery/P225_shared_audit/prereg.md) · [评价](../slices-inverse-generation/archive/project/experiments/P225_P246_twenty_algorithm_discovery/src/evaluate_campaign.py) · [依据](../slices-inverse-generation/archive/project/experiments/P225_P246_twenty_algorithm_discovery/I01_umfar/Literature_Audit.md) · [报告](../slices-inverse-generation/archive/project/experiments/P225_P246_twenty_algorithm_discovery/I01_umfar/GO_STOP_Decision.md)。见原结论

边界。参考结构能做校准。生成域同结构的独立双标签和概率训练尚无本轮证据。  
【已直接核查】真实 CIF SHA 连接审计。  
【由数据推断】288 个原始 CIF 的 SHA、MP ID 与源表双值逐个相符。192 拟合、96 验证、0 失败。线性、Huber、MLP、加权均未达到双轴 +10% 改善门。外部 WBM 只可核查形成能。


#### P247-P250 · P247_P250_prefix_future_graph_prediction P249 NOT_RUN

[目录](../slices-inverse-generation/archive/project/experiments/P247_P250_prefix_future_graph_prediction) · [代码](../slices-inverse-generation/archive/project/experiments/P247_P250_prefix_future_graph_prediction/src/prefix_audit.py) · [配置](../slices-inverse-generation/archive/project/experiments/P247_P250_prefix_future_graph_prediction/prereg.md) · [评价](../slices-inverse-generation/archive/project/experiments/P247_P250_prefix_future_graph_prediction/src/prefix_audit.py) · [依据](../slices-inverse-generation/archive/project/experiments/P247_P250_prefix_future_graph_prediction/P250_independent_confirmation/P250_Literature_Novelty_Audit.md) · [报告](../slices-inverse-generation/archive/project/experiments/P247_P250_prefix_future_graph_prediction/P249_generation_validation/P249_GO_STOP_Decision.md) · [复现](../slices-inverse-generation/archive/project/experiments/P247_P250_prefix_future_graph_prediction/P250_independent_confirmation/P250_I16_Reproduction.md)。见原结论

P248 未启动，不解锁发现面板自由生成或 D4 对照。历史 P246 端点不归入这里。


#### P251-P255 · P251_P255_eaml_gco_discovery P254 NOT_RUN

[目录](../slices-inverse-generation/archive/project/experiments/P251_P255_eaml_gco_discovery) · [代码](../slices-inverse-generation/archive/project/experiments/P251_P255_eaml_gco_discovery/src/evaluate_eaml.py) · [配置](../slices-inverse-generation/archive/project/experiments/P251_P255_eaml_gco_discovery/prereg.md) · [评价](../slices-inverse-generation/archive/project/experiments/P251_P255_eaml_gco_discovery/src/evaluate_eaml.py) · [依据](../slices-inverse-generation/archive/project/experiments/P251_P255_eaml_gco_discovery/P255_final_decision/P255_Literature_Novelty_Audit.md) · [报告](../slices-inverse-generation/archive/project/experiments/P251_P255_eaml_gco_discovery/P254_gco_training/P254_GO_STOP_Decision.md)。见原结论

P253 的真实生成梯度冲突门为 STOP，无稳定冲突供协调。G0–G5 的协调训练、与 GradNorm/PCGrad 的实测效益、自由生成及代理均未运行。仅 P253 完成共同任务定义暖机。


#### P256-P260 · P256_P260_apcl_teacher_distillation SECOND_CONTRIBUTION_NOT_FOUND

[目录](../slices-inverse-generation/archive/project/experiments/P256_P260_apcl_teacher_distillation) · [代码](../slices-inverse-generation/archive/project/experiments/P256_P260_apcl_teacher_distillation/src/eval260.py) · [配置](../slices-inverse-generation/archive/project/experiments/P256_P260_apcl_teacher_distillation/prereg.md) · [评价](../slices-inverse-generation/archive/project/experiments/P256_P260_apcl_teacher_distillation/src/eval260.py) · [依据](../slices-inverse-generation/archive/project/experiments/P256_P260_apcl_teacher_distillation/P260_final_decision/P260_Literature_Novelty_Audit.md) · [报告](../slices-inverse-generation/archive/project/experiments/P256_P260_apcl_teacher_distillation/P260_final_decision/P260_GO_STOP_Decision.md) · [复现](../slices-inverse-generation/archive/project/experiments/P256_P260_apcl_teacher_distillation/P260_final_decision/P260_I13_Reproduction.md)。见原结论

APCL：STOP。 A5 相对等 Token MLE 得到 +0.00 pp 合理唯一产出差，95% CI [-3.12, +3.12] pp。相对约等 FLOPs MLE 得到 -2.08 pp，95% CI [-5.21, +0.00] pp。相对纯合法 I13 的形成能代理命中差为 +4.17 pp，95% CI [-5.21, +14.58] pp。联合预注册条件未通过。


#### P268-P290 · P268_P290_constrained_generation_second_contribution SECOND_CONTRIBUTION_NOT_FOUND

[目录](../slices-inverse-generation/archive/project/experiments/P268_P290_constrained_generation_second_contribution) · [代码](../slices-inverse-generation/archive/project/experiments/P268_P290_constrained_generation_second_contribution/src/report290.py) · [配置](../slices-inverse-generation/archive/project/experiments/P268_P290_constrained_generation_second_contribution/manifests) · [评价](../slices-inverse-generation/archive/project/experiments/P268_P290_constrained_generation_second_contribution/src/report290.py) · [依据](../slices-inverse-generation/archive/project/experiments/P268_P290_constrained_generation_second_contribution/P290_final_report/P290_System_Baseline.md) · [报告](../slices-inverse-generation/archive/project/experiments/P268_P290_constrained_generation_second_contribution/P290_final_report/P290_GO_STOP_Decision.md)。见原结论

- 生成质量。真实 I04 三臂 witness 3/4 合理、0/4 联合代理命中; random_edit 2/4 合理、0/4 联合代理命中; full_resample 4/4 合理、1/4 联合代理命中。四个失败初值和不同计算量不足以支持等预算优势。  
- 可靠性。I18 在预注册留出相对简易基线有效，强固定交叉模板在第 16 次追平；I17 只证一致性覆盖，I19 验证证书更慢。I20 数据无法认证 10% 假拒上界。  
20 项均有实际 CPU 先导、已有真实记录上的诊断或硬件阻断证据。裁决分布为 7 STOP、6 INCONCLUSIVE、6 BUDGET_LIMITED、1 DATA_BLOCKED，GO 为 0。C2 仍为第一创新点，D4 放在系统模块。


#### P291-P313 · P291_P313_new_twenty_directions SECOND_CONTRIBUTION_NOT_FOUND

[目录](../slices-inverse-generation/archive/project/experiments/P291_P313_new_twenty_directions) · [代码](../slices-inverse-generation/archive/project/experiments/P291_P313_new_twenty_directions/src/model_pilots.py) · [配置](../slices-inverse-generation/archive/project/experiments/P291_P313_new_twenty_directions/manifests) · [依据](../slices-inverse-generation/archive/project/experiments/P291_P313_new_twenty_directions/P313_final_report/P313_Literature_Audit.md) · [报告](../slices-inverse-generation/archive/project/experiments/P291_P313_new_twenty_directions/P313_final_report/P313_GO_STOP_Decision.md)。见原结论

1. 独立机制。J14 的周期端点下界可向量化，J06 的低成本 mask/概率执行可拆分，皆有经典技术前驱。J09 为 PolyGraph 机制重复。  
2. 最强对照。J06 对无排序 Torch 的算子收益已实测。同序 Triton 对照在两次 SSH 握手失败之后完成。 J14 对冻结优化 scalar 可复现，原生应用完整路径证据未完成。  
20 个新增方向均完成最低先导。裁决是 11 STOP、4 INCONCLUSIVE、2 CONDITIONAL GO、3 ENGINEERING_ONLY。CONDITIONAL GO 仅允许将 J06、J14 作为后续工程/瓶颈补证，尚没有论文第二创新点。I07 补完真实 H20，另记成本。其它五个 P290 GPU 待测方向保留原判定。


#### P314-P337 · P314_P337_p96_reconstruction_optimization 阶段裁决

[目录](../slices-inverse-generation/archive/project/experiments/P314_P337_p96_reconstruction_optimization) · [代码](../slices-inverse-generation/archive/project/experiments/P314_P337_p96_reconstruction_optimization/src/test_ordered_tree.py) · [配置](../slices-inverse-generation/archive/project/experiments/P314_P337_p96_reconstruction_optimization/manifests) · [评价](../slices-inverse-generation/archive/project/experiments/P314_P337_p96_reconstruction_optimization/src/test_ordered_tree.py) · [依据](../slices-inverse-generation/archive/project/experiments/P314_P337_p96_reconstruction_optimization/P337_final_report/P337_Literature_Novelty_Audit.md) · [报告](../slices-inverse-generation/archive/project/experiments/P314_P337_p96_reconstruction_optimization/P317_direction_01/GO_STOP_Decision.md)。见原结论

阶段裁决  
CONDITIONAL_GO 。开发集 62/62 坐标逐位一致。36 个留出请求全臂完成，26 个成功 CIF 身份一致，状态、几何诊断和已记录原生求解器目标调用数均 36/36 一致。累计耗时 248.21→198.29s，减少 20.11%（95% CI 13.81% 至 26.97%）。P6 稠密子程序速度区间重叠，8 条 CIF 身份不同，1 条状态改变。仅放行到工程候选。


#### P338-P342 · P338_P342_p96_dependency_solver_optimization P341 裁决

[目录](../slices-inverse-generation/archive/project/experiments/P338_P342_p96_dependency_solver_optimization) · [代码](../slices-inverse-generation/archive/project/experiments/P338_P342_p96_dependency_solver_optimization/src/replay.py) · [配置](../slices-inverse-generation/archive/project/experiments/P338_P342_p96_dependency_solver_optimization/manifests) · [评价](../slices-inverse-generation/archive/project/experiments/P338_P342_p96_dependency_solver_optimization/src/replay.py) · [依据](../slices-inverse-generation/archive/project/experiments/P338_P342_p96_dependency_solver_optimization/P338_d01_p6_fair_comparison/P338_Fair_Baseline_Protocol.md) · [报告](../slices-inverse-generation/archive/project/experiments/P338_P342_p96_dependency_solver_optimization/P341_new_algorithm_pilot/P341_GO_STOP_Decision.md)。见原结论

STOP 独立增量。 相对 D01+sparse 的完整重建降时 -3.14%（95% CI -19.71% 至 9.23%）；相对 D01 为 -1.00%（95% CI -19.46% 至 12.51%）；相对 P6 稠密路径为 -3.99%（95% CI -11.80% 至 2.28%）。同样产出 6 份成功 CIF。未达到预先约定的收益和区间门，已有稀疏评价和精确缓存也覆盖主要机制。


#### P343-P347 · P343_P347_gfnff_gradient_solver_discovery P343 裁决

[目录](../slices-inverse-generation/archive/project/experiments/P343_P347_gfnff_gradient_solver_discovery) · [代码](../slices-inverse-generation/archive/project/experiments/P343_P347_gfnff_gradient_solver_discovery/src/check_delivery.py) · [配置](../slices-inverse-generation/archive/project/experiments/P343_P347_gfnff_gradient_solver_discovery/manifests) · [评价](../slices-inverse-generation/archive/project/experiments/P343_P347_gfnff_gradient_solver_discovery/src/check_delivery.py) · [依据](../slices-inverse-generation/archive/project/experiments/P343_P347_gfnff_gradient_solver_discovery/P347_final_confirmation/P347_Literature_Novelty_Audit.md) · [报告](../slices-inverse-generation/archive/project/experiments/P343_P347_gfnff_gradient_solver_discovery/P343_gfnff_source_audit/P343_GO_STOP_Decision.md)。见原结论

P343 裁决  
GO 到 CPU 数值剖析。阶段 1 直接复用 GFN 的解析力无法形成 Stage2 梯度加速。Stage2 已有 P6，新的可行性必须在同一目标、同一盒和强基线下测。现成的独立 GFN 联合接口只作接口核对。


#### P348-P352 · P348_P352_structure_aware_differentiation P351 真实集成裁决

[目录](../slices-inverse-generation/archive/project/experiments/P348_P352_structure_aware_differentiation) · [代码](../slices-inverse-generation/archive/project/experiments/P348_P352_structure_aware_differentiation/src/audit348.py) · [配置](../slices-inverse-generation/archive/project/experiments/P348_P352_structure_aware_differentiation/manifests) · [评价](../slices-inverse-generation/archive/project/experiments/P348_P352_structure_aware_differentiation/src/audit348.py) · [依据](../slices-inverse-generation/archive/project/experiments/P348_P352_structure_aware_differentiation/P352_independent_confirmation/P352_Literature_Novelty_Audit.md) · [报告](../slices-inverse-generation/archive/project/experiments/P348_P352_structure_aware_differentiation/P351_lbfgsb_integration/P351_GO_STOP_Decision.md)。见原结论

有序批次 B6：ENGINEERING_ONLY。 真 P96 八个实际臂，每臂同一 12 条。B3 因完全冲突图不适用，B8 和 B6 同一预先选定方案。五种导数均使用原生标量目标；B9 是已有 P6 解析梯度加原生 f 的强对照。B6 对 D01 的完整时间降 10.12%（95% CI -7.61% 至 21.50%），Stage2 降 40.07%（95% CI -29.48% 至 56.12%）。对 P6 稠密路径全…  
SciPy joint 签名始终以同一 p 向量计算 f/g，内部 nfev 是一次组合调用。原生前向基线已有基点缓存。逻辑 F 每扰动计一，完整统计不同于接口计数。各臂原盒、目标、maxiter、m、factr、pgtol、maxls、maxfun 预算配置和 90s 超时相同。实际如触发不同计费须独立失败，不计加速。本轮请求均保留。GPU 0。


#### P353-P357 · P353_P357_gfnff_nequip_optimization P357 裁决

[目录](../slices-inverse-generation/archive/project/experiments/P353_P357_gfnff_nequip_optimization) · [代码](../slices-inverse-generation/archive/project/experiments/P353_P357_gfnff_nequip_optimization/src/directions_report.py) · [配置](../slices-inverse-generation/archive/project/experiments/P353_P357_gfnff_nequip_optimization/manifests) · [评价](../slices-inverse-generation/archive/project/experiments/P353_P357_gfnff_nequip_optimization/src/directions_report.py) · [依据](../slices-inverse-generation/archive/project/experiments/P353_P357_gfnff_nequip_optimization/P355_twenty_algorithm_directions/P355_Literature_Audit.md) · [报告](../slices-inverse-generation/archive/project/experiments/P353_P357_gfnff_nequip_optimization/P357_independent_confirmation/P357_GO_STOP_Decision.md)。见原结论

P357 裁决  
SECOND_CONTRIBUTION_NOT_FOUND。 20 项在真实历史输入或其实际计时记录上完成首检。15 项停止，5 项工程归档。Q11 的路径在真实分量筛查中零次适用，Q19 只做真实时长的轨迹重放。仅 Q06 进入完整开发 Pilot，原生身份和状态严格一致 12/12。完整 P96 降时 -2.66%（95% CI -7.69% 至 +0.99%），GFN 阶段降时 -2.19%（95% CI -6.22% …


#### P358-P362 · P358_P362_nequip_equivariant_compute_optimization P361 裁决

[目录](../slices-inverse-generation/archive/project/experiments/P358_P362_nequip_equivariant_compute_optimization) · [代码](../slices-inverse-generation/archive/project/experiments/P358_P362_nequip_equivariant_compute_optimization/src/model_pilots360.py) · [配置](../slices-inverse-generation/archive/project/experiments/P358_P362_nequip_equivariant_compute_optimization/manifests) · [评价](../slices-inverse-generation/archive/project/experiments/P358_P362_nequip_equivariant_compute_optimization/src/report358.py) · [依据](../slices-inverse-generation/archive/project/experiments/P358_P362_nequip_equivariant_compute_optimization/P359_twenty_algorithm_directions/P359_Literature_Audit.md) · [报告](../slices-inverse-generation/archive/project/experiments/P358_P362_nequip_equivariant_compute_optimization/P361_full_p96_confirmation/P361_GO_STOP_Decision.md)。见原结论

未放行实际新方法。B0、D01、D01 加保序 FP64 批量差分均完成，采用 20,000 次结构级分层配对 bootstrap。新 NequIP 方法的模型耗时不会被记进历史 P96 基线或包装为全程收益。


#### P363-P370 · P363_P370_historical_reassessment P369 最终裁决

[目录](../slices-inverse-generation/archive/project/experiments/P363_P370_historical_reassessment) · [代码](../slices-inverse-generation/archive/project/experiments/P363_P370_historical_reassessment/src/archive_pilots.py) · [配置](../slices-inverse-generation/archive/project/experiments/P363_P370_historical_reassessment/manifests) · [依据](../slices-inverse-generation/archive/project/experiments/P363_P370_historical_reassessment/P370_Literature_Novelty_Audit.md) · [报告](../slices-inverse-generation/archive/project/experiments/P363_P370_historical_reassessment/P370_GO_STOP_Decision.md)。见原结论

- B6 工程确认通过。 P352 旧 64 清单 SHA 通过，本轮审核的旧运行身份与清单无交叠。P96 相对 D01 全程降时 7.51%（结构配对 bootstrap 95% CI 1.76%–12.57%）。有序批保持 64/64 严格配对收据和 49/49 写出 CIF 字节。P6 稠密构造只在 54/64 严格匹配。普通 NumPy 批局部更快且只在 31/64 完全符合严格合同，无法作为同语义的部署替代。工程收益…  
CONDITIONAL GO · 保序 FP64 工程收益获独立确认。第二独立算法贡献暂未放行。  
- B11 定向深化 INCONCLUSIVE。 最大估计工作数组从 7,371,360 到 523,000 bytes（−92.90%），64/64 严格配对通过。完整墙钟降时 +0.05%（95% CI −9.47% 至 +8.68%），未达到预写的最多放慢 5% 的墙钟门。进程 RSS 峰值没有相应下降证据。保持 B6 作为工程参照。


#### P371-P375 · P371_P375_historical_mtp_reassessment P372 决定

[目录](../slices-inverse-generation/archive/project/experiments/P371_P375_historical_mtp_reassessment) · [代码](../slices-inverse-generation/archive/project/experiments/P371_P375_historical_mtp_reassessment/src/additional_budget_audit.py) · [配置](../slices-inverse-generation/archive/project/experiments/P371_P375_historical_mtp_reassessment/manifests) · [评价](../slices-inverse-generation/archive/project/experiments/P371_P375_historical_mtp_reassessment/src/additional_budget_audit.py) · [依据](../slices-inverse-generation/archive/project/experiments/P371_P375_historical_mtp_reassessment/P373_MTP_Related_Work.md) · [报告](../slices-inverse-generation/archive/project/experiments/P371_P375_historical_mtp_reassessment/P372_GO_STOP_Decision.md)。CONDITIONAL GO

CONDITIONAL GO。重开增量假设，保留旧裁决。 最优先检验 MTP 分支软监督。PRA 低成本端点读出、PEAR 约束块执行、按重建工作量调度、失败见证路由和按需数值中间量均有各自的前置条件。优先重开的谱系  
原样 AdaMTP 熵选位、FixedCoverage、EA1 交换标签和 P55 压力权重不再进入正式训练。FixedCoverage 的三 Seed 未确认和 P47/P48/P55 的特定阴性不能外推到全部分支监督。缺资产、接口、独立对照和样本的表达一律保留为对应的证据缺口。历史重新分类


#### P376-P380 · P376_P380_m01_two_step_marginal_supervision P380 最终裁决

[目录](../slices-inverse-generation/archive/project/experiments/P376_P380_m01_two_step_marginal_supervision) · [代码](../slices-inverse-generation/archive/project/experiments/P376_P380_m01_two_step_marginal_supervision/src/check_split_identity.py) · [配置](../slices-inverse-generation/archive/project/experiments/P376_P380_m01_two_step_marginal_supervision/manifests) · [评价](../slices-inverse-generation/archive/project/experiments/P376_P380_m01_two_step_marginal_supervision/src/check_split_identity.py) · [依据](../slices-inverse-generation/archive/project/experiments/P376_P380_m01_two_step_marginal_supervision/P380_Literature_Novelty_Audit.md) · [报告](../slices-inverse-generation/archive/project/experiments/P376_P380_m01_two_step_marginal_supervision/P380_GO_STOP_Decision.md)。INCONCLUSIVE

INCONCLUSIVE。当前 M01 监督合同停止进入训练和生成。 冻结 P376 金标签或概率准入未通过。header -10.21 pp。 此结论限制在当前冻结 Teacher、温度、合法分布与训练前 Gold 保护门。未运行学生训练、C0/C2 自由生成、CIF 重构及 D4，无法判断 M01 的真实结构产出。当前无证据提交为论文第二创新点。  
保留冻结 C2、D4、D01、有序 FP64 及历史 K2 对照。后续优先 S01 真实异构调度对照，次选 R02 独立失败修复。若保留 M01 作方法研究，只可将锚定真实标签的监督另立新合同，在新开发前缀重验，不能放宽本轮阈值追溯放行。若成功，再以等时/等曝光对照分析新增机制。当前不进入三 Seed。


#### P381-P386 · P381_P386_workload_aware_heterogeneous_scheduling P386 最终裁决

[目录](../slices-inverse-generation/archive/project/experiments/P381_P386_workload_aware_heterogeneous_scheduling) · [代码](../slices-inverse-generation/archive/project/experiments/P381_P386_workload_aware_heterogeneous_scheduling/src/analyze_runs.py) · [配置](../slices-inverse-generation/archive/project/experiments/P381_P386_workload_aware_heterogeneous_scheduling/manifests) · [评价](../slices-inverse-generation/archive/project/experiments/P381_P386_workload_aware_heterogeneous_scheduling/src/analyze_runs.py) · [依据](../slices-inverse-generation/archive/project/experiments/P381_P386_workload_aware_heterogeneous_scheduling/P386_Literature_Novelty_Audit.md) · [报告](../slices-inverse-generation/archive/project/experiments/P381_P386_workload_aware_heterogeneous_scheduling/P386_GO_STOP_Decision.md)。STOP

结果一致性 全部通过。严格一致 862/862 个任务回执，有 CIF 的任务 574 个。状态计数为 {'INVALID_STRUCTURE': 142, 'PARAMETERIZED_FAMILY': 146, 'UNIQUE_CIF': 574}，含 0 个超时。进程聚合峰值 RSS 最高 4.67 GiB，平均每批做派工选择的墙钟占比 0.17%。 本次使用固定 P96 的 CPU 多阶段异步执行。GPU 阶段为 HA…  
STOP。 固定 CPU 工作负载和当前策略下，未达到预设的 5% 端到端收益门。 共 75 批真实执行，其中暖态 40 批、冷态 8 批。资源消融/压力/工作负载 27 批。相对最强暖态基线 B5，完整批降时为 -2.15%（95% 区间 -7.03% 至 +2.65%），合理唯一 CIF/min 变化为 -1.83%（95% 区间 -5.31% 至 +1.73%）。S01 在四种开发负载子集中的 1/4 优于 LPT。 P…


#### P387-P395 · P387_P395_algorithm_combination_discovery P395 定案

[目录](../slices-inverse-generation/archive/project/experiments/P387_P395_algorithm_combination_discovery) · [代码](../slices-inverse-generation/archive/project/experiments/P387_P395_algorithm_combination_discovery/src/compare_combinations.py) · [配置](../slices-inverse-generation/archive/project/experiments/P387_P395_algorithm_combination_discovery/manifests) · [评价](../slices-inverse-generation/archive/project/experiments/P387_P395_algorithm_combination_discovery/src/compare_combinations.py) · [依据](../slices-inverse-generation/archive/project/experiments/P387_P395_algorithm_combination_discovery/P395_Literature_Novelty_Audit.md) · [报告](../slices-inverse-generation/archive/project/experiments/P387_P395_algorithm_combination_discovery/P395_GO_STOP_Decision.md)。见原结论

没有第二创新点通过。本轮组合扩验 STOP，C+D4 保留探索证据。  
MLE:P113-test-9301-cif_0137-7：D01 实际目标函数值 15022，STOP: TOTAL NO. OF F,G EVALUATIONS EXCEEDS LIMIT。ordered_c 实际值 15318，CONVERGENCE: RELATIVE REDUCTION OF F = FACTR EPSMCH。两臂均输出 CIF，但 CIF 哈希、终态及末态力不同。复跑回执 [('B1', True,…


#### P396-P400 · P396_P400_final_second_contribution_validation P400 裁决

[目录](../slices-inverse-generation/archive/project/experiments/P396_P400_final_second_contribution_validation) · [代码](../slices-inverse-generation/archive/project/experiments/P396_P400_final_second_contribution_validation/src/run400.py) · [配置](../slices-inverse-generation/archive/project/experiments/P396_P400_final_second_contribution_validation/manifests) · [评价](../slices-inverse-generation/archive/project/experiments/P396_P400_final_second_contribution_validation/src/check_p396.py) · [依据](../slices-inverse-generation/archive/project/experiments/P396_P400_final_second_contribution_validation/P400_Literature_Comparison.md) · [报告](../slices-inverse-generation/archive/project/experiments/P396_P400_final_second_contribution_validation/P400_GO_STOP_Decision.md)。见原结论

P400 裁决  
ALGORITHM_CONTRIBUTION · 建议正式将 B 作为第二创新点。 P396 取证并修正旧 1/110 边界。B 数值/预算修正后，30 新组成完整 P96 降时 12.01%，95% CI [5.83%, 17.56%]，严格物理预算 10.27%，95% CI [5.42%, 14.07%]，轻观测 14.04%，95% CI [4.05%, 21.98%]。P398 对强随机恢复+重抽尚无可重复新增产出，…


#### P401-P406 · P401_P406_ordered_fp64_algorithm_refinement P401–P406 最终交付

[目录](../slices-inverse-generation/archive/project/experiments/P401_P406_ordered_fp64_algorithm_refinement) · [代码](../slices-inverse-generation/archive/project/experiments/P401_P406_ordered_fp64_algorithm_refinement/src/kernel.py) · [配置](../slices-inverse-generation/archive/project/experiments/P401_P406_ordered_fp64_algorithm_refinement/manifests) · [评价](../slices-inverse-generation/archive/project/experiments/P401_P406_ordered_fp64_algorithm_refinement/src/analyze.py) · [依据](../slices-inverse-generation/archive/project/experiments/P401_P406_ordered_fp64_algorithm_refinement/P406_final_algorithm_and_thesis/P406_Literature_Comparison.md) · [报告](../slices-inverse-generation/archive/project/experiments/P401_P406_ordered_fp64_algorithm_refinement/P406_README.md) · [复现](../slices-inverse-generation/archive/project/experiments/P401_P406_ordered_fp64_algorithm_refinement/manifests/reproduction_and_scope.md)。GO (P406 original ordered kernel only)

GO，B3（P400 原始保序内核与全批配置）。 已使用 24 个新开发组成和 58 个新独立确认组成。P402 PASS，P403 PASS。m512 通过开发门进入独立验证。相对 B3 的降时 A 为 0.59% [-2.09%, 3.30%]，B 为 0.44% [-2.53%, 3.65%]。未通过独立增益门，保留为选配。本轮 0 GPU·h。


#### P407-P410 · P407_P410_final_system_integration_and_thesis_freeze 最终实验结果

[目录](../slices-inverse-generation/archive/project/experiments/P407_P410_final_system_integration_and_thesis_freeze) · [代码](../slices-inverse-generation/archive/project/experiments/P407_P410_final_system_integration_and_thesis_freeze/src/kernel.py) · [配置](../slices-inverse-generation/archive/project/experiments/P407_P410_final_system_integration_and_thesis_freeze/manifests) · [评价](../slices-inverse-generation/archive/project/experiments/P407_P410_final_system_integration_and_thesis_freeze/src/analyze.py) · [依据](../slices-inverse-generation/archive/project/experiments/P407_P410_final_system_integration_and_thesis_freeze/P410_final_thesis_experiments/P410_Literature_Comparison.md) · [报告](../slices-inverse-generation/archive/project/experiments/P407_P410_final_system_integration_and_thesis_freeze/P410_final_thesis_experiments/P410_Final_Experiment_Summary.md) · [复现](../slices-inverse-generation/archive/project/experiments/P407_P410_final_system_integration_and_thesis_freeze/P410_final_thesis_experiments/P410_Reproduction_Guide.md)。joint throughput below original; read P410

最终实验结果  
- C2 在 D01 下 RAW 合理 CIF 率变化 +24.48 pp（95% CI [+17.97, +31.51]）；在 B3 下 +24.48 pp（95% CI [+17.97, +31.51]）。  
CONDITIONAL_GO。两项冻结贡献分别为 C2 与 B3，D4 作为固定系统模块。


#### P411-P415 · P411_P415_B3_adaptive_D4_joint_optimization STOP · 保留原 B3

[目录](../slices-inverse-generation/archive/project/experiments/P411_P415_B3_adaptive_D4_joint_optimization) · [代码](../slices-inverse-generation/archive/project/experiments/P411_P415_B3_adaptive_D4_joint_optimization/src/kernel.py) · [配置](../slices-inverse-generation/archive/project/experiments/P411_P415_B3_adaptive_D4_joint_optimization/manifests) · [评价](../slices-inverse-generation/archive/project/experiments/P411_P415_B3_adaptive_D4_joint_optimization/src/analysis.py) · [依据](../slices-inverse-generation/archive/project/experiments/P411_P415_B3_adaptive_D4_joint_optimization/P415_final_contribution_decision/P415_Literature_Comparison.md) · [报告](../slices-inverse-generation/archive/project/experiments/P411_P415_B3_adaptive_D4_joint_optimization/P415_final_contribution_decision/P415_GO_STOP_Decision.md)。见原结论

理论 Oracle-Cost 对 C2 有 91/96 可行池，不可行池回退全量后，P96 服务时间的可节省上界为 58.17%。这个上界说明问题仍有真实可优化空间。  
实际策略未清除质量门。前 7 是最接近过线的简单对照，服务降时 11.14%，多样性相对变化 -3.39%（95% CI [-6.59%, 0.57%]）。非劣界是 −5%。首次得到三类的 E1 服务下降 55.14%，多样性却变化 -24.79%。按相同 E1 停止，SPT 和 R9 在 152 秒均为 268 个。加外层预测预算的 R9B 在相同 E3 下的产出为 134，R9 为 151。重放中没有证据支持新增机制超过强…


#### P416-P437 · P416_P437_b3_algorithm_enhancement_discovery ENGINEERING_ONLY

[目录](../slices-inverse-generation/archive/project/experiments/P416_P437_b3_algorithm_enhancement_discovery) · [代码](../slices-inverse-generation/archive/project/experiments/P416_P437_b3_algorithm_enhancement_discovery/src/accuracy_audit.py) · [配置](../slices-inverse-generation/archive/project/experiments/P416_P437_b3_algorithm_enhancement_discovery/manifests) · [评价](../slices-inverse-generation/archive/project/experiments/P416_P437_b3_algorithm_enhancement_discovery/src/accuracy_audit.py) · [依据](../slices-inverse-generation/archive/project/experiments/P416_P437_b3_algorithm_enhancement_discovery/manifests/literature_access_addendum.md) · [报告](../slices-inverse-generation/archive/project/experiments/P416_P437_b3_algorithm_enhancement_discovery/P433_B17_jit_aot/P433_B17_GO_STOP.md) · [复现](../slices-inverse-generation/archive/project/experiments/P416_P437_b3_algorithm_enhancement_discovery/P426_B10_reproducible_reduction/P426_B10_Reproducible_Reduction.md)。见原结论

ENGINEERING_ONLY  
12/12 状态目标和梯度逐位一致，相对对照最快配置中位局部降时 +7.13%。


#### P438-P442 · P438_P442_b3_execution_optimization P442 INCONCLUSIVE

[目录](../slices-inverse-generation/archive/project/experiments/P438_P442_b3_execution_optimization) · [代码](../slices-inverse-generation/archive/project/experiments/P438_P442_b3_execution_optimization/reproduction/check_delivery.py) · [配置](../slices-inverse-generation/archive/project/experiments/P438_P442_b3_execution_optimization/manifests) · [评价](../slices-inverse-generation/archive/project/experiments/P438_P442_b3_execution_optimization/reproduction/check_delivery.py) · [报告](../slices-inverse-generation/archive/project/experiments/P438_P442_b3_execution_optimization/P442_GO_STOP_Decision.md)。见原结论

P442 INCONCLUSIVE  
没有试验配置同时达到两个完整 P96 合同的 3% 降时、区间下界大于零、核秒与一致性要求。20 对开发和 30 对独立确认均未启动。保留原始 B3。  
P438–P441 共 240 个纳入统计的完整 P96 调用，共 174/174 个比较配对满足求解与证据合同。P440 的第一回合 BLAS4 段错误和之前完成的 2 次调用单独保留，不能用于新的均衡配对。失败和未启动项均登记。分阶段报告保存原始结果和数值差异。


#### P443-P445 · P443_P445_final_repository_audit P444 PARTIAL

[目录](../slices-inverse-generation/archive/project/experiments/P443_P445_final_repository_audit) · [代码](../slices-inverse-generation/archive/project/experiments/P443_P445_final_repository_audit/scripts/frozen_generation.py) · [报告](../slices-inverse-generation/archive/project/experiments/P443_P445_final_repository_audit/P444_GO_STOP_Decision.md)。见原结论

公开代码、真实权重恢复、原算法边界检查和论文图表重建通过。端到端公开复现以冻结 NequIP、ALIGNN 和正式原始数据资产可取得为条件。全量正式结果未重跑。干净环境日志保留初始化、归档修复与重建范围。


## 其他探索


#### GPU_RECON_4090 · GPU_RECON_4090 第二创新点裁决

[目录](../work/innovation-research/experiments/GPU_RECON_4090) · [代码](../work/innovation-research/experiments/GPU_RECON_4090/source/generate.py) · [配置](../work/innovation-research/experiments/GPU_RECON_4090/Independent_Confirmation_Protocol.md) · [评价](../work/innovation-research/experiments/GPU_RECON_4090/source/benchmark_nequip_batch.py) · [依据](../work/innovation-research/experiments/GPU_RECON_4090/GPU_RECON_Baseline_Profile.md) · [报告](../work/innovation-research/experiments/GPU_RECON_4090/Final_Second_Innovation_Decision.md) · [复现](../work/innovation-research/experiments/GPU_RECON_4090/TorchSim_Reproduction_Report.md)。见原结论

RETAIN_B3。 本轮未达到替换或升级 B3 的正式增量证据。论文正式继续使用已冻结的 C2、B3 和 D4。P406 的位级合同保留。本轮未开启独立确认。  
- 批处理力扫描包含 105 次计时。16 槽分桶相对同容量固定批墙钟少 0.82%，Torch 峰值分配少 31.2%。分桶末态双向匹配为 32/32。Stage 2 FP64 算子展示真实 GPU 并行性。代表性 FP64 批量求解有 3/24 例原目标高于 CPU 解析 TRF 的相对阈值。冻结 P96 端点使用 GPU 解的审计有 12 例，1 例不匹配或无可交付 CIF。  
- G01 完成 105 条真实生成、冻结几何与 D4 流程，得到 91 份合理 CIF、85 份合理唯一 CIF。串行 CPU P96 中 B3 Stage 2 占 5.7%，理想零成本对这一部分完整串行重建的上限为 1.061×。


#### N14_deep_4090 · N14_deep_4090 N14-DEEP 最终裁决

[目录](../work/innovation-research/experiments/N14_deep_4090) · [代码](../work/innovation-research/experiments/N14_deep_4090/source/train_controllers.py) · [配置](../work/innovation-research/experiments/N14_deep_4090/N14_A_H_Method_Design.md) · [训练相关](../work/innovation-research/experiments/N14_deep_4090/source/train_controllers.py) · [评价](../work/innovation-research/experiments/N14_deep_4090/source/replay.py) · [报告](../work/innovation-research/experiments/N14_deep_4090/Final_Second_Innovation_Decision.md)。见原结论

RETAIN_B3。 继续采用冻结 C2+B3，原论文 R2 和上一轮裁决经校验保留。  
旧 N14 的 2.03% 领先没有对应的 Stage 2 钩子收益，同样只有 5 个旧成功组成出现签名改变，回退均为 4 次。本轮的新开发对照中有 17/40 个组成出现切换，局部有实际导数省时，但尚需完整闭环来验证收益转换。三个模型各三训练种子的实际结果显示 Transformer 的闭环推理慢于 MLP 与 GRU，模型没有超过最强规则及成熟参照。  
本轮实际 GPU 进程累计占用 48.86 秒（0.0136 GPU·小时），CPU 可核对合计 16174.5 核秒，包括反事实轨迹、CPU 预处理、模型、真实 P96、失败及回退。环境整备等未单独计量项目不列入精确总和。完整 Alex-20 原始副本仍缺认证，已留存项目按组成与结构身份划分和外部准入限定。


#### 236-fixed · innovation2-236-fixed 第 236 项固定调度复验

[目录](../work/innovation-research/experiments/innovation2-236-fixed) · [代码](../work/innovation-research/experiments/innovation2-236-fixed/src/run_plan.py) · [配置](../work/innovation-research/experiments/innovation2-236-fixed/config) · [评价](../work/innovation-research/experiments/innovation2-236-fixed/src/audit.py) · [报告](../work/innovation-research/experiments/innovation2-236-fixed/reports/fixed236.md) · [复现](../work/innovation-research/experiments/innovation2-236-fixed/reports/reproduction.md)。见原结论

未通过每区组双基线 10% 门槛。


#### attention-short · innovation2-attention-short 短上下文 FP32 注意力的 MatterGPT 在线验证

[目录](../work/innovation-research/experiments/innovation2-attention-short) · [代码](../work/innovation-research/experiments/innovation2-attention-short/src/run_plan.py) · [配置](../work/innovation-research/experiments/innovation2-attention-short/config) · [评价](../work/innovation-research/experiments/innovation2-attention-short/src/analyze.py) · [报告](../work/innovation-research/experiments/innovation2-attention-short/reports/attention-online.md)。见原结论

保留 C2 语法、Top-K/Top-P、FP64 抽样随机带、原生校验、固定共享派工和 B3。替换 Transformer 单步的 SDPA，Triton 内核直接读取冻结 KV 张量的跨步间隔。位置掩码涵盖 CUDA Graph 使用的缓存上限 112、222、416，保留 IEEE FP32。内核更换会改变浮点归约顺序，因此必须检查实际词元、原生解析和 D4。整链使用算子预热所得编译缓存，模型、KV 缓存、CUDA Gr…  
24 个独立新组成、三份权重，每臂 72 个请求。GPU 生成累计耗时变化 -14.77%，合并端到端吞吐变化 -2.84%，未通过本轮门槛。


#### c2-fusion · innovation2-c2-fusion C2 掩码融合和 Transformer 注意力筛查

[目录](../work/innovation-research/experiments/innovation2-c2-fusion) · [代码](../work/innovation-research/experiments/innovation2-c2-fusion/src/run_plan.py) · [配置](../work/innovation-research/experiments/innovation2-c2-fusion/config) · [评价](../work/innovation-research/experiments/innovation2-c2-fusion/src/analyze.py) · [报告](../work/innovation-research/experiments/innovation2-c2-fusion/reports/decoder-prototypes.md)。见原结论

36864 个固定规则状态的布尔掩码完全一致。在 RTX 4090 的三行 CUDA Graph 微基准中，掩码单次调用由 51.04 微秒缩短到 1.01 微秒。首次编译与首次调用合计观测为 0.68 秒。整链对照使用已编译内核的驱动缓存，每臂的模型、解析进程、CUDA Graph 和 B3 仍冷启动。  
本轮在第 236 项固定调度独立复验后启动。C2 保持同一语法、浮点采样与随机带，在线链路继续用冻结 B3。CUDA 图中的词元掩码由多个张量算子改为单个 Triton 内核。该内核按每个候选的边阶段、覆盖及剩余预算直接写出原词表掩码。只比较相同共享调度和独立原生校验下的稠密 PyTorch 参考。相关研究提供了算子融合与短查询注意力的比较背景。 XGrammar · FlashInfer  
24 个新组成、三份权重共进行每臂 72 条配对请求。纯 GPU 生成累计用时变化 -3.40%，合并端到端吞吐变化 -0.48%。未通过本轮 pilot 门槛。


#### contention-ceiling · innovation2-contention-ceiling 固定并发上界封存

[目录](../work/innovation-research/experiments/innovation2-contention-ceiling) · [代码](../work/innovation-research/experiments/innovation2-contention-ceiling/src/sample_host.py) · [配置](../work/innovation-research/experiments/innovation2-contention-ceiling/config) · [评价](../work/innovation-research/experiments/innovation2-contention-ceiling/src/analyze.py) · [报告](../work/innovation-research/experiments/innovation2-contention-ceiling/config/protocol.md) · [复现](../work/innovation-research/experiments/innovation2-contention-ceiling/reports/Reproduction.md)。见原结论

48 个新组成，每区组 8 个，六组种子，跨三份冻结权重。每组成实际冷启动生成三条提议，每臂重新执行 GPU 生成并核对完整的候选和随机带。各成员的 B3 核固定在 CPU 0、2、4、6、8、10 中的一核，按组成位置和绘制槽循环映射，六个工作进程每臂都启动。原生校验、代理和 D4 的既有固定核心绑定相同。无额外提议、重构或资源共享组扩容。所有候选和失败分母均保留。  
跨六组用两轮合计壁钟选同一个全局最佳固定配置。每组从六种配置选两轮合计壁钟最短者作为该组事后上界。另由第一轮选全局与各组最优，在第二轮验证，再报告反向结果。主判据为实测网格上界相对全局最佳固定配置是否六组都严格超过 10% 合理唯一 CIF/min。这个上界只覆盖按组成区组选择已测静态配置的策略空间。


#### continuous · innovation2-continuous Batch01 论文与开源实现

[目录](../work/innovation-research/experiments/innovation2-continuous) · [报告](../work/innovation-research/experiments/innovation2-continuous/Innovation2_Paper_Library.md)。见原结论

文献检索覆盖 2023–2026。采用三篇能映射到可运行读出或验证模块的工作。其他机制按本项目设计记录，未声称学界首创。未直接复制论文的模型、权重或基准数值。  
I11 使用本地 Python 导入时间、实际源码符号引用和冻结代理输出开发。已知技术包括延迟加载、可选依赖隔离和按需执行。上一批 I11 原样保留作强对照。只将跨三进程识别多个引入源、按调用者选择延迟边并实测输出一致性作为本批研究对象，不能据此主张通用延迟加载首创。其余 B 项为本任务具体组合。


#### continuous-v2 · innovation2-continuous-v2 第六至十一批实测资料

[目录](../work/innovation-research/experiments/innovation2-continuous-v2) · [代码](../work/innovation-research/experiments/innovation2-continuous-v2/rollup.py) · [报告](../work/innovation-research/experiments/innovation2-continuous-v2/README.md)。见原结论

总包包含六份原始批次归档、摘要索引和逐批散列。每份内层归档有独立代码、模块配置、运行日志、原始记录、Git bundle 和校验清单。部分权重、模型及上游项目以软链接或路径引用，需要本机原项目及合规的上游资源。批次索引延续到第 1 批，先前 1 至 5 批原始归档未重复打包。总包内额外保存旧批次的校验清单，复跑或查看旧实验原始文件需完整旧项目。  
先读 汇总结论 和 研究判定。第九批的原诊断和修正版并列保存，解释以 勘误 为准。


#### cross-domain · innovation2-cross-domain MatterGPT 创新点 2 跨领域筛选决策

[目录](../work/innovation-research/experiments/innovation2-cross-domain) · [代码](../work/innovation-research/experiments/innovation2-cross-domain/src/screen.py) · [评价](../work/innovation-research/experiments/innovation2-cross-domain/src/screen.py) · [报告](../work/innovation-research/experiments/innovation2-cross-domain/reports/Cross_Domain_Decision.md) · [复现](../work/innovation-research/experiments/innovation2-cross-domain/reports/Reproduction.md)。见原结论

本轮没有 GPU 放行项。 从数据表示、网络结构、训练目标、推理搜索和验证系统出发，整理了 16 类、50 个可以设计对照的机制。12 个有高度相近的历史否定结果，14 个适合作为实现对照，21 个缺少必要证据，3 个进行了进一步 CPU 筛查。50 项是研究地图，包含对照和历史关闭项。原 Q09、Q10 的 STOP 裁决有效。 50 项机制、原始论文和对照  
- 等价序列不变性。 来源明确的教师强制已确认边序敏感。P103 中，238 个结构的等长等频替代序列，冻结模型 NLL/Token 从 1.0331 变为 3.6917。历史增强与边际化工作也已改变似然分布，未证明自由生成端点有收益。附件中的约 0.16 nat JS 在已核对的来源中未找到适用的定义与同一分母，本次不使用。P103 的同步前缀一致性、P104 的增强小试、P105 的有限视图边际化各有独立结论。 P103 …


#### decision-learning · innovation2-decision-learning 创新点二研究决策 按整池指派的交换收益训练评分模型

[目录](../work/innovation-research/experiments/innovation2-decision-learning) · [代码](../work/innovation-research/experiments/innovation2-decision-learning/src/model.py) · [配置](../work/innovation-research/experiments/innovation2-decision-learning/config) · [评价](../work/innovation-research/experiments/innovation2-decision-learning/src/audit.py) · [报告](../work/innovation-research/experiments/innovation2-decision-learning/Decision.md) · [复现](../work/innovation-research/experiments/innovation2-decision-learning/Reproduction.md)。见原结论

2026 年 12 月 15 日 STOP。交替环训练没有优于同等输入、同等参数的回归模型，也没有改变整批排序的最终指派。  
在 48 批中有 33 批出现了收益抵消。把几个独立交换一起评价，总命中数没变，其中一些交换有益，另一些有害。候选方法把指派变化拆成单个交替环，让每个交换单独提供训练信号。对应的直接对照是对全部 719 个非原始排列训练，以及随机取同样数量的 409 个排列训练。  
本轮延续上次自由组成、存量材料的目标带隙筛选问题。一个批次含六个固定池和六个需求，每池有六个不同配方。每种可能配对先固定三个候选，再学习如何一一分配池和需求。主比较只改变训练损失。所有测试分配均在读取复核值前写出并锁定。


#### diverse-pools · innovation2-diverse-pools 创新点 2 的验证结论

[目录](../work/innovation-research/experiments/innovation2-diverse-pools) · [代码](../work/innovation-research/experiments/innovation2-diverse-pools/src/run_plan.py) · [配置](../work/innovation-research/experiments/innovation2-diverse-pools/config) · [评价](../work/innovation-research/experiments/innovation2-diverse-pools/src/check_c2.py) · [报告](../work/innovation-research/experiments/innovation2-diverse-pools/reports/Innovation2_Decision.md) · [复现](../work/innovation-research/experiments/innovation2-diverse-pools/reports/reproduction.md)。见原结论

按共享版与首池触发版的逐组 10% 完整吞吐门槛， 周期图感知的协同解码与候选路由 通过。正文主方法可采用同前缀分层加原生检查、商图连通与周期秩筛选，并使用严格周期边键。48 个组成、六套随机带的在线结果用于主论证。站点跨胞平移和坐标轴规范化作为补充实现，另有完全独立的 32 个组成。  
主方案相对共享版的最小区组增益为 27.91%，相对首池版为 52.41%。增强版相应为 29.02% 与 55.57%。两版都包含一个采用同样冻结 C2、B3 与并行校验实现的固定共享快版对照。对这个更强基线，两版均未达到逐组 10%。两个方案的独立组成互不重叠，合计吞吐用于各自与基线的比较。开发组的同预算六提议对照检验采样和路由的增量。


#### e3-certificate · innovation2-e3-certificate 创新点二研究决策 · 三维结构匹配的提前排除

[目录](../work/innovation-research/experiments/innovation2-e3-certificate) · [代码](../work/innovation-research/experiments/innovation2-e3-certificate/src/check.py) · [配置](../work/innovation-research/experiments/innovation2-e3-certificate/config) · [评价](../work/innovation-research/experiments/innovation2-e3-certificate/src/check.py) · [报告](../work/innovation-research/experiments/innovation2-e3-certificate/Decision.md) · [复现](../work/innovation-research/experiments/innovation2-e3-certificate/Reproduction.md)。见原结论

2026 年 12 月 15 日 保留原胞预检为应用优化。新增的延迟晶格基底恢复方法未过开发筛查，STOP。  
最有价值的发现是原胞预检。 在已有编译晶格筛查并且原子计数互素时可走快路径的条件下，提前检查是否可能存在更小原胞，Batch14 与 Q01 的三轮配对降时中位数分别为 45.30% 和 13.01% 。这部分使用已有的 Hermite 标准形和匹配器的必要条件，属于本次实现的强对照 D。它没有被事后改成主方法。是否具有超过同算法同语言实现的独立贡献，现有数据无法证明。  
综合现有结果，这次优先考察的计算机问题是能否用低成本的必要条件，跳过确定不可能成功的三维结构匹配，同时完全保持两个方向的匹配结果。此前反复改变生成分布、排序和路由，常出现新增一批结构又丢掉另一批的现象。这里可以把正确性和计算收益分开检验，对同一批三维结构逐项复算。


#### early-graph-assignment · innovation2-early-graph-assignment 部分周期图等价类分叉

[目录](../work/innovation-research/experiments/innovation2-early-graph-assignment) · [代码](../work/innovation-research/experiments/innovation2-early-graph-assignment/src/assignment.py) · [配置](../work/innovation-research/experiments/innovation2-early-graph-assignment/config) · [报告](../work/innovation-research/experiments/innovation2-early-graph-assignment/config/protocol.md)。见原结论

固定六生成槽与三个正式 B3 槽。保持 C2、B3、E3、D4、A3、冻结 Transformer 和原 Top-k 50、Top-p 0.90、温度 0.9。唯一干预发生在前四条边的位移词元之一。由实际已经生成的边计算部分周期图键，归并反向边、边重排、胞代表平移和带符号轴变换，站点标号固定。将同一个当前图键的槽归为一组。对每个槽，用原 Top-p 中的动作计算完成这一条边后的等价类。  
槽与可达后继类之间作最大匹配，匹配目标依次为不同后继类数最大、尽量保留原随机带抽样、匹配动作的原概率越高越好。未匹配的槽保留原动作。仅在类数能增加时提交改动。只在最早有效时刻执行一次，然后所有候选回到原 IID 解码。算法不进行边权重修改、EOS 抑制、末边回退、追加候选和额外正式 B3 计算。匹配可改变条件边际，这一点必须连同温度等强对照一起解释。


#### eos-equivalence · innovation2-eos-equivalence 等价周期图的终止重分配协议

[目录](../work/innovation-research/experiments/innovation2-eos-equivalence) · [代码](../work/innovation-research/experiments/innovation2-eos-equivalence/src/last_edge.py) · [配置](../work/innovation-research/experiments/innovation2-eos-equivalence/config) · [报告](../work/innovation-research/experiments/innovation2-eos-equivalence/config/protocol.md)。见原结论

先用 Q01 64 个组成和 Q07 的 24 个开发、48 个持出组成做上界分析。开发组和持出组单列。原始六候选均来自冻结 IID 对照，温度 0.9、Top-k 50、Top-p 0.90。沿用三槽 A3 及冻结 C2、B3、E3、D4。CPU 只做读档、冻结模型前向和已重构结构的比较，此阶段不得发起 4090 生成。  
4090 的必要放行条件沿用上一轮 5% 的开发产出目标。Q01 主组原始池 Oracle 为 165 份，至少需要 9 份可以归因到生成的理想增量才达到 5%，同时不能把原 A3 到 Oracle 的 4 份计作新算法收益。独立 Q07 持出用于核对方向。即便上界达到，实测仍须固定六条和三槽，并以实际产出和吞吐验收。六组逐组严格超过 10% 的正式要求保留。R3 暂缓，不训练。


#### evidence-synthesis · innovation2-evidence-synthesis 创新点二应该怎样取舍

[目录](../work/innovation-research/experiments/innovation2-evidence-synthesis) · [代码](../work/innovation-research/experiments/innovation2-evidence-synthesis/audit.py) · [评价](../work/innovation-research/experiments/innovation2-evidence-synthesis/audit.py) · [报告](../work/innovation-research/experiments/innovation2-evidence-synthesis/Findings.md)。见原结论

论文优先选 C2 加 D4 形成两个相连的研究问题。若明确要求第二项独立原创算法，当前证据仍然不够。 前者解决合法生成，后者解决给定候选池如何交付质量受控、结构不同的多解。B3 与 I11 作为支撑系统和消融章节。若需要继续探索，先做一个能很快证伪的检验，确认重构前的信息能否区分同组成下的属性差异。  
AI 方向只优先做同组成、同晶系下的结构差分可辨识性。 在标签协议可比的前提下，检查用生成完毕、B3 入口前能得到的周期图，能否判断两个候选中谁更接近给定带隙窗口。先做结构输入的信息检验。模型不知道复核值、真实三维坐标和介电张量。按组成和元素组合分组隔离，以组成与晶系、简单图统计加树模型、两次独立属性预测作强对照，加入同组成内打乱配对的负对照。先在另一个同协议数据源复核信号。如果没有独立增益，停止。若有，才讨论如何把它用于生成…  
A5 每组成有 3×3 个单次替换。576 个动作里，26 个在不损失五项计数时提高双窗唯一数，分布在 10 个组成。150 个会降低五项中至少一项或双窗唯一数。限制历史服务秒后只剩 8 个组成能各增 1。若将 5% 仅作规模参考，104 需到 110，即便无损也要拿到 8 次中的 6 次。这解释了为什么有上界仍不宜直接训练。每个组成里的九个动作高度相关，不能把 576 当成独立训练样本。详见逐池与计数。  
A5 与 A3 的保护条件分别计算，不可相加。耗时取历史实测服务秒数，不能解释为新机器墙钟时间或端到端吞吐。只用给定的候选和事后标签，所有数字均为诊断。当前生成模型接收形成能条件，带隙仅是复核参考，不能据此声称双条件可控。


#### generalization-audit · innovation2-generalization-audit 创新点二再筛查 · 跨组成结构恢复与低资源参考库

[目录](../work/innovation-research/experiments/innovation2-generalization-audit) · [代码](../work/innovation-research/experiments/innovation2-generalization-audit/src/predict.py) · [配置](../work/innovation-research/experiments/innovation2-generalization-audit/config) · [评价](../work/innovation-research/experiments/innovation2-generalization-audit/src/validate.py) · [报告](../work/innovation-research/experiments/innovation2-generalization-audit/Decision.md) · [复现](../work/innovation-research/experiments/innovation2-generalization-audit/Reproduction.md)。见原结论

2026-12-14 · CPU 开发研究 · 两项新机制均 STOP。尚不能确定创新点二。  
- MP20 小库里 U 相对 B1 的 +10.14% 为相对值。与只补空位相比只多 8 个，差 +3.13 个百分点，95% 区间 [0.00, +6.64]。在 4,000 库里两者持平。即使事后为每个目标在 U 和补空位中挑更好的一种，也只有 184/256，达不到相对 177 再提高 5% 所需的 186。该上界只适用于整套输出二选一。  
最有希望的结果出现在小参考库。只知道约分化学式时，把晶体中对称等价的位点作为整体重新配给目标元素，在 MP20 的 256 个验证组成上，比普通元素替换多命中 14 个。但把同一套方法移到外部 JARVIS 的 512 个不同元素组合上，反而少命中 31 个。换 8 组随机参考库，8 次都落后。不能用第一组的正收益支撑论文中的泛化主张。


#### hnf-audit · innovation2-hnf-audit D 原胞预检独立审计

[目录](../work/innovation-research/experiments/innovation2-hnf-audit) · [代码](../work/innovation-research/experiments/innovation2-hnf-audit/src/kernel_cost.py) · [配置](../work/innovation-research/experiments/innovation2-hnf-audit/config) · [评价](../work/innovation-research/experiments/innovation2-hnf-audit/src/check.py) · [报告](../work/innovation-research/experiments/innovation2-hnf-audit/Decision.md) · [复现](../work/innovation-research/experiments/innovation2-hnf-audit/Reproduction.md)。见原结论

2026 年 12 月 15 日 STOP。D 不足以支撑创新点二。建议保留通用原胞预检、缓存和按需构造作为评价工具优化。  
旧实现的提速真实存在。强对照也采用相同的 C++、缓存、短路求值、按需构造与原生复核后，D 在独立 Batch15 上慢 2.05% ，外部 5,319 条记录上慢 0.41% 。原版 D 与同等优化的标准顺序相比也偏慢。没有证据支持 D 在不同规模下具有独立性能优势，现有分层枚举还存在与平铺枚举同阶的反例。


#### I11-factorial · innovation2-i11-factorial Batch04-I11 三因素独立确认

[目录](../work/innovation-research/experiments/innovation2-i11-factorial) · [代码](../work/innovation-research/experiments/innovation2-i11-factorial/src/run.py) · [配置](../work/innovation-research/experiments/innovation2-i11-factorial/config) · [评价](../work/innovation-research/experiments/innovation2-i11-factorial/src/audit.py) · [依据](../work/innovation-research/experiments/innovation2-i11-factorial/report/Novelty.md) · [报告](../work/innovation-research/experiments/innovation2-i11-factorial/report/Decision.md) · [复现](../work/innovation-research/experiments/innovation2-i11-factorial/report/Reproduction.md)。见原结论

两轮系统验收均通过。建议确定创新点二的研究方向为“输出等价约束下的材料逆向生成跨阶段执行优化”。 主体为 D4 共享预加载与 P0 目标专用计算的协同，自动依赖选择作为可选增强。以 DPC 完整版为本次预注册方法，不在看完结果后换主方法。当前证据足以支持系统方法章节，尚不足以认定三个独立原创算法或通用的自动调度算法。  
相对固定共享快版 ，两轮均 6/6 严格过 10%，最低 +15.83%，最高 +42.89%。各轮的每一组都通过合理、形成能、带隙、联合唯一四项护栏。合并吞吐 +26.55%，按六组成组配对重抽样的 95% 描述区间为 +22.84% 至 +30.83%。平均值不参与单组过线判定。


#### I11-rescue · innovation2-i11-rescue Batch04-I11 复验结论

[目录](../work/innovation-research/experiments/innovation2-i11-rescue) · [代码](../work/innovation-research/experiments/innovation2-i11-rescue/src/run.py) · [配置](../work/innovation-research/experiments/innovation2-i11-rescue/config) · [评价](../work/innovation-research/experiments/innovation2-i11-rescue/src/check_guard.py) · [报告](../work/innovation-research/experiments/innovation2-i11-rescue/report/Decision.md) · [复现](../work/innovation-research/experiments/innovation2-i11-rescue/report/Reproduction.md)。见原结论

正式系统验收通过。建议保留完整方案作为创新点二的主候选。自动依赖选择单独作为第二创新点，现有证据不足。  
六组相对固定共享快版均严格超过 10%。固定版 98 份、66.197 秒、88.83 份/分。自动版 106 份、56.541 秒、112.49 份/分，合并吞吐 +26.64%。合理 CIF 从 133 到 140，满三组成从 21 到 27，形成能命中从 117 到 123，带隙命中从 113 到 118，联合合理唯一命中从 71 到 77。属性量均为原冻结代理评价。


#### joint-preference · innovation2-joint-preference 多属性联合偏好学习能否改善三槽交付

[目录](../work/innovation-research/experiments/innovation2-joint-preference) · [代码](../work/innovation-research/experiments/innovation2-joint-preference/src/check.py) · [配置](../work/innovation-research/experiments/innovation2-joint-preference/config) · [评价](../work/innovation-research/experiments/innovation2-joint-preference/src/check.py) · [报告](../work/innovation-research/experiments/innovation2-joint-preference/Decision.md) · [复现](../work/innovation-research/experiments/innovation2-joint-preference/Reproduction.md)。见原结论

2026 年 12 月 18 日 STOP。当前的联合替换模型不能支撑创新点二。  
沿用 Q01 的 64 个开发组成，每池固定六条真实提议和三个 B3 槽。研究对象是相对 A5 精确组合路由最多换入一条，能不能多交付一个合理、形成能与带隙同时命中、按 E3 去重的结构。结果复用原始三元组的冻结记录。属性来自 ALIGNN 代理，未新增 DFT、生成或重构。以下结论只适用于这项开发诊断，原系统六组逐组超过 10% 的正式吞吐标准不变。


#### multifidelity · innovation2-multifidelity 创新点二研究决策 跨精度带隙分布预测

[目录](../work/innovation-research/experiments/innovation2-multifidelity) · [代码](../work/innovation-research/experiments/innovation2-multifidelity/src/predict.py) · [配置](../work/innovation-research/experiments/innovation2-multifidelity/config) · [评价](../work/innovation-research/experiments/innovation2-multifidelity/src/checks.py) · [报告](../work/innovation-research/experiments/innovation2-multifidelity/Decision.md) · [复现](../work/innovation-research/experiments/innovation2-multifidelity/Reproduction.md)。见原结论

2026 年 12 月 15 日 STOP。保留固定残差迁移作为应用基线，关闭本轮自适应混合方法。  
同样拿到低精度带隙和介电响应时，自适应与固定方法都命中 82 份，40 批逐批持平。开发门为至少 87 份。在新配方上，额外的计算属性确实帮到了一种固定预测器。独立算法收益没有得到支持。


#### periodic-quotient-routing · innovation2-periodic-quotient-routing 周期商图规范化的候选路由

[目录](../work/innovation-research/experiments/innovation2-periodic-quotient-routing) · [代码](../work/innovation-research/experiments/innovation2-periodic-quotient-routing/src/run_plan.py) · [配置](../work/innovation-research/experiments/innovation2-periodic-quotient-routing/config) · [评价](../work/innovation-research/experiments/innovation2-periodic-quotient-routing/src/check_c2.py) · [报告](../work/innovation-research/experiments/innovation2-periodic-quotient-routing/reports/periodic-quotient-routing.md)。见原结论

两条指定基线的逐组 10% 门槛通过。含固定共享快版的逐组 10% 门槛未通过。


#### polymorph-gap · innovation2-polymorph-gap 创新点二探索 重构前的周期图能否比较同组成结构的带隙

[目录](../work/innovation-research/experiments/innovation2-polymorph-gap) · [代码](../work/innovation-research/experiments/innovation2-polymorph-gap/src/action_audit.py) · [配置](../work/innovation-research/experiments/innovation2-polymorph-gap/config) · [评价](../work/innovation-research/experiments/innovation2-polymorph-gap/src/action_audit.py) · [报告](../work/innovation-research/experiments/innovation2-polymorph-gap/Decision.md) · [复现](../work/innovation-research/experiments/innovation2-polymorph-gap/Reproduction.md)。见原结论

有一个正向结果，但新增机制的收益集中在一侧带隙为零的配对，换数据或收窄属性差时均未稳定优于强对照。历史池中，可依赖大带隙差实现的双属性命中增量也很小。本轮到此停止，保留结果供论文讨论。没有启动神经网络、4090、新生成或 B3 作业。  
2026 年 12 月 16 日 STOP，暂不把这条路线列为创新点二。 根据上一轮综合判断，本轮只检验一个假设。给定同组成、同晶系的两条完整 SLICES，尚未运行 B3 时，考虑周期平移的图特征能否帮助判断哪份结构的带隙更高，进而选出更接近目标的一份？


#### r3 · innovation2-r3 第 236 项扩大复验与消融

[目录](../work/innovation-research/experiments/innovation2-r3) · [代码](../work/innovation-research/experiments/innovation2-r3/src/live_native.py) · [配置](../work/innovation-research/experiments/innovation2-r3/config) · [评价](../work/innovation-research/experiments/innovation2-r3/src/audit.py) · [报告](../work/innovation-research/experiments/innovation2-r3/reports/decision.md) · [复现](../work/innovation-research/experiments/innovation2-r3/reports/reproduction.md)。见原结论

两轮重放使用原组成、权重和随机带，轮换方法顺序，并追加主机压力、P 核频率及 GPU 使用率采样。原 Q 结果保留在独立验收。原始 Q 运行缺少连续机器负载遥测。  
每个独立区组须在两条强基线之上达到至少 10% 的合理唯一 CIF/min 增益，并完成逐请求输出核验。评估范围从 GPU 和 CPU 工作进程冷启动起，直到最后一个池完成 D4。所有协议用同一 B3 重构内核。  
尚未满足 R3 验收门槛。


#### recovery-strain · innovation2-recovery-strain 创新点二研究决策 固定分数坐标的晶胞形变恢复

[目录](../work/innovation-research/experiments/innovation2-recovery-strain) · [代码](../work/innovation-research/experiments/innovation2-recovery-strain/src/screen.py) · [配置](../work/innovation-research/experiments/innovation2-recovery-strain/config) · [评价](../work/innovation-research/experiments/innovation2-recovery-strain/src/screen.py) · [报告](../work/innovation-research/experiments/innovation2-recovery-strain/Decision.md) · [复现](../work/innovation-research/experiments/innovation2-recovery-strain/Reproduction.md)。见原结论

W45 和 W46 都保留了已知 JARVIS 晶体编码为 SLICES 后，原版 B3 在原生停止协议下得到的重构。各目标有三份重复档案，核验其结构哈希相同，每个目标只计一次。W45 是上界开发集，W46 是这次方法的独立比较集。W47 复用了 W46，不重复计入。它们来自同一数据库，结果只能说明相同来源、不同元素组合下的恢复能力。  
先锁定等比例实验，进行了 48 × 49 = 2,352 次双向评价。38 个基线成功例仍可原样保留；10 个失败例中，只有 JVASP-14027 可通过等比例缩放修复。连续区间上的必要条件也只允许这 1 例。该路线没有单独进入独立试验。  
2026 年 12 月 15 日 STOP。保留冻结 B3 的原始结果。当前不能确立创新点二。


#### risk-targeted-fork · innovation2-risk-targeted-fork 低分支数组成的定向分叉

[目录](../work/innovation-research/experiments/innovation2-risk-targeted-fork) · [代码](../work/innovation-research/experiments/innovation2-risk-targeted-fork/src/ceiling_cpu.py) · [配置](../work/innovation-research/experiments/innovation2-risk-targeted-fork/config) · [报告](../work/innovation-research/experiments/innovation2-risk-targeted-fork/config/protocol.md)。见原结论

沿用原六槽 IID、温度 0.9、Top-k 50、Top-p 0.90 及冻结 C2、B3、E3、D4。开发诊断使用 Q01 的 64 个组成，重点逐个列出原六候选池冻结 Oracle 少于三份的 17 个组成。Q07 开发与 48 个持出面板分开。只用冻结推理和原始收据，不拟合模型和阈值。


#### routing-ablation · innovation2-routing-ablation 固定共享快版及因素消融复现

[目录](../work/innovation-research/experiments/innovation2-routing-ablation) · [代码](../work/innovation-research/experiments/innovation2-routing-ablation/src/train_cost.py) · [配置](../work/innovation-research/experiments/innovation2-routing-ablation/config) · [训练相关](../work/innovation-research/experiments/innovation2-routing-ablation/src/train_cost.py) · [评价](../work/innovation-research/experiments/innovation2-routing-ablation/src/check_c2.py) · [报告](../work/innovation-research/experiments/innovation2-routing-ablation/reports/reproduction.md)。见原结论

在恢复工作区根目录执行。实验保持 RTX 4090 独占，所有方法使用同一个固定共享调度、独立原生校验和 P96/B3。按封存轮转顺序串行开始冷进程。合理唯一 CIF/min 的分母从进程启动一直计到最后一个 D4 交付，算入未选中的候选提议。


#### routing-confirm · innovation2-routing-confirm RTX 4090 候选路由复验

[目录](../work/innovation-research/experiments/innovation2-routing-confirm) · [代码](../work/innovation-research/experiments/innovation2-routing-confirm/src/run_plan.py) · [配置](../work/innovation-research/experiments/innovation2-routing-confirm/config) · [报告](../work/innovation-research/experiments/innovation2-routing-confirm/reports/results.md) · [复现](../work/innovation-research/experiments/innovation2-routing-confirm/reports/reproduction.md)。见原结论

六组各八个组成，覆盖三份冻结权重和六套随机种子。固定共享快版、原方案与关闭前缀分层的六选三均采用同一冻结 C2、B3 和 D4。每种方案 144 个 B3 槽。实际采样轨迹逐词通过冻结 C2 的独立检查。  
合并值保留全部实验。C 组固定共享快版的模型和原生校验进程分别在 11.72 秒和 20.61 秒就绪，原方案分别为 2.16 秒与 2.84 秒，关闭分层版为 3.31 秒与 4.98 秒。C 组同时有较重的 B3 长任务。仅把 C 单列作敏感性分析时，其余五组合并原方案为 -2.55%，关闭分层版为 +8.69%。既有遥测未确定基线启动波动的来源。两阶段启动前均观测到同一个常驻进程占用约 485 MiB 显存，实验未修改该…  
两阶段共完成 36 次独立冷启动，所有实跑候选的冻结 C2 合法性均通过。关闭分层与按需补采样都未通过相对固定共享快版的逐组 10% 门槛。C2 和 B3 保留冻结版本，R3 暂缓。


#### routing-diverse-select · innovation2-routing-diverse-select 周期图多样性排序追加验证

[目录](../work/innovation-research/experiments/innovation2-routing-diverse-select) · [代码](../work/innovation-research/experiments/innovation2-routing-diverse-select/src/run_plan.py) · [配置](../work/innovation-research/experiments/innovation2-routing-diverse-select/config) · [评价](../work/innovation-research/experiments/innovation2-routing-diverse-select/src/check_c2.py) · [报告](../work/innovation-research/experiments/innovation2-routing-diverse-select/reports/diversity-routing.md)。见原结论

对同一六条提议枚举所有三条组合。依次优先保留具有三维周期秩且商图连通的提议、原生解析通过的提议和不同的规范化周期图。之后比较规范化周期边多重集的两两 Jaccard 距离。此方案沿用同前缀分层和固定共享调度，只改变六选三选择规则。冻结 C2、B3 与 D4 及 GPU 资源一致。  
多样性排序未达到各区组 10% 门槛。


#### search50 · innovation2-search50 I07 的研究定位与补救实验

[目录](../work/innovation-research/experiments/innovation2-search50) · [代码](../work/innovation-research/experiments/innovation2-search50/src/numerical_audit.py) · [配置](../work/innovation-research/experiments/innovation2-search50/config) · [评价](../work/innovation-research/experiments/innovation2-search50/src/numerical_audit.py) · [报告](../work/innovation-research/experiments/innovation2-search50/followup/I07_Decision.md)。见原结论

I07 已在显存受限的宽条件扫描中展示批容量和生成吞吐收益。可以作为双流 Transformer 的资源效率研究继续推进。原先以 P96/D4 完整交付为主终点的放行条件仍适用。  
- 允许两个对照臂都只重跑未完成请求后，共享缓存的整轮生成墙钟相对独占缓存中位提速 1.79×。按组成 bootstrap 的 95% 区间为 1.30–2.51，11 个组成各自的配对中位比值均大于 1。1,617/1,617 条生成结果、随机带和终止类别相同。两边各有 1,616 条通过原生解析。  
论文题目可用「面向显存受限多条件晶体生成的双流 Transformer 分支缓存共享」。主终点是固定 KV 预算下可同时服务的有效请求数与全队列生成吞吐，输出一致性、尾延迟和短提示退化作为护栏。应在新的组成、不同实际前缀长度和并发分布上预先登记后复测，并引入按需分配的独占 KV 对照。是否调整原毕设主终点由导师和用户确认。


#### trace-geometry · innovation2-trace-geometry 求解轨迹能否指出晶体重构误差的修正方向？

[目录](../work/innovation-research/experiments/innovation2-trace-geometry) · [代码](../work/innovation-research/experiments/innovation2-trace-geometry/src/analyze.py) · [配置](../work/innovation-research/experiments/innovation2-trace-geometry/config) · [评价](../work/innovation-research/experiments/innovation2-trace-geometry/src/analyze.py) · [报告](../work/innovation-research/experiments/innovation2-trace-geometry/Decision.md) · [复现](../work/innovation-research/experiments/innovation2-trace-geometry/Reproduction.md)。见原结论

W45 和 W46 都来自 JARVIS 已知晶体的 SLICES 逆向重构。这里检验的是能否更准确地找回已知原结构。生成新材料的合理唯一 CIF、性质命中与系统吞吐仍需各自的实验。这次没有测量这些指标。  
连续步长分析属于补充敏感性检查。W46 只有 JVASP-58163 仍未决，两条未决方向均为简单对照。各补测 513 个步长，单向分别命中 37 和 17 次，反向都是 0 次。未证明这些连续区间都不行，故保留 65 的保守外界。没有把未决项记成收益。结论限于指定的 31 条方向及已存中间态，不外推到任意三维预测器。  
2026 年 12 月 15 日 STOP。现有证据不足以支撑创新点二，不开启新持出实验。


#### transfer-risk · innovation2-transfer-risk 跨分布风险感知结构迁移 · CPU 研究决策

[目录](../work/innovation-research/experiments/innovation2-transfer-risk) · [代码](../work/innovation-research/experiments/innovation2-transfer-risk/raw/parent/src/predict.py) · [配置](../work/innovation-research/experiments/innovation2-transfer-risk/config) · [评价](../work/innovation-research/experiments/innovation2-transfer-risk/src/check.py) · [报告](../work/innovation-research/experiments/innovation2-transfer-risk/Decision.md) · [复现](../work/innovation-research/experiments/innovation2-transfer-risk/Reproduction.md)。见原结论

2026 年 12 月 15 日 STOP。保留补空位基线，关闭本轮按目标切换整套生成方案的路线。  
同库普通替换 B1 命中 183，签名投票 B2 命中 176，保守补位 C 命中 187，U 命中 152。按本次开发分析的相对 5% 线，最低为 197。令切换救回的目标数为 $g$，误切丢失为 $l$，总命中为 $187+g-l$。必须满足 $g-l≥10$。救回 10 个时一个也不能丢，全部救回 13 个时也只容许丢 3 个。


#### wave2 · innovation2-wave2 MatterGPT/SLICES 第二创新点第二轮

[目录](../work/innovation-research/experiments/innovation2-wave2) · [代码](../work/innovation-research/experiments/innovation2-wave2/src/checkpoint_selection.py) · [配置](../work/innovation-research/experiments/innovation2-wave2/config) · [评价](../work/innovation-research/experiments/innovation2-wave2/src/checkpoint_selection.py) · [报告](../work/innovation-research/experiments/innovation2-wave2/README.md)。见原结论

- 101/102 的方法、消融、三轮完整结果  
- 候选、来源、强对照与指标 051–100


#### wave3 · innovation2-wave3 计算机算法第二创新点探索结果 103–202

[目录](../work/innovation-research/experiments/innovation2-wave3) · [代码](../work/innovation-research/experiments/innovation2-wave3/src/action_residual.py) · [配置](../work/innovation-research/experiments/innovation2-wave3/config) · [依据](../work/innovation-research/experiments/innovation2-wave3/reports/literature.md) · [报告](../work/innovation-research/experiments/innovation2-wave3/reports/decision.md)。见原结论

保留第 103/112 项作为最有证据的 Transformer 新模块候选。两批探索目前没有方法达到对应的正式定稿门。  
全流融合在独立 GPU 生成面板上从 8.77 s 到 4.59 s，132 个请求的词元和状态均对齐。真实在线对照中，原历史活跃行 KV、仅融合 QKV、全流融合分别用 27.34、25.65、30.01 s 交付相同的 15 个合理唯一 CIF。单次在线对照仅 QKV 的收益为 +6.60%，全流融合的生成段收益未传递到实际交付。 算子和端到端核对  
工作点在自回归模型的输出层。将候选动作对当前图状态造成的变化与冻结 Transformer 隐状态低秩结合，直接改变合法候选的排序。局部线性形式产生持续但较小的端点收益。三份冻结权重、60 个互不重复的持出组成、每臂 504 次请求，合理唯一 CIF 为 289→302，合理 CIF 为 456→476，ALIGNN 联合代理命中为 335→349。三组汇总为描述性统计。第三组冻结复验每臂 256 次，唯一数为 169→171…


#### wave4 · innovation2-wave4 153–202 采样算法结果

[目录](../work/innovation-research/experiments/innovation2-wave4) · [代码](../work/innovation-research/experiments/innovation2-wave4/src/coupled_sampling.py) · [配置](../work/innovation-research/experiments/innovation2-wave4/config) · [报告](../work/innovation-research/experiments/innovation2-wave4/reports/decision.md)。见原结论

每臂 128 次请求，16 个按组成去重的目标，两种算术方法作为强对照。计数经过原 P96/B3、代理评价和 D4。  
成对动作类别的主指标相对独立采样为 −1.56 个百分点，目标配对 95% 区间 [−10.94, +6.25]。相对算术 ID，合理唯一 CIF 为 66 对 74。图状态分层在开发集从 32/80 到 43/80，独立验证降到 63/128，对照为 68/128。第 161 项保留为可验证的计算机采样算法，当前晶体端点证据不足以列为第二创新点。


#### wave5 · innovation2-wave5 203–252 第五批计算机算法探索

[目录](../work/innovation-research/experiments/innovation2-wave5) · [代码](../work/innovation-research/experiments/innovation2-wave5/src/audit_devices.py) · [配置](../work/innovation-research/experiments/innovation2-wave5/config) · [评价](../work/innovation-research/experiments/innovation2-wave5/src/audit_devices.py) · [报告](../work/innovation-research/experiments/innovation2-wave5/reports/decision.md)。见原结论

设备内状态更新的核心贡献是把原 C2 的结点覆盖和闭合预算写成可在 GPU 中递推的三相位张量公式，在同一图中执行双流 Transformer、合法筛选、采样和终止。它是目前支持最好的 AI 推理原型。竞争方法按各自强对照和真实接受门判断，不以单次生成速度代替完整交付。


#### wave6 · innovation2-wave6 253–302 自适应解码预算实验

[目录](../work/innovation-research/experiments/innovation2-wave6) · [代码](../work/innovation-research/experiments/innovation2-wave6/src/audit_quotas.py) · [配置](../work/innovation-research/experiments/innovation2-wave6/config) · [评价](../work/innovation-research/experiments/innovation2-wave6/src/audit_quotas.py) · [报告](../work/innovation-research/experiments/innovation2-wave6/reports/decision.md)。见原结论

每个组成先生成 4 条，运行原 P96/B3 与 D4 归并结构等价类。第二轮给每块数据分配相同的额外请求，每个目标保留至少 1 条，最多 4 条续采。对照包括均匀分配与 Good–Turing。频谱分配以单例估计首次新增的概率，并用双例和已分配额度估计边际递减。它在本次冻结的 20 个目标上与 Good–Turing 选出了相同配额，所得结构端点相同。  
状态头相对 Good–Turing 增益 +1.67 个百分点，目标分块 bootstrap 95% 区间 [−4.17,+7.50]。两块增量为 0.00 和 +3.33 个百分点。Transformer 提示头与 Good–Turing 持平。历史持出曲线 RMSE 分别为 0.2276、0.3423，简单 Good–Turing 基准为 0.2380。目前的实际证据不足以放行该路线。


#### wave7 · innovation2-wave7 第二创新点独立复验裁决

[目录](../work/innovation-research/experiments/innovation2-wave7) · [代码](../work/innovation-research/experiments/innovation2-wave7/src/check_grouped_resident.py) · [配置](../work/innovation-research/experiments/innovation2-wave7/config) · [评价](../work/innovation-research/experiments/innovation2-wave7/src/check_grouped_resident.py) · [报告](../work/innovation-research/experiments/innovation2-wave7/reports/decision.md) · [复现](../work/innovation-research/experiments/innovation2-wave7/reports/reproduce.md)。见原结论

生成端的概率契约和原始端点属于不同层。两类算术变体继续按合理唯一 CIF、ALIGNN 和 D4 计数。GPU 方案的主口径包含从进程启动到最后一个目标真正 D4 交付的全部时间。首交付、引擎时间与代理预测误差单列，保留其实际作用范围。  
最有证据的计算机方向是面向结构约束生成的精确 GPU 解码和异构流水线。可以写入论文实验章的实验证据包括设备侧三相位语法状态、保持绝对位置的 KV 迁移、以及按阶段隔离 GPU 与 CPU 初始化。新方案在多个独立面板对原主机或设备流水线取得可复验的完整吞吐改善。强对照之间存在交叉结果，当前证据支持 CONDITIONAL_GO，无法正式替换 B3。候选的质量、常驻生成时间、冷启动和完整交付分别定量。  
本轮在 RTX 4090 上实测了前缀算术解码、冻结 Transformer 动作排序、GPU 设备内推理、异构目标合批和多种端到端调度。第 303–352 项有逐项台账。以共享组件和消融验证相互关联的想法，其余条目标记为设计。冻结 C2 语法、P96/B3、代理及 D4 用于所有配对端点评价。


#### wave8 · innovation2-wave8 第二创新点的确认裁决

[目录](../work/innovation-research/experiments/innovation2-wave8) · [代码](../work/innovation-research/experiments/innovation2-wave8/src/model_pulse.py) · [配置](../work/innovation-research/experiments/innovation2-wave8/config) · [评价](../work/innovation-research/experiments/innovation2-wave8/src/audit.py) · [报告](../work/innovation-research/experiments/innovation2-wave8/reports/decision.md) · [复现](../work/innovation-research/experiments/innovation2-wave8/reports/reproduce.md)。GO

本轮优先解决第 236 项 GPU 语法约束解码的完整交付收益。在同一 RTX 4090 和九个物理 CPU 核上，三份冻结权重独立生成。对照是首池触发与共享 P96 预加载两种已有实现。


#### window-search · innovation2-window-search 创新点二研究决策 固定复核预算下的目标带隙搜索与批量指派

[目录](../work/innovation-research/experiments/innovation2-window-search) · [代码](../work/innovation-research/experiments/innovation2-window-search/src/check.py) · [配置](../work/innovation-research/experiments/innovation2-window-search/config) · [评价](../work/innovation-research/experiments/innovation2-window-search/src/check.py) · [报告](../work/innovation-research/experiments/innovation2-window-search/Decision.md) · [复现](../work/innovation-research/experiments/innovation2-window-search/Reproduction.md)。见原结论

2026 年 12 月 15 日 两项新增机制均 STOP。保留静态最优指派作为应用基线，创新点二仍未确定。  
前几轮的共同困难是找到了改变结果的动作，却很难提前判断谁会受益。Q01 的六选三数量上界只比现有路由高 2.48%。Batch16 的集合目标大部分可由成熟优化器利用。HNF 预检经同等优化后没有独立优势。轨迹后校正新增的独占目标为零。Q10 则说明，同一组成下可核实的属性变化数据不足。继续在同一生成池里做局部修补的依据很弱。


#### innovation_discovery_4090 · innovation_discovery_4090 第二创新点最终裁决

[目录](../work/innovation-research/experiments/innovation_discovery_4090) · [代码](../work/innovation-research/experiments/innovation_discovery_4090/scripts/run_external.py) · [配置](../work/innovation-research/experiments/innovation_discovery_4090/Experiment_Protocol.md) · [评价](../work/innovation-research/experiments/innovation_discovery_4090/scripts/audit_data.py) · [依据](../work/innovation-research/experiments/innovation_discovery_4090/RTX4090_Baseline_Profile.md) · [报告](../work/innovation-research/experiments/innovation_discovery_4090/Final_Second_Innovation_Decision.md)。见原结论

RETAIN_B3。 本轮 20 个编号已逐项登记，按真实证据给出首检、继续研发、停止或阻塞状态。N09 已替换历史失败的等价 GFlowNet 路径处罚方案，粒子 Gibbs 的结果限于有限状态。  
最值得继续的论文方向是 N14 和 N13。N14 在外部 32 个组成上较 Native B3 降时 +19.56% ，95% CI +12.95% 至 +26.26% 。19 份成功结构全部匹配。与固定周期更新的新增差异为 +2.03% ，95% CI -1.88% 至 +7.62% 。N13 的直接残差 TRF 较 B3 降时 +21.64% ，95% CI +16.68% 至 +27.04% ；新增分支守卫法相较直接 …


#### packwood-preconditioner-pilot · packwood-preconditioner-pilot Packwood 指数预条件 L-BFGS 的 P96 对照

[目录](../work/innovation-research/experiments/packwood-preconditioner-pilot) · [代码](../work/innovation-research/experiments/packwood-preconditioner-pilot/run.py) · [报告](../work/innovation-research/experiments/packwood-preconditioner-pilot/Paper_Reproduction_Readout.md)。见原结论

用论文作者提供的 ASE Exp 预条件器和 PreconLBFGS 实现，对 12 份实际 P96 精修入口做小规模配对复现。原论文可变晶胞的一个颇具代表性的示例是 106 个原子的 γ-Al₂O₃。此处样本为 8–12 个原子，来自同一开发队列的四个组成目标。论文 · ASE 源码  
使用相同的 OAM-S 权重、已经冻结预处理的起点、ExpCellFilter、0.2 的联合广义力阈值、100 步上限和相同塌缩保护。原本 BFGS 的默认步长上限为 0.20 Å。先比较 ASE L-BFGS 默认的 0.04 Å，再将两条 L-BFGS 臂的步长上限统一为 0.20 Å。方法执行顺序在三臂间轮换。墙钟从优化器初始化计至精修末态，包含真实势能调用、线搜索、预条件矩阵维护和可能发生的 FIRE 回退。力场调用…  
匹配基准为冻结 BFGS 返回的末态。它自己的未收敛样本分开计数。能量列仅来自同一 OAM-S 势能，不能代替 D4 的性质及多样性验收。该面板只支持开发判断。记录未包含完整 P96 或 C2→D4 端到端性能。


#### replay-b14-taRFKo4o · replay-b14-taRFKo4o Batch14 CPU 放行记录

[目录](../work/innovation-research/experiments/replay-b14-taRFKo4o) · [代码](../work/innovation-research/experiments/replay-b14-taRFKo4o/src/flow14.py) · [配置](../work/innovation-research/experiments/replay-b14-taRFKo4o/config) · [训练相关](../work/innovation-research/experiments/replay-b14-taRFKo4o/src/train.py) · [评价](../work/innovation-research/experiments/replay-b14-taRFKo4o/src/check.py) · [报告](../work/innovation-research/experiments/replay-b14-taRFKo4o/config/prelaunch.md)。见原结论

P185–189 已有随机组、整组遮蔽和基数条件集合。此处非吸收的有噪端点插值采用每对统一跳时、三轴九线八类混合终点密度和成组速率，既有历史没有定位该组合。A3m 保持 A3 模型和跳时，仅改用精确一阶边缘的乘积分布。A1 复用 P189 最强随机组调度及隐藏位 BCE，A1g 对照 P197 的独立掩码和双倍无分类器引导，统一只给形成能目标。架构、数据、末步、候选方案、开发门槛按 protocol.json 固定。每臂 4,…


#### replay-b15-BrtivZta · replay-b15-BrtivZta

[目录](../work/innovation-research/experiments/replay-b15-BrtivZta) · [代码](../work/innovation-research/experiments/replay-b15-BrtivZta/src/validate.py) · [配置](../work/innovation-research/experiments/replay-b15-BrtivZta/config) · [评价](../work/innovation-research/experiments/replay-b15-BrtivZta/src/validate.py) · [报告](../work/innovation-research/experiments/replay-b15-BrtivZta/results/blocks.md)。见原结论

replay-b15-BrtivZta


#### transformer-branch-reuse-pilot · transformer-branch-reuse-pilot

[目录](../work/innovation-research/experiments/transformer-branch-reuse-pilot) · [代码](../work/innovation-research/experiments/transformer-branch-reuse-pilot/check_branch_reuse.py) · [评价](../work/innovation-research/experiments/transformer-branch-reuse-pilot/check_branch_reuse.py)。见原结论

transformer-branch-reuse-pilot


## W 系列


#### W47 · W47 保留 B3 研究成果，暂不认定为独立创新点二

[目录](../work/innovation-research/experiments/innovation2-b3-ablation-wave47) · [代码](../work/innovation-research/experiments/innovation2-b3-ablation-wave47/src/main_stats47.py) · [配置](../work/innovation-research/experiments/innovation2-b3-ablation-wave47/config) · [评价](../work/innovation-research/experiments/innovation2-b3-ablation-wave47/src/compare45.py) · [依据](../work/innovation-research/experiments/innovation2-b3-ablation-wave47/reports/W47_Prior_Control.md) · [报告](../work/innovation-research/experiments/innovation2-b3-ablation-wave47/reports/W47_Decision.md) · [复现](../work/innovation-research/experiments/innovation2-b3-ablation-wave47/reports/W47_Reproduction_Commands.md)。see independent assessment, no formal promotion

有可复现的计算收益和数值方法价值。新增度量共享没有超过同条件下的普通向量化和历史内核，现阶段不足以单独确立第二创新点。 不调整原门槛，不替换冻结实现。  
固定对象复用，全部度量向量化并保留正序 FP64 归约的 Y，原生比 SciPy workers 从 44.521 秒降到 40.437 秒，严格从 44.325 秒降到 40.127 秒。完整重构降时 9.17% 和 9.47% ，CPU 核秒减少 22.22% 和 22.55% 。两协议各 84/84 个组成复现参考轨迹、物理账本与 CIF 字节，严格零超支。相对原普通 NumPy 对照 N，全程降时 4.45%、4.36…


#### W44 · W44 决策 STOP

[目录](../work/innovation-research/experiments/innovation2-b3-baselines-wave44) · [代码](../work/innovation-research/experiments/innovation2-b3-baselines-wave44/frozen-source/slices-inverse-generation/archive/project/experiments/P401_P406_ordered_fp64_algorithm_refinement/src/kernel.py) · [配置](../work/innovation-research/experiments/innovation2-b3-baselines-wave44/config) · [评价](../work/innovation-research/experiments/innovation2-b3-baselines-wave44/src/analyze44.py) · [依据](../work/innovation-research/experiments/innovation2-b3-baselines-wave44/reports/W44B_Modern_Baseline_Review.md) · [报告](../work/innovation-research/experiments/innovation2-b3-baselines-wave44/reports/W44_GO_STOP_Decision.md) · [复现](../work/innovation-research/experiments/innovation2-b3-baselines-wave44/reports/W44_Reproduction_Commands.md)。see independent assessment, no formal promotion

不进入创新点二正式独立确认。 保留冻结 B3、历史成果和数值机制说明。W44 测得了专用批内核的局部优势，但现有实现的完整重构更慢，求解语义与预算正确性也均有通用实现能达到。这项结论只针对当前版本作为独立第二创新点的证据资格。  
W43 根据历史配对证据将 B3 列为优先候选，当时尚缺新版有序 workers 的等资源实测。W44 在同一个现代栈直接完成对照。主试验 36 次 B3 请求在求解期间观测到约 6.749 秒垃圾回收，A1 约 0.001 秒。B3 每次构造两个 SLICES 对象，源码显式触发回收，常驻 D01 和进程池不必重复构造。局部收益不足以覆盖当前集成成本。没有更改冻结实现，也没有从正式计时扣除这段成本。P406 的旧对照和新对照…


#### W46 · W46 复用版 B3 独立确认未通过

[目录](../work/innovation-research/experiments/innovation2-b3-confirmation-wave46) · [代码](../work/innovation-research/experiments/innovation2-b3-confirmation-wave46/src/runtime44.py) · [配置](../work/innovation-research/experiments/innovation2-b3-confirmation-wave46/config) · [评价](../work/innovation-research/experiments/innovation2-b3-confirmation-wave46/src/analyze46.py) · [报告](../work/innovation-research/experiments/innovation2-b3-confirmation-wave46/reports/W46_Decision.md) · [复现](../work/innovation-research/experiments/innovation2-b3-confirmation-wave46/reports/W46_Reproduction_Commands.md)。see independent assessment, no formal promotion

结论为保留研究成果，暂不把 B3 复用版定为创新点二。 同一台 i9-14900K 上，完整重构降时和 CPU 核秒节省均在新组成上复现。预注册要求两个协议同时通过，唯一未通过项是严格预算完整重构的降时点估计。用户仅授权这一套独立确认规则，正式认定保留。  
2026-12-13 完成。84 个新持出组成，三档各 28 个，4 个实现，2 个停止协议，每例 3 轮，合计 2,016 次完整 P96 重构。统计单位是 84 个组成。主对照是 SciPy 1.16.3 的常驻三进程有序 workers，严格预算下配同样的整组预留语义。  
严格预算三轮降时 4.40%、5.37%、4.20%。按预注册口径，43.789 秒降到 41.844 秒，距离 5% 还差 0.245 秒。全部三轮直接合计降时 4.66%，加各自一次性构造费用后为 4.49%。没有剔除慢例，没有将 W45 先导并入持出，也没有改用核秒单独验收。


#### W45 · W45 决策 复用机制有效，保留为补证候选

[目录](../work/innovation-research/experiments/innovation2-b3-reuse-wave45) · [代码](../work/innovation-research/experiments/innovation2-b3-reuse-wave45/src/runtime44.py) · [配置](../work/innovation-research/experiments/innovation2-b3-reuse-wave45/config) · [评价](../work/innovation-research/experiments/innovation2-b3-reuse-wave45/src/analyze45.py) · [报告](../work/innovation-research/experiments/innovation2-b3-reuse-wave45/reports/W45_Decision.md) · [复现](../work/innovation-research/experiments/innovation2-b3-reuse-wave45/reports/W45_Design_and_Reproduction.md)。见原结论

结论是有条件继续。 B3 在 W44 暴露的反复构造和回收问题已在独立实验版本 A5 得到解决。在这台机器的固定 CPU 配额下，A5 相对有序 workers 实现了完整重构净收益，也保持了参考求解轨迹和严格预算。保留 A5 作为下一步可确认的实现，原冻结 B3 不替换，W44 对原版的 STOP 不变。


#### W01 · 联合周期位移编辑 六组独立验收

[目录](../work/innovation-research/experiments/innovation2-cross-wave1) · [代码](../work/innovation-research/experiments/innovation2-cross-wave1/src/edit.py) · [配置](../work/innovation-research/experiments/innovation2-cross-wave1/config) · [评价](../work/innovation-research/experiments/innovation2-cross-wave1/src/audit.py) · [报告](../work/innovation-research/experiments/innovation2-cross-wave1/reports/Formal_Decision.md) · [复现](../work/innovation-research/experiments/innovation2-cross-wave1/reports/Reproduction.md)。STOP

STOP，3/6 组达到主基线吞吐线，不能作为已验收的创新点 2。 这是以通过开发门槛的等价预筛版本，在 RTX 4090 上对预先封存的 48 个新组成和六种 Seed 的实测。每组八组成，模型轮换使用 9301、9302、9303。固定共享快版保持真实的三个生成提议和三个 B3 槽；同预算参照与编辑分别都是六提议、三个 B3 槽。18 次从冷启动运行到最终 D4。正式组没有参与算法选择。  
同六候选对照产出 128、联合属性容差命中且唯一 79；联合编辑为 130、81。两臂各得到 139 份合理 CIF，合并合理唯一吞吐为 108.81 → 108.96 CIF/min ，提高 0.13% 。48 个组成中只有 3 个触发编辑，4 个编辑得到真实 B3 执行。新增合理唯一结构全部来自 E 组，新增耗时使该组相对同六候选的净吞吐只提高 1.45%。A、C、D、F 无编辑动作，差异属于原六候选策略及每次冷进程、重构…


#### W02 · 精确草稿的 CPU 轮次审计

[目录](../work/innovation-research/experiments/innovation2-cross-wave2) · [代码](../work/innovation-research/experiments/innovation2-cross-wave2/src/draft_replay.py) · [报告](../work/innovation-research/experiments/innovation2-cross-wave2/reports/Draft_Evidence.md)。见原结论

另有 2 步、4 步对照。Q07 的边状态检索甚至低于原始后缀检索。免训练前边复制优于三种带历史索引比较的候选。历史正式 B 组在原交付计数下需要约 67% 的已观察解码区间完全进入墙钟节省才能过线，压力 J 块在保持原交付时去掉整个实测解码区间也不足。45.22% 是开发组的轮次比例，不能当成 B 组或任意组的真实 GPU 提速。未启动新草稿 GPU 原型。 逐池和逐方法统计 · 计时基准 · REST  
每次离线模拟先按当前可见词元草拟，再读取归档目标采样。逐词命中就保留草稿，首次失配就保留目标真实词元并从新前缀继续。全段匹配时假设同一验证可额外采下一词。六条候选中最长的实际轮数作为该池乐观批轮数。作为条件性轮次估算，它假定六条序列可以独立推进，块验证无需比单 Token 付更高延迟，额外 draft、cache 与 GPU 数值一致性均需实测。  
当前证据不足以将精确草稿单独放行。 384 条 Q01 候选按块交叉核对。另取 Q07 开发集 24 个不同组成、144 条候选，检索库仅用 Q01。保留了一条按原预算结束的 LENGTH_LIMIT 轨迹。每个真实词元用冻结 C2 规则核对。正式六组资料只用于读取原有计时包络。


#### W03 · 低秩周期编辑与三维合并归因

[目录](../work/innovation-research/experiments/innovation2-cross-wave3) · [代码](../work/innovation-research/experiments/innovation2-cross-wave3/src/cycle.py) · [报告](../work/innovation-research/experiments/innovation2-cross-wave3/reports/Geometry_Evidence.md)。见原结论

闭式更新正确，当前谱指标未证明能挑出有效编辑。 设关联矩阵为 B，周期位移为 T。对 B 的列空间做正交消去后得到环残差 R。交换两行位移只加入一个秩一扰动，环空间 Gram 更新至多涉及由位移差与原残差之差张成的二维子空间。实现复用一次拉普拉斯伪逆。Q01 实际 B3 交付的 11 个单槽和 19 个联合编辑输入逐个用全量求解验证，最大绝对误差分别为 3.55e−15 和 4.44e−15。  
单槽编辑中，7 个编辑结果在所属三候选组中为唯一。其对数特征值距离中位数为 0.365，其他编辑为 0.420。联合编辑里，严格要求某份编辑结构在同组内没有其它成员时，有 6 份满足，对应谱距离中位数 0.413，其它 13 份为 0.474。联合方案有多个被编辑候选可能共享一个新增类，独立编辑是否唯一与整组合计净增数量属不同口径。谱距离在两个子面板都有明显重叠，当前证据不支持按更大谱差选编辑。 低秩更新及逐编辑结果


#### W04 · 原子声明置换与约束保持生成

[目录](../work/innovation-research/experiments/innovation2-cross-wave4) · [代码](../work/innovation-research/experiments/innovation2-cross-wave4/src/audit_live.py) · [配置](../work/innovation-research/experiments/innovation2-cross-wave4/config) · [评价](../work/innovation-research/experiments/innovation2-cross-wave4/src/audit_live.py) · [报告](../work/innovation-research/experiments/innovation2-cross-wave4/reports/Orbit_Evidence.md)。见原结论

在同一组成和属性条件下，前三个候选槽保留原始提示，后三个候选槽使用少量原子声明置换。算法从循环与反向顺序构造可复现的候选置换，最大化相对于已选顺序的最小 Hamming 距离。原 MatterGPT 权重和生成温度、Top-k、Top-p、候选槽和各槽随机带保持原合同。置换是生成之前的输入干预。把输出逆输运至原元素清单和站点序号后，使用冻结 C2 和原生 SLICES 校验，再在原三个槽运行 B3 和 E3/D4。正式程序将这…  
用冻结模型在 CPU 上重放 Q01 的 24 个组成，覆盖三份权重。原六候选重放逐词与 144/144 份真实归档相同。改变后三槽的前缀后，18/24 个组成出现原候选池未见的规范周期图键。可用连通满秩图候选由 135 降至 131，累计图键类从 103 升至 105。按每组成旧交付缺额截断，能覆盖 4 个潜在缺额，相对旧实绩 59 份约为 6.78% 的代理机会。此值用于开发筛查。原 B3、E3/D4 三维合理性和数量须由…


#### W05 · 冻结 checkpoint 的精确恢复审计

[目录](../work/innovation-research/experiments/innovation2-cross-wave5) · [代码](../work/innovation-research/experiments/innovation2-cross-wave5/src/checkpoint.py) · [配置](../work/innovation-research/experiments/innovation2-cross-wave5/config) · [评价](../work/innovation-research/experiments/innovation2-cross-wave5/src/checkpoint.py) · [报告](../work/innovation-research/experiments/innovation2-cross-wave5/reports/Cold_Start_Evidence.md)。见原结论

原模型的启动路径先按正常训练模型方式初始化，再从锁定 checkpoint 拷贝全部参数。试验保留原始权重文件 SHA256、模型定义、严格 state_dict 键检查和数值精度。比较两种优化。第一种在 Meta 设备创建模型并映射权重；第二种只在隔离的启动进程里跳过稍后必被覆盖的初始化，然后直接赋值。记录 CPU 首次就绪、真实首次推理以及检查点和前向散列。新旧方法轮流先运行，三个权重各做两次配对，Linux 系统缓存按正…  
典型的 0.58 秒模型准备收益几乎没有传到首个 B3。A 组第一次原生请求的等待加服务从约 0.139 秒变为 0.726 秒。B 组相应从约 0.127 秒变为 0.668 秒。计时包括原生进程就绪等待，不能称单次解析算法慢了同样的量。C 组较早完成的最后 B3 不能仅由权重恢复解释。当前版本没有稳定端到端增益，保留等价加载模块及阶段证据。 逐组证据 · 实验协议


#### W06 · 原生校验依赖切片与联合冷启动

[目录](../work/innovation-research/experiments/innovation2-cross-wave6) · [代码](../work/innovation-research/experiments/innovation2-cross-wave6/src/audit_live.py) · [评价](../work/innovation-research/experiments/innovation2-cross-wave6/src/audit_live.py) · [报告](../work/innovation-research/experiments/innovation2-cross-wave6/reports/Native_Slicing_Evidence.md)。见原结论

程序切片保持本轮实测输出，端到端吞吐仍未达到创新点 2 标准。 从冻结 SLICES 原生校验函数沿 self 方法引用求调用闭包。保留原 check_SLICES、from_SLICES、_first_element_index、convert_graph 的 AST，以及冻结 Grammar.native 的 NumPy 随机数保护和缓存策略。用 Python 符号表提取可达的全局依赖并校验源码 SHA256。原模块保留。…  
CPU 每次核对 720 条，包含 Q01 的 384 条、Q07 开发的 144 条以及 192 条短序列或格式挑战。两个冷进程交替顺序的比较均为 720/720 相同，原生通过数为 572。切片校验器的 CPU 就绪中位数提前 1.90 秒 。GPU 用现有 24 个开发组成复现第五轮发现的等待，复用组成是刻意控制输入与 B3 工作量，结果属于开发消融。每组对照固定共享快版、只切片以及切片加等价加载三个独立冷进程。候选和重…


#### W07 · 第七轮 B 组失效归因、因果触发与 4090 关口

[目录](../work/innovation-research/experiments/innovation2-cross-wave7) · [代码](../work/innovation-research/experiments/innovation2-cross-wave7/src/audit.py) · [配置](../work/innovation-research/experiments/innovation2-cross-wave7/config) · [评价](../work/innovation-research/experiments/innovation2-cross-wave7/src/audit.py) · [报告](../work/innovation-research/experiments/innovation2-cross-wave7/reports/Trigger_Decision.md)。见原结论

在旧开发组 JVASP-79050，原六候选从原提议槽 1、2、5 送入冻结 B3，三个端点的三维类为 0、1、2 。对后三槽无条件置换后，实际送入的是 1、2、4 ，三维类为 0、1、0 。第 5 槽原方案连通且绕行秩为 3。它的置换版本从原生入口通过，但有两个分量、绕行秩为 2，未占提交槽。被选中的置换第 4 槽通过 B3 和全部冻结合理性，最终与原第 1 槽的结构距离约 5.3e−9，冻结 E3 把两者并入同一类。原第 …  
同六对照交付 57。商图门控为 57，合并吞吐 −4.93% 。逐槽保护为 56，合并吞吐 −6.83% 。两种门控各有四个置换后的提议实际进入 B3，真实端点没有带来足量净增。第七轮 STOP ，本轮正式六组不启用。筛查已进入第八轮，以两个实际可见的短前缀做选择并保留原类。 12次合规运行 · 仅供审计的先导 · 下一轮50项  
原第 5 槽与原第 2 槽在前 24 个自由词元完全一致，第 25 个才分叉。到 32 个自由词元时，六条原候选中有四类完全不同的有序前缀，第 5 槽已成为独立类。旧前三槽规则看不到它。在六条上做 32 词元观察后，精确类保护和商图无新增门控都保留第 5 槽。前轮历史结果支持整臂回退，混合槽的产出不能由历史拼接。 B组实际结构、输入及50项筛查 · 筛查矩阵


#### W08 · 第八轮 双视图前缀的 4090 实测

[目录](../work/innovation-research/experiments/innovation2-cross-wave8) · [代码](../work/innovation-research/experiments/innovation2-cross-wave8/src/screen_views.py) · [配置](../work/innovation-research/experiments/innovation2-cross-wave8/config) · [评价](../work/innovation-research/experiments/innovation2-cross-wave8/src/screen_views.py) · [报告](../work/innovation-research/experiments/innovation2-cross-wave8/reports/Decision.md)。STOP

比较置换和原声明的 32 个自由词元前缀，只有颜色商图 WL 类增加且原有规范周期图类全部保留，才切换后三槽中的部分槽。保留选中分支的 KV 状态并继续生成。备选前缀在出现 EOS 前终止，任何已完成的原提议均保留。审计确认每组成仍只有六条最终提议，B3 仍限三个槽。固定共享快版沿用其历史真实三提议设置。  
STOP。 两个开发门槛均未通过，正式六组未启动。下一轮实测把判定提前到第一个自由词元之前，检验能否免去试探生成。 50 项前缀筛查 · 逐组原始审计


#### W09 · 第九轮 首词元门控的 4090 实测

[目录](../work/innovation-research/experiments/innovation2-cross-wave9) · [代码](../work/innovation-research/experiments/innovation2-cross-wave9/src/audit.py) · [配置](../work/innovation-research/experiments/innovation2-cross-wave9/config) · [评价](../work/innovation-research/experiments/innovation2-cross-wave9/src/audit.py) · [报告](../work/innovation-research/experiments/innovation2-cross-wave9/reports/Decision.md)。STOP

原声明预填后读取首个 C2 合法动作的 Top-p 支持比例。小于 0.50 才替换后三个声明，否则保留原六候选。置换只重复提示预填，六个最终提议共享各自原来的随机带。没有另外生成自由词元。固定共享快版保留实际三提议／三 B3 槽，原六与试验臂均为六提议／三 B3 槽。  
合并 24 个新组成，原六候选和门控均交付 59 份，冷启动至末次 D4 合计由 34.693 秒增至 36.534 秒，吞吐 −5.04% 。合理总数均为 70，两项属性同时命中的唯一交付均为 30。三个组成触发，共置换九槽，九条均未进入 B3。没有废弃已经完成的提议。旧组成回放的增益未能迁移。


#### W10 · 第十轮 单次并行预填的 4090 实测

[目录](../work/innovation-research/experiments/innovation2-cross-wave10) · [代码](../work/innovation-research/experiments/innovation2-cross-wave10/src/screen.py) · [配置](../work/innovation-research/experiments/innovation2-cross-wave10/config) · [评价](../work/innovation-research/experiments/innovation2-cross-wave10/src/screen.py) · [报告](../work/innovation-research/experiments/innovation2-cross-wave10/reports/Decision.md)。STOP

比较原声明和置换声明的元素对及自环类别预期覆盖。同一个 CUDA batch 一次预填后决定是否使用后三槽的变体。落选时从原声明状态复制提示 KV 和 logits，原槽随机带保留。所有动作都在首个自由词元前完成。无额外自由词元、无重复预填、无已完成提议废弃。试验臂和原六候选仍是六提议／三 B3 槽。固定快版沿用历史真实三提议／三槽。  
STOP。 正式六组未启动。后续受保护的置换入槽实验直接检验合格生成候选能否带来新的有效交付。 50项筛查 · 逐组审计 · 跨轮候选入槽损失


#### W11 · 第十一轮 保护原第 5 槽的 4090 实测

[目录](../work/innovation-research/experiments/innovation2-cross-wave11) · [代码](../work/innovation-research/experiments/innovation2-cross-wave11/src/screen.py) · [配置](../work/innovation-research/experiments/innovation2-cross-wave11/config) · [评价](../work/innovation-research/experiments/innovation2-cross-wave11/src/screen.py) · [报告](../work/innovation-research/experiments/innovation2-cross-wave11/reports/Decision.md)。STOP

四条原声明与至多两条置换声明一次预填，原第 5 条保留。已有三候选经原生合规和拓扑筛查，在两条锚点都合格的前提下，最多允许一个具有更大元素对边多重集边际距离的置换候选入槽。基于部署可见的完整生成提议，且在 B3 前决定。输入位次保护使旧 JVASP-79050 仍交付原来 3 份。未确认的历史混合三元组保留 UNKNOWN。  
合计 24 个新组成，交付 54 → 53（−1.85%） ，冷启动至最后 D4 用时 37.872 → 35.445 秒 ，吞吐 +4.87% 。合理数 70 → 67 ，联合属性命中的唯一交付均为 39。置换后的候选在三个组实际进入 B3 的次数为 3、4、3。总计 9 个组成的入槽顺序或候选与同池默认选择不同。一次预填，原第 5 槽与原六对照提议完全一致，试验臂和原六对照均固定六提议和三个 B3 请求，无完成提议被废弃。  
STOP。 保护 B 组的机制已复现。开发组的数量、吞吐与合理性护栏未同时通过，正式六组未启用。下一轮转向相同物理起点下的声明重排，减少改序时对首条出边源原子的同时干预。 50项筛查 · 4090审计


#### W12 · 第十二轮 同一物理起点的声明置换

[目录](../work/innovation-research/experiments/innovation2-cross-wave12) · [代码](../work/innovation-research/experiments/innovation2-cross-wave12/src/screen.py) · [配置](../work/innovation-research/experiments/innovation2-cross-wave12/config) · [评价](../work/innovation-research/experiments/innovation2-cross-wave12/src/screen.py) · [报告](../work/innovation-research/experiments/innovation2-cross-wave12/reports/Decision.md)。STOP

锁定原第 1 个物理原子，用冻结模型读取同一物理起点下不同声明的首个自由动作。原第 1、2、5 槽不变。第 3、4、6 槽仅在首边类别期望覆盖严格增大时使用相应声明。过程一次预填，保持同槽原随机带，没有丢弃已生成候选。旧 JVASP-79050 在固定起点后其余声明相同，生成侧自动退回原六方案。原六对照和试验各六提议／三 B3 槽，固定共享按真实三提议／三槽。  
相对原六候选，交付 56 → 60（+7.14%） ，完整吞吐 99.55 → 102.07 份/min（+2.53%） 。合理数 64 → 63 ，联合属性命中的唯一交付 40 → 38 。54 条置换提议中 21 条实际进入 B3。若维持 60 份交付，三组合计完整时间需要严格小于 34.441 秒才到同预算吞吐门槛，本轮为 35.270 秒，相差约 0.829 秒。A 组新获 3 份。B 组新获 1 份。C 组一增一减。…  
STOP。 数量通过，吞吐和质量护栏未通过，正式六组仍封存。 50项CPU筛查 · RTX 4090逐组原始审计 · 逐组成收益与耗时归因


#### W13 · 第十三轮 更严格的首边碰撞门控

[目录](../work/innovation-research/experiments/innovation2-cross-wave13) · [代码](../work/innovation-research/experiments/innovation2-cross-wave13/src/screen.py) · [配置](../work/innovation-research/experiments/innovation2-cross-wave13/config) · [评价](../work/innovation-research/experiments/innovation2-cross-wave13/src/screen.py) · [报告](../work/innovation-research/experiments/innovation2-cross-wave13/reports/Decision.md)。STOP

根据第十二轮开发组成，锁定元素对和自环类别的两两碰撞期望降幅必须大于 2.9469 才启用同起点置换。在一次并行预填里作出选择，留组回放由 56 到 61 份，联合属性命中由 40 到 41 份。回放使用的每个组成结果都来自该组成实际跑过的一套完整端点，未拼接其完整时钟或未知结构。  
24 个新组成合计 57 → 58（+1.75%） ，完整耗时由 33.668 秒增至 35.131 秒，吞吐 −2.48% 。合理数保持 69，联合属性命中唯一数 32 → 33 。十个组成共切换 27 个置换槽，11 个实际进入 B3，没有废弃已完成提议。固定共享快版和该试验臂吞吐分别为 93.23 和 99.06 份/min。该开发合计仅用于参照。  
STOP。 历史回放的数量幅度未能得到独立验证，吞吐也未过门。正式六组保持封存。下一轮检查冻结权重对同一原子多重集不同声明顺序的逐位置似然，检验能否提前识别会损害结构质量的置换。 50项筛查与完整端点 · RTX 4090 逐组审计


#### W14 · 第十四轮 冻结模型的声明顺序似然

[目录](../work/innovation-research/experiments/innovation2-cross-wave14) · [代码](../work/innovation-research/experiments/innovation2-cross-wave14/src/screen_fit.py) · [配置](../work/innovation-research/experiments/innovation2-cross-wave14/config) · [评价](../work/innovation-research/experiments/innovation2-cross-wave14/src/screen_fit.py) · [报告](../work/innovation-research/experiments/innovation2-cross-wave14/reports/Decision.md)。STOP

合计交付 58 → 64（+10.34%） ，合理数保持 69，联合属性命中唯一数 36 → 40 。16 个组成启用置换，46 个实际改变声明的提议中 18 个占 B3 槽。零已完成提议被废弃。冷启动到 D4 由 34.560 秒增至 36.927 秒，合理唯一吞吐 100.69 → 103.99 份/min（+3.27%） 。若维持已观测交付，要严格通过 5% 开发吞吐门槛，合计耗时必须小于 36.320 秒，当前差约 0…  
STOP，保留候选算法。 正式六组未启用。第十五轮只变更曾独立验证过的等价启动，使用真正四臂在新组成隔离耗时成本。 50项似然筛选 · 4090完整结果 · 下一轮延迟敏感性


#### W15 · 第十五轮 似然置换与等价启动独立复验

[目录](../work/innovation-research/experiments/innovation2-cross-wave15) · [代码](../work/innovation-research/experiments/innovation2-cross-wave15/src/compare_startup.py) · [配置](../work/innovation-research/experiments/innovation2-cross-wave15/config) · [评价](../work/innovation-research/experiments/innovation2-cross-wave15/src/compare_startup.py) · [报告](../work/innovation-research/experiments/innovation2-cross-wave15/reports/Decision.md)。STOP

原同起点似然门控及随机带保持。新入口使用冻结 checkpoint 精确赋值和原生校验依赖闭包。等价启动与原启动的 144 条提议、各组成所选槽与实际合理 CIF 摘要一致。原六候选、原似然门控及等价启动均为六提议／三 B3 槽。固定共享快版沿用真实三提议／三槽。  
相同似然门控的完整耗时 37.009 → 35.607 秒 ，改进版吞吐相对原启动 +3.94% 。首个 B3 入队提前 1.091–1.103 秒，最终 D4 只提前 0.048–0.824 秒。A 组 JVASP-96183-1 的输入和 54 次迭代一致，B3 墙钟 2.335→4.550 秒，Python 进程 CPU 计时 2.329→2.267 秒，松弛阶段墙钟 0.482→0.927 秒。CPU 排队及后段重叠因…  
STOP。 复验的合格提议完全等价，未能获得稳定的数量增量和开发吞吐。正式六组未启用。 50项时钟敏感性 · 完整逐组结果 · 相同请求阶段归因


#### W16 · 第十六轮 周期商图表示等价性

[目录](../work/innovation-research/experiments/innovation2-cross-wave16) · [代码](../work/innovation-research/experiments/innovation2-cross-wave16/src/check.py) · [评价](../work/innovation-research/experiments/innovation2-cross-wave16/src/check.py) · [报告](../work/innovation-research/experiments/innovation2-cross-wave16/reports/Decision.md)。STOP

STOP。 最优边权／次序把累计 L1 电压减少 581，改写 266 个图。在 96 对代表记录中，环路周期表示 96 对精确相等。95 对成功得到的晶格度量和初始边坐标也精确相等。剩余一对无法恢复上述两个量，仍为 UNKNOWN。现有证据已说明边电压减少本身没有提供新的重构初值。没有依据为这个代理增量增加 RTX 4090 或 B3 预算。下一轮改为在生成时对齐不同声明视图的端点概率，算法介入早于 B3。 50项与日志 ·…


#### W17 · 第十七轮 跨视图首动作概率校准与正式六组

[目录](../work/innovation-research/experiments/innovation2-cross-wave17) · [代码](../work/innovation-research/experiments/innovation2-cross-wave17/src/screen_blend.py) · [配置](../work/innovation-research/experiments/innovation2-cross-wave17/config) · [评价](../work/innovation-research/experiments/innovation2-cross-wave17/src/screen_blend.py) · [报告](../work/innovation-research/experiments/innovation2-cross-wave17/reports/Decision.md)。见原结论

保留同起点声明置换、一次提示预填和三个原声明槽。解码首个动作前，把备选声明的端点概率映回同一物理原子索引。以原声明分布为参照，对备选声明做有限对数比校准，之后仍由冻结 C2 合法掩码和原采样器裁决。没有增加模型前向或重构候选。未校准版仅去掉第一步概率校准，其余一致。  
两版均只在 A、C、D 三组 相对固定共享快版按全程时钟超过 10%。未校准置换在 B +8.71%、E −7.95%、F +6.27% 。首动作校准在相应三组为 −0.10%、−5.39%、+1.70% 。相对等预算的原六候选，正式交付均为 109 → 111（+1.83%） ，冷启动吞吐分别为 +4.53% 和 +2.37% 。正式首动作校准实际改变 12 条首动作，5 条进入 B3。  
正式结论为 STOP，原子声明置换尚不够作为已通过的创新点 2。 C2、B3、E3、D4 和 checkpoint 冻结，R2 没有变动。按照用户要求继续新一批，正式组的结构结果不会进入后续开发选择。 50项筛查 · 六组原始统计与差额 · 开发审计 · 正式首动作检查


#### W18 · 第十八轮 首边平移量校准

[目录](../work/innovation-research/experiments/innovation2-cross-wave18) · [代码](../work/innovation-research/experiments/innovation2-cross-wave18/src/screen_voltage.py) · [评价](../work/innovation-research/experiments/innovation2-cross-wave18/src/screen_voltage.py) · [报告](../work/innovation-research/experiments/innovation2-cross-wave18/reports/Decision.md)。STOP

下一轮继续推进可独立测量的 Transformer 提示处理路径。比较同一层内并行填充 KV 和原逐词元提示处理，生成候选预算和冻结评价标准保留。  
STOP。 在历史开发的 24 个组成上，最强配置的平均首边类期望增量为 0.01163。按与冻结采样器一致的词表顺序和共享随机带，先算出至少一条候选改变首边平移 Token 的概率。即使此类组成随后都满额，50 项里最宽的条件期望也只增加 0.172 份合理唯一 CIF 。该数依赖已观察到的首边端点和 CPU 概率，不能外推成未知组成的严格收益上界。开发证据不足以追加 GPU 或 B3 重构。 50项筛查


#### W19 · 第十九轮 MatterGPT 整段提示并行预填

[目录](../work/innovation-research/experiments/innovation2-cross-wave19) · [代码](../work/innovation-research/experiments/innovation2-cross-wave19/src/compare_timing.py) · [配置](../work/innovation-research/experiments/innovation2-cross-wave19/config) · [评价](../work/innovation-research/experiments/innovation2-cross-wave19/src/compare_timing.py) · [报告](../work/innovation-research/experiments/innovation2-cross-wave19/reports/Decision.md)。STOP

与同规则逐词元提示相比，生成调用三组合计少用约 1.34 秒 。完整冷启动到 D4 三组变化为 A 慢 0.333 秒、B 慢 0.025 秒、C 快 0.266 秒。生成端提速未稳定落到关键路径。相对原六候选，数量 63 → 66（+4.76%） ，完整吞吐 +0.43% ，质量护栏通过。固定共享实际三提议／三 B3 槽。其余同六对照和试验各六提议／三 B3 槽。  
把原先逐词元填充双条件流 KV 改为逐层整段因果计算。冻结权重、原子声明似然门控、开始采样后的 C2、B3、E3、D4 保持。CPU 的 50 个数值用例没有改变首动作 Top-p 支持。GPU 的 144 条提议、24 个组三候选的入槽顺序和存档 CIF 摘要均与逐词元预填一致。没有额外完成或丢弃候选。  
STOP。 真实算法节省了 Transformer 生成调用耗时，但该系统的正式开发双门槛未通过，正式六组不启动。 50项CPU数值对照 · 4090完整对照 · 实际阶段时间差


#### W20 · 第二十轮 首边联合解码上界

[目录](../work/innovation-research/experiments/innovation2-cross-wave20) · [代码](../work/innovation-research/experiments/innovation2-cross-wave20/src/screen_joint.py) · [评价](../work/innovation-research/experiments/innovation2-cross-wave20/src/screen_joint.py) · [报告](../work/innovation-research/experiments/innovation2-cross-wave20/reports/Decision.md)。STOP

第二十轮 首边联合解码上界  
STOP。 对 24 个开发组成重算真实的端点与平移 Token 联合概率。首边期望覆盖增量最大为每组成约 0.065 类。50 种规则中，在任何首边被改动的组成随后都满额的假设下，相对现有置换的 61 份实际交付，最大的条件期望增量是 1.425 份 。达到 5% 期望相对增量需超过 3.05 份。现有计算还未扣除枚举条件分布产生的额外前向开销。由于没有端点收益证据，本轮无新的 B3 重构或 GPU 验收。 50项规则与计算


#### W21 · 第 21 轮 中段绕行秩引导

[目录](../work/innovation-research/experiments/innovation2-cross-wave21) · [代码](../work/innovation-research/experiments/innovation2-cross-wave21/src/live.py) · [配置](../work/innovation-research/experiments/innovation2-cross-wave21/config) · [评价](../work/innovation-research/experiments/innovation2-cross-wave21/src/screen.py) · [报告](../work/innovation-research/experiments/innovation2-cross-wave21/reports/Decision.md)。STOP

相对原六，交付保持 52 ，吞吐 90.31 → 83.51 份/min（−7.53%） 。八条实际改写在原 C2 合法和原 Top-p 支持内，四条进入 B3；所有未改写候选及第一处改写之前的真实前缀与同预算对照一致。计时包含完整冷启动和 D4。加载试探在出样前报错，修复解析原推理封装的方式后重跑。试探输出与验收分开。无模型训练，R2 保留。  
STOP 。开发双门未通过，正式组封存。 CPU 50 项 · RTX 4090 审计


#### W22 · 第 22 轮 中段等价类内的单步碰撞分离

[目录](../work/innovation-research/experiments/innovation2-cross-wave22) · [代码](../work/innovation-research/experiments/innovation2-cross-wave22/src/screen.py) · [配置](../work/innovation-research/experiments/innovation2-cross-wave22/config) · [评价](../work/innovation-research/experiments/innovation2-cross-wave22/src/screen.py) · [报告](../work/innovation-research/experiments/innovation2-cross-wave22/reports/Decision.md)。STOP

50 项 CPU 筛查比较了索引边严格匹配、胞元规范化匹配和商图匹配。在六条冻结轨迹的相同步，保留同胞类中的原动作，只给其余一个槽寻找 C2 合法且不会降低模秩潜力的额外位移。该步允许考虑原 Top-p 之外仍有冻结模型概率的位移。所有回放中的原动作核对为 963/963。  
最宽的实际激活为 3/64 个旧组成 ，其中只覆盖 1 个旧未满额 Oracle 组成。对每条规则，取其全部激活组成即刻填满三槽的宽松数量上界，最大的增量只为 3 份 。原 A3 交付 161 份，历史相对过 5% 至少要多 9 份。上界只约束该旧数据中已见轨迹和这 50 项触发条件。没有用旧数据直接判断反事实结构的真实合理性。  
STOP。 保留定义、脚本和原始激活记录。无新 B3 或 RTX 4090 计时。GPU 预算交给中段相似触发的短时采样窗口。 50 项历史试验 · 逐规则数量上界


#### W23 · 第 23 轮 中段相似分支的短时采样窗口

[目录](../work/innovation-research/experiments/innovation2-cross-wave23) · [代码](../work/innovation-research/experiments/innovation2-cross-wave23/src/live.py) · [配置](../work/innovation-research/experiments/innovation2-cross-wave23/config) · [评价](../work/innovation-research/experiments/innovation2-cross-wave23/src/screen.py) · [报告](../work/innovation-research/experiments/innovation2-cross-wave23/reports/Decision.md)。STOP

第 23 轮 中段相似分支的短时采样窗口  
共激活 20 个分支，实际改变 1 条且进入 B3。其余分支与原六候选逐条匹配。交付保持 58 ，完整吞吐 93.88 → 86.10 份/min（−8.29%） 。一次启动因推理张量作用域报错，修复后重启，失败先导没有完成提议。守护的 EOS 相位和所有冻结流程仍保留。


#### W24 · 第 24 轮 未完成分支的 KV 状态移植

[目录](../work/innovation-research/experiments/innovation2-cross-wave24) · [代码](../work/innovation-research/experiments/innovation2-cross-wave24/src/live.py) · [配置](../work/innovation-research/experiments/innovation2-cross-wave24/config) · [评价](../work/innovation-research/experiments/innovation2-cross-wave24/src/screen_graft.py) · [报告](../work/innovation-research/experiments/innovation2-cross-wave24/reports/Decision.md)。STOP

完成 50 项 CPU 筛查。只在生成中段考虑未结束的六个活分支，供体须已有更成熟的周期绕行，并且下一端点有真实支持的不同延续。775 次真实下一词元与 CPU 回放完全匹配。50 项中最大旧面板交付空间仅 1 份 ，最多覆盖一个旧 Oracle 不足三个的组成。值得接续的候选供体不多，且观察到的最优策略并未触及旧已知失败候选。


#### W25 · 第 25 轮 即将选中的第二端点冲突

[目录](../work/innovation-research/experiments/innovation2-cross-wave25) · [代码](../work/innovation-research/experiments/innovation2-cross-wave25/src/live.py) · [配置](../work/innovation-research/experiments/innovation2-cross-wave25/config) · [评价](../work/innovation-research/experiments/innovation2-cross-wave25/src/screen.py) · [报告](../work/innovation-research/experiments/innovation2-cross-wave25/reports/Decision.md)。STOP

1144 个中段第二端点与真实 GPU 原轨迹全部匹配。50 项按照已发生的前缀结构重合，对原随机带即将产生的同一端点对保留一个锚点，再寻找冻结 C2 支持的不同、候选本身尚未使用的商图边。最大旧面板数量空间 5 份 ，只覆盖 3 个旧 Oracle 未满额组成，也没有触及历史已知失败候选。旧基线为 161，过 5% 需至少 9 份。


#### W26 · 第 26 轮 候选自身的重复周期边

[目录](../work/innovation-research/experiments/innovation2-cross-wave26) · [代码](../work/innovation-research/experiments/innovation2-cross-wave26/src/live.py) · [配置](../work/innovation-research/experiments/innovation2-cross-wave26/config) · [评价](../work/innovation-research/experiments/innovation2-cross-wave26/src/screen.py) · [报告](../work/innovation-research/experiments/innovation2-cross-wave26/reports/Decision.md)。STOP

在只读的旧 Q01 轨迹上筛了 50 项。使用真实冻结模型重算 270 个候选内重复动作，全部复现原位移。选择保持原 Top-p 支持的单步改写，在 4090 上用新的 24 个组成和三个种子测试。只在冻结 C2 合法掩码内选择，不回退，不额外完成提议。与固定共享快版和原六候选分别对照。  
修改 28 条候选，其中 27 条仍通过原生解析、14 条进入 B3。所有修改都在 C2 活跃状态发生。总交付仍为 55 。相对原六的完整吞吐 +0.57% ，联合属性命中 39 → 40 。窗口没有通过两项开发门槛，正式组未运行。  
STOP 。 50项CPU记录 · 4090独立配置与审计


#### W27 · 第 27 轮 中段非主模态概率保留

[目录](../work/innovation-research/experiments/innovation2-cross-wave27) · [代码](../work/innovation-research/experiments/innovation2-cross-wave27/src/live.py) · [配置](../work/innovation-research/experiments/innovation2-cross-wave27/config) · [评价](../work/innovation-research/experiments/innovation2-cross-wave27/src/screen.py) · [报告](../work/innovation-research/experiments/innovation2-cross-wave27/reports/Decision.md)。STOP

使用中段商图接近触发局部概率转移，保持第一槽、EOS 相位、C2 硬允许动作和各槽随机带。实际下一动作改变时立即结束干预。CPU 50 项已完成。GPU 用 24 个全新的开发组成及三个配对种子。  
57 个候选被激活，27 条完整轨迹发生变化，其中 10 条新轨迹被选进 B3。合计合理唯一交付 58 → 60（+3.45%） ，联合属性命中 39 → 42 。合理总数保持 69。完整时钟 36.076 → 38.754 秒 ，吞吐 96.46 → 92.89 份/min（−3.70%） 。生成调用测得仅增加约 0.25 秒，不能据此把完整流水线时钟差全归因到 GPU 代价。


#### W28 · 第 28 轮 Transformer 的中段注意力历史掩码

[目录](../work/innovation-research/experiments/innovation2-cross-wave28) · [代码](../work/innovation-research/experiments/innovation2-cross-wave28/src/live.py) · [配置](../work/innovation-research/experiments/innovation2-cross-wave28/config) · [评价](../work/innovation-research/experiments/innovation2-cross-wave28/src/screen.py) · [报告](../work/innovation-research/experiments/innovation2-cross-wave28/reports/Decision.md)。STOP

在 50 项 CPU 测试后，选择在第四十八个自由词元遮蔽最多六条较旧的、同一元素对的已完成边。保留最近三条边，八词元后恢复全上下文。C2 一直读取完整图和词元，无附加模型前向，不改原随机带，不增加候选或重构预算。对三组新组成和三个种子完成独立配对。加载预检有一个参数传递错误，修复后的全部运行从冷启动计时，预检不计入任何结果。  
合计 126 个候选视图加掩码，84 条最终序列改变，其中 42 条走入冻结三个 B3 槽。合理唯一交付 58 → 60（+3.45%） ，完整吞吐 97.46 → 97.79 份/min（+0.33%） 。合理总数 72 → 71 ，两属性同时命中的唯一交付 39 → 38 。固定快版使用真实三候选配置，与同预算原六分别报告。  
STOP 。数量、吞吐、质量护栏均未同时通过开发关口。没有启用正式六个组。 50项真实数值预筛 · 4090冷启动审计


#### W29 · 第 29 轮 用已结束同胞结构引导仍在生成的候选

[目录](../work/innovation-research/experiments/innovation2-cross-wave29) · [代码](../work/innovation-research/experiments/innovation2-cross-wave29/src/screen.py) · [评价](../work/innovation-research/experiments/innovation2-cross-wave29/src/screen.py) · [报告](../work/innovation-research/experiments/innovation2-cross-wave29/reports/Decision.md)。STOP

按同时可见的证据工作。结束的候选只提供由生成边直接识别的连接与周期秩代理。对仍在生成中段且其当前图大部分落入已结束图的候选，比较其原随机带下一端点与图之外另一个 C2 合法端点。没有在 EOS 或重构后动已完成候选。  
使用旧开发 64 个组成完成 50 项。 1144/1144 个真实中段端点复现。最多触发 4 个组成 ，这些组原六方案已经全部交付三个合理唯一结构。此面板上的条件数量空间为零，不能推出跨组成严格理论上限。


#### W30 · 第 30 轮 单次中段注意力混合的同一随机带界

[目录](../work/innovation-research/experiments/innovation2-cross-wave30) · [代码](../work/innovation-research/experiments/innovation2-cross-wave30/src/screen.py) · [评价](../work/innovation-research/experiments/innovation2-cross-wave30/src/screen.py) · [报告](../work/innovation-research/experiments/innovation2-cross-wave30/reports/Decision.md)。STOP

在 24 个已跑开发组成中，重新计算相同原始上下文与条件掩码的真实模型概率。10 个历史掩码设计各用 5 档混合强度。按共同均匀随机带的逆 CDF 区间交叠计算候选改变概率，假设任何触发的组成随后都填满三个 B3 槽，得到相对于 56 份同预算基线的条件期望增量上界。50 项中最大仅 2.518 份 ，对应约 4.50%。该上界限于只干预一次和已见开发材料，不估计未知组成及多步干预。  
STOP 。没有开启 GPU 或 B3 重放，也没有把一次下游三维未知的改动记成合理唯一 CIF。 50 项概率对照


#### W31 · 第 31 轮 按周期图相似度分组的多阶段随机流耦合

[目录](../work/innovation-research/experiments/innovation2-cross-wave31) · [代码](../work/innovation-research/experiments/innovation2-cross-wave31/src/live.py) · [配置](../work/innovation-research/experiments/innovation2-cross-wave31/config) · [评价](../work/innovation-research/experiments/innovation2-cross-wave31/src/screen.py) · [报告](../work/innovation-research/experiments/innovation2-cross-wave31/reports/Decision.md) · [复现](../work/innovation-research/experiments/innovation2-cross-wave31/reports/Reproduction.md)。见原结论

在 32、56、80、104 个生成词元后从已发出的边计算分组。每组保留一条锚分支，其他分支共享基础随机流并按秩偏移。一次分组分配随后 24 个词元位置，下一阶段按更新后的图状态重新分组。50 项 CPU 检查由 10 种分组规则与 5 种随机流设计构成。两分支共同二分类分布的压力测试只衡量量化区间分离。  
相对原六候选的交付数量变化为 +1.72%，原始合理数量 71→71，合理唯一且联合属性命中 36→36。  
合理唯一 CIF/min 为固定共享快版 90.31、原六候选 91.27、本轮方法 88.86。  
开发判定 STOP 。交付量与端到端吞吐均须相对等预算原六候选分别严格超过 5%，且质量护栏通过。未达门槛的轮次不使用正式持出组成。正式验收对比固定共享快版，六个组分别严格超过 10%。


#### W32 · 第 32 轮 按周期图状态调整采样区间顺序

[目录](../work/innovation-research/experiments/innovation2-cross-wave32) · [代码](../work/innovation-research/experiments/innovation2-cross-wave32/src/live.py) · [配置](../work/innovation-research/experiments/innovation2-cross-wave32/config) · [评价](../work/innovation-research/experiments/innovation2-cross-wave32/src/screen.py) · [报告](../work/innovation-research/experiments/innovation2-cross-wave32/reports/Decision.md)。见原结论

在相同四个检查点，根据各分支的部分周期图和同组历史，调整随后 24 个位置的端点与周期位移的 CDF 顺序。模型输出的每个词元仍有原来的概率，Top-p 和 C2 合法掩码继续在同一位置应用。50 项 CPU 检查比较 10 组图特征与 5 种自身和同伴特征权重，使用受控分类分布衡量动作分离。  
相对原六候选的交付数量变化为 +0.00%，原始合理数量 70→70，合理唯一且联合属性命中 41→41。  
开发判定 STOP 。交付量与端到端吞吐均须相对等预算原六候选分别严格超过 5%，且质量护栏通过。未达门槛的轮次不使用正式持出组成。正式验收对比固定共享快版，六个组分别严格超过 10%。


#### W33 · 第 33 轮 跨边内三个阶段的随机流联合排列

[目录](../work/innovation-research/experiments/innovation2-cross-wave33) · [代码](../work/innovation-research/experiments/innovation2-cross-wave33/src/live.py) · [配置](../work/innovation-research/experiments/innovation2-cross-wave33/config) · [评价](../work/innovation-research/experiments/innovation2-cross-wave33/src/screen.py) · [报告](../work/innovation-research/experiments/innovation2-cross-wave33/reports/Decision.md)。见原结论

根据已生成的部分图重新分组，每组保留锚分支。把其余分支随后 24 个随机数按每条边的源端点、目标端点和周期位移分成三列，只在各列内部置换已有随机数，并错开不同分支的高分位轨迹。它保持每阶段的原始随机数集合，主动改变词元间的随机依赖。50 项 CPU 检查覆盖 10 种三阶段联动方式与 5 种跨分支安排。  
相对原六候选的交付数量变化为 +0.00%，原始合理数量 71→71，合理唯一且联合属性命中 39→38。  
合理唯一 CIF/min 为固定共享快版 81.40、原六候选 88.19、本轮方法 83.00。  
开发判定 STOP 。交付量与端到端吞吐均须相对等预算原六候选分别严格超过 5%，且质量护栏通过。未达门槛的轮次不使用正式持出组成。正式验收对比固定共享快版，六个组分别严格超过 10%。


#### W34 · 第 34 轮 用原始冻结概率筛查首次分叉

[目录](../work/innovation-research/experiments/innovation2-cross-wave34) · [代码](../work/innovation-research/experiments/innovation2-cross-wave34/src/live.py) · [配置](../work/innovation-research/experiments/innovation2-cross-wave34/config) · [评价](../work/innovation-research/experiments/innovation2-cross-wave34/src/audit_live.py) · [报告](../work/innovation-research/experiments/innovation2-cross-wave34/reports/First_Departure.md)。见原结论

对 Q01 的 64 个归档候选池、384 条生成路径，复算四个解码阶段内的 C2／Top-p 采样概率。共比较 10 种分组规则和 5 种跨阶段随机流方案。每组规则只追踪到归档路径的第一次分叉。第一次分叉前可直接校验采样输出，分叉后未执行续生成和 B3。  
此组规则在归档面板上未达到 5% 对应的生成增量，未提交新一轮 GPU 复验。CPU 重跑的 50 项统计与首次结果逐字节一致。


#### W35 · 第 35 轮 首个窗口提前到第 8 个自由词元后的多阶段协同

[目录](../work/innovation-research/experiments/innovation2-cross-wave35) · [代码](../work/innovation-research/experiments/innovation2-cross-wave35/src/live.py) · [配置](../work/innovation-research/experiments/innovation2-cross-wave35/config) · [评价](../work/innovation-research/experiments/innovation2-cross-wave35/src/screen.py) · [报告](../work/innovation-research/experiments/innovation2-cross-wave35/reports/Decision.md)。见原结论

在第 8、32、56、80 个自由词元后重新编组。每组保留一条锚分支，按照已生成的周期图分组，联合调配同组其他分支接下来的 24 个随机数。50 项 CPU 检查使用真实的冻结模型分类概率，并筛选可实际改变旧前缀延续的候选规则。  
相对原六候选的交付数量变化为 +0.00%，原始合理数量 71→71，合理唯一且联合属性命中 34→34。  
开发判定 STOP 。交付量与端到端吞吐均须相对等预算原六候选分别严格超过 5%，且质量护栏通过。未达门槛的轮次不使用正式持出组成。正式验收对比固定共享快版，六个组分别严格超过 10%。


#### W36 · 第 36 轮 保护周期图锚分支的多阶段协同

[目录](../work/innovation-research/experiments/innovation2-cross-wave36) · [代码](../work/innovation-research/experiments/innovation2-cross-wave36/src/live.py) · [配置](../work/innovation-research/experiments/innovation2-cross-wave36/config) · [评价](../work/innovation-research/experiments/innovation2-cross-wave36/src/screen.py) · [报告](../work/innovation-research/experiments/innovation2-cross-wave36/reports/Decision.md)。见原结论

在分段图状态相似时协调多条轨迹，同时保留由图状态或分支位置选出的锚分支。50 项 CPU 检查比较 10 种保护规则与 5 种随机流组合，确认首次分叉空间后才使用 4090。  
相对原六候选的交付数量变化为 +0.00%，原始合理数量 72→72，合理唯一且联合属性命中 44→45。  
开发判定 STOP 。交付量与端到端吞吐均须相对等预算原六候选分别严格超过 5%，且质量护栏通过。未达门槛的轮次不使用正式持出组成。正式验收对比固定共享快版，六个组分别严格超过 10%。


#### W37 · 第 37 轮筛查和开发验收

[目录](../work/innovation-research/experiments/innovation2-cross-wave37) · [代码](../work/innovation-research/experiments/innovation2-cross-wave37/src/crossover.py) · [配置](../work/innovation-research/experiments/innovation2-cross-wave37/config) · [评价](../work/innovation-research/experiments/innovation2-cross-wave37/src/audit_live.py) · [报告](../work/innovation-research/experiments/innovation2-cross-wave37/reports/Decision.md) · [复现](../work/innovation-research/experiments/innovation2-cross-wave37/reports/Reproduction.md)。见原结论

筛查 50 个独立机制。41 项完成原始文献与项目证据筛查，7 项需训练，本轮留有前置条件。双检查点组合复算 P115 的 104 个组成和三份权重；历史几何哈希近似交付 794→802 ，增量不足且双加载成本未测。以无放回补采为代表的已停止路线放在排除表。Q01 中 189 个三维重复对只包含 67 个文本完全相同的重复对。  
活分支周期片段交叉在 64 个旧组成的 45 个组成触发，其中 14 个属于既有候选池即使使用 Oracle 仍有缺额。假设这些触发组成能全部交付，新增空间最多 22 份。该值仅用于上线筛查。


#### W38 · 第 38 轮开发筛查

[目录](../work/innovation-research/experiments/innovation2-cross-wave38) · [代码](../work/innovation-research/experiments/innovation2-cross-wave38/src/live.py) · [配置](../work/innovation-research/experiments/innovation2-cross-wave38/config) · [评价](../work/innovation-research/experiments/innovation2-cross-wave38/src/screen.py) · [报告](../work/innovation-research/experiments/innovation2-cross-wave38/reports/Decision.md)。见原结论

本轮按 50 个独立机制核对原始研究及项目约束。38 项止于文献和证据准入，10 项缺少训练准入，2 项在冻结模型和旧组成上执行真实 CPU 概率回放。第 37 轮多边交叉、不达标的随机流耦合、单步概率改写、注意力遮蔽和已被排除的无放回补采均未重新计数。 逐项筛查 · 旧路线登记  
- 残差引导 使用已见图中端点欠覆盖的信息生成一个冻结嵌入方向。在 6748 个位置的原 C2／Top-p 对照中出现 0 次原动作不一致。33 个组成能确证首次分叉，只有 2 个属于旧候选低产出组。即使这些组成补满，缺额增量仅 2 份，低于 161 份开发基线要求的 9 份。之后的候选结构和B3终态未知。 CPU 原始统计 · 激活引导先例


#### W39 · 第 39 轮筛查与 RTX 4090 验证

[目录](../work/innovation-research/experiments/innovation2-cross-wave39) · [代码](../work/innovation-research/experiments/innovation2-cross-wave39/src/live.py) · [配置](../work/innovation-research/experiments/innovation2-cross-wave39/config) · [评价](../work/innovation-research/experiments/innovation2-cross-wave39/src/screen.py) · [报告](../work/innovation-research/experiments/innovation2-cross-wave39/reports/Decision.md)。见原结论

50 项独立机制中，34 项停在文献／本地证据准入，15 项需要训练，1 项在冻结模型 CPU 回放后进入 RTX 4090。已停止的图改写、随机流耦合和单步重权未作为第39轮新机制。 候选台账 · 上一轮  
开发判定 STOP 。开发数量和吞吐各须严格超过等预算原六候选 5%。正式六组采用固定共享快版且逐组超过 10%。


#### W40 · W40-D 开发最终判定

[目录](../work/innovation-research/experiments/innovation2-cross-wave40) · [代码](../work/innovation-research/experiments/innovation2-cross-wave40/src/live.py) · [配置](../work/innovation-research/experiments/innovation2-cross-wave40/config) · [评价](../work/innovation-research/experiments/innovation2-cross-wave40/src/analyze.py) · [报告](../work/innovation-research/experiments/innovation2-cross-wave40/reports/W40D_GO_STOP_Decision.md) · [复现](../work/innovation-research/experiments/innovation2-cross-wave40/reports/W40_Reproduction_Commands.md)。STOP

1. 生成新的周期图。 A3 的 164/164 次有效交叉都改变规范化图键，跨 144 次组成运行的候选图重复 145→94。  
STOP。 A3 相对等预算 A0，合理唯一 CIF 334→363（+8.68%） ，全链路合理唯一 CIF/min 95.38→98.67（+3.45%） 。最低交付数为 351 ，以 A3 本次交付量换算允许的总时钟为 217.474 秒。真实 A3 用时 220.743 秒。当前完整路线未能稳定跨过基线或质量门，关闭本轮 W37 路线；历史正结果归档。


#### W41 · W41 最终开发决策

[目录](../work/innovation-research/experiments/innovation2-graph-edit-wave41) · [代码](../work/innovation-research/experiments/innovation2-graph-edit-wave41/src/live_edit.py) · [配置](../work/innovation-research/experiments/innovation2-graph-edit-wave41/config) · [训练相关](../work/innovation-research/experiments/innovation2-graph-edit-wave41/src/train.py) · [评价](../work/innovation-research/experiments/innovation2-graph-edit-wave41/src/benchmark.py) · [依据](../work/innovation-research/experiments/innovation2-graph-edit-wave41/reports/W41A_Literature_and_History_Audit.md) · [报告](../work/innovation-research/experiments/innovation2-graph-edit-wave41/reports/W41_GO_STOP_Decision.md) · [复现](../work/innovation-research/experiments/innovation2-graph-edit-wave41/reports/W41_Reproduction_Commands.md)。STOP

模型在独立数据上超过随机和高频边，但原 MatterGPT 的受限重生成仍更擅长恢复原边，T1 563/1024。编辑器 57/1024。人工掩码分布与真实生成差异存在，等价键变化只能证明图层变动。真实三维增减和完整吞吐以 W41-F 为准。  
STOP。 A3 合理唯一交付 122，相对 A0 119 为 +2.52%，相对同预算人工编辑 A2 117 为 +4.27%。A3 冷启动到最后 D4 为 95.39 CIF/min，相对 A0 +3.18%，相对固定共享快版 +14.64%。


#### W43 · W43 · B3 算法与历史证据复核

[目录](../work/innovation-research/experiments/innovation2-historical-audit-wave43) · [代码](../work/innovation-research/experiments/innovation2-historical-audit-wave43/src/check_lineage.py) · [评价](../work/innovation-research/experiments/innovation2-historical-audit-wave43/src/check_lineage.py) · [报告](../work/innovation-research/experiments/innovation2-historical-audit-wave43/reports/W43_B3_Algorithm_Review.md)。见原结论

结论 B3 有可独立阐述的数值算法贡献。对于冻结的 P96 Stage 2，它在受边界约束的有限差分中批量处理扰动，复现指定串行实现的点内 FP64 算术和求解轨迹，并用真实物理目标求值数提供严格预算规则。证据支持一章面向晶体重建的数值方法。现代并行有限差分的等资源实测、跨版本/跨机器的位级范围、严格预算的常规外部负载收益仍有缺口。  
P403 的 10 份运行记录 逐事件重放。d=36 时，原生两臂均 15,022 次，严格 15,000 上限下均 14,985 次，严格 100 下均 74 次，严格 37 下均 37 次。旧联合回调反例曾把实际 15,318 次目标求值显示为 414 次外层调用并改变停止轨迹。这里的独立贡献是 目标求值计量与完整梯度提交语义 。58 个持出组成中，严格 B0 与 B3 都没有拒绝 FG，不能从主集的速度对照证明预算控制额…  
原生停止协议 将联合 f/g 的账本转换为真实标量求值数，保留 SciPy 在原生迭代边界对 maxfun 的判断。 严格预算协议 在新 FG 开始前一次预留 d+1 条物理求值。命中缓存不新扣物理次数，实际派发按目标行计量，预算不足拒绝整次 FG，终止时保留上一接受迭代，尚无接受迭代时可保留首个完整 FG，首梯度都未获准时回报失败。异常按已执行或保守上界结算，持久日志可以恢复预算账本。冻结归档未验证恢复 SciPy 内部工作…


#### W42 · W42 最终 GO / STOP 决策

[目录](../work/innovation-research/experiments/innovation2-pretrained-edit-wave42) · [代码](../work/innovation-research/experiments/innovation2-pretrained-edit-wave42/src/edit_engine.py) · [配置](../work/innovation-research/experiments/innovation2-pretrained-edit-wave42/config) · [评价](../work/innovation-research/experiments/innovation2-pretrained-edit-wave42/src/evaluate.py) · [报告](../work/innovation-research/experiments/innovation2-pretrained-edit-wave42/reports/W42_GO_STOP_Decision.md) · [复现](../work/innovation-research/experiments/innovation2-pretrained-edit-wave42/reports/W42_Reproduction_Commands.md)。STOP

正式吞吐要求继续保持为六个独立组分别严格超过固定共享快版 10%。正式组六个未使用。C2、B3、E3、D4、MatterGPT 和 W41 checkpoint、R2 已复核。W40/W41 判定和 R3 状态保持原约定。  
STOP。 A3 交付 117 份合理唯一 CIF，相对 A0 113 为 +3.54%，相对 W40 A1 -7.87%，相对 W41 A2 +0.00%。A4 交付 119 份，相对 A3 +1.71%，吞吐从 98.96 到 100.07 CIF/min。


#### W48 · W48 创新点二定型建议与模拟评审

[目录](../work/innovation-research/experiments/innovation2-wave48) · [代码](../work/innovation-research/experiments/innovation2-wave48/src/run.py) · [配置](../work/innovation-research/experiments/innovation2-wave48/config) · [评价](../work/innovation-research/experiments/innovation2-wave48/src/analysis48.py) · [依据](../work/innovation-research/experiments/innovation2-wave48/src/review_pre.md) · [报告](../work/innovation-research/experiments/innovation2-wave48/report/W48E_Review_and_Decision.md) · [复现](../work/innovation-research/experiments/innovation2-wave48/report/W48_Reproduction.md)。see independent assessment, no formal promotion

建议将 Batch04-I11 确定为计算机系统方法方向的创新点二，题目用「面向材料逆向生成的输出等价约束跨阶段执行优化」。 方法主体是把已经完成几何初始化的 CPU 环境提供给 D4，并根据评分阶段的实际输出需求限制 P0 计算。关键研究结果在于确定这两处改动何时改变最终交付时间、如何保持同预算输出一致，以及它们的适用边界。自动依赖选择列为辅助策略。独立原创的通用调度器、Transformer 网络创新、跨所有负载严格超过 …  
固定版 352 份，原六候选已经达到 382 份，I11 仍为 382 份。新增来自既有候选数量与路由差别。相对固定版，产出比为 382/352，时间比为 222.555/200.620，两者相乘对应 +20.39% 的完整系统提升。比较同样的六条提议和三个槽后，I11 的贡献是少用 35.692 秒。所有数量均为各组成次内去重求和，不能称为 382 个全球新材料。


#### W49 · W49-A 创新点二决策

[目录](../work/innovation-research/experiments/innovation2-wave49) · [代码](../work/innovation-research/experiments/innovation2-wave49/src/live49.py) · [配置](../work/innovation-research/experiments/innovation2-wave49/config) · [评价](../work/innovation-research/experiments/innovation2-wave49/src/check_archive.py) · [报告](../work/innovation-research/experiments/innovation2-wave49/report/W49A_Decision.md) · [复现](../work/innovation-research/experiments/innovation2-wave49/report/W49A_Reproduction.md)。see independent assessment, no formal promotion

暂停 I11 自动优化器方向。保留 I11 的系统收益和大批次适用结论，暂不认定独立原创算法。 这次的正反序复测把两件事分开了。相同输出下确实能提速，但最强组合之外的净增量高度依赖工作负载，自动搜索本身的价值仍未获证实。  
W48 跨多个权重、不同批量和并发度，原 I11 相对强组合提高 3.14%。W49-A 固定 9301、六通道、D4 共享、六候选、三计费槽，增加独立面板和反序复测。S3 是固定共享后的 I11 受控版本。工作负载与方法边界有差异，不能用 2.60% 和 3.14% 的差额估计某个开关的贡献。


## Batch 系列


#### Batch01 · innovation2-batch01 Batch01 研究判断

[目录](../work/innovation-research/experiments/innovation2-batch01) · [代码](../work/innovation-research/experiments/innovation2-batch01/src/core.py) · [配置](../work/innovation-research/experiments/innovation2-batch01/config) · [训练相关](../work/innovation-research/experiments/innovation2-batch01/src/fit.py) · [评价](../work/innovation-research/experiments/innovation2-batch01/src/screen.py) · [依据](../work/innovation-research/experiments/innovation2-batch01/Existing_Baselines.md) · [报告](../work/innovation-research/experiments/innovation2-batch01/Batch01_GO_STOP_Decision.md) · [复现](../work/innovation-research/experiments/innovation2-batch01/Batch01_Reproduction_Commands.md)。见原结论

开发放行 []。 质量方法同时比较冻结与 MLE，效率方法使用相同序列与缓存。原因 paired no-decline 表示该组成块的同一随机带交付已下降，补齐其他块无法满足预注册逐配对要求。


#### Batch02 · innovation2-batch02 Batch02 研究判断

[目录](../work/innovation-research/experiments/innovation2-batch02) · [代码](../work/innovation-research/experiments/innovation2-batch02/src/core.py) · [配置](../work/innovation-research/experiments/innovation2-batch02/config) · [训练相关](../work/innovation-research/experiments/innovation2-batch02/src/fit.py) · [评价](../work/innovation-research/experiments/innovation2-batch02/src/check2.py) · [依据](../work/innovation-research/experiments/innovation2-batch02/Existing_Baselines.md) · [报告](../work/innovation-research/experiments/innovation2-batch02/Batch02_GO_STOP_Decision.md) · [复现](../work/innovation-research/experiments/innovation2-batch02/Batch02_Reproduction_Commands.md)。见原结论

开发放行 []。 质量方法同时比较冻结与 MLE，效率方法使用相同序列与缓存。原因 paired no-decline 表示该组成块的同一随机带交付已下降，补齐其他块无法满足预注册逐配对要求。


#### Batch03 · innovation2-batch03 Batch03 研究判断

[目录](../work/innovation-research/experiments/innovation2-batch03) · [代码](../work/innovation-research/experiments/innovation2-batch03/src/core.py) · [配置](../work/innovation-research/experiments/innovation2-batch03/config) · [训练相关](../work/innovation-research/experiments/innovation2-batch03/src/fit.py) · [评价](../work/innovation-research/experiments/innovation2-batch03/src/check2.py) · [依据](../work/innovation-research/experiments/innovation2-batch03/Existing_Baselines.md) · [报告](../work/innovation-research/experiments/innovation2-batch03/Batch03_GO_STOP_Decision.md) · [复现](../work/innovation-research/experiments/innovation2-batch03/Batch03_Reproduction_Commands.md)。见原结论

开发放行 ['I11']。 质量方法同时比较冻结与 MLE，效率方法使用相同序列与缓存。原因 paired no-decline 表示该组成块的同一随机带交付已下降，补齐其他块无法满足预注册逐配对要求。


#### Batch04 · innovation2-batch04 Batch04 研究判断

[目录](../work/innovation-research/experiments/innovation2-batch04) · [代码](../work/innovation-research/experiments/innovation2-batch04/src/core.py) · [配置](../work/innovation-research/experiments/innovation2-batch04/config) · [训练相关](../work/innovation-research/experiments/innovation2-batch04/src/fit.py) · [评价](../work/innovation-research/experiments/innovation2-batch04/src/check2.py) · [依据](../work/innovation-research/experiments/innovation2-batch04/Existing_Baselines.md) · [报告](../work/innovation-research/experiments/innovation2-batch04/Batch04_GO_STOP_Decision.md) · [复现](../work/innovation-research/experiments/innovation2-batch04/Batch04_Reproduction_Commands.md)。见原结论

开发放行 ['I11']。 质量方法同时比较冻结与 MLE，效率方法使用相同序列与缓存。原因 paired no-decline 表示该组成块的同一随机带交付已下降，补齐其他块无法满足预注册逐配对要求。  
方案列依次为合理唯一 CIF 数、冷启动至末次 D4 交付的总秒数、每分钟交付数。质量列依次为合理数、形成能命中、带隙命中、去重联合命中，前三项按固定槽数计。六候选每组成只送三个 B3 槽。固定共享快版按历史配置生成三条、三个槽。各阶段分离，未按测试集选参。前批表示在本批新面板运行的 Batch03-I11。相对前批的一列衡量新增机制的实际增量。


#### Batch05 · innovation2-batch05 Batch05 开发结论

[目录](../work/innovation-research/experiments/innovation2-batch05) · [代码](../work/innovation-research/experiments/innovation2-batch05/src/core.py) · [配置](../work/innovation-research/experiments/innovation2-batch05/config) · [训练相关](../work/innovation-research/experiments/innovation2-batch05/src/fit.py) · [评价](../work/innovation-research/experiments/innovation2-batch05/src/check_archive.py) · [依据](../work/innovation-research/experiments/innovation2-batch05/Existing_Baselines.md) · [报告](../work/innovation-research/experiments/innovation2-batch05/Batch05_GO_STOP_Decision.md) · [复现](../work/innovation-research/experiments/innovation2-batch05/Batch05_Reproduction_Commands.md)。STOP

开发使用 16 个新组成、每组两套随机带，共 4 个面板，每面板 7 个方法，28 次冷启动。每个六候选方法 192 条提议、96 个 B3 槽。固定共享快版按历史配置发 96 条，三次入口判退仍计费。详细记录见消融与逐块比较。  
I12 相对固定共享快版快 26.88%，但六候选加历史 I11 已快 26.40%。相对同底座的实际比值只有 +0.38%，相对 W49 S2 为 +0.51%。按需捕获为 −0.61% 和 −0.48%。不能将整套系统的优势归为新算法。  
STOP。20 个原型全部完成 CPU 和 RTX 4090 筛查，2 个进入完整配对，0 个达到开发门槛。创新点二尚未确定。


#### Batch06 · innovation2-batch06 Batch06 开发决策

[目录](../work/innovation-research/experiments/innovation2-batch06) · [代码](../work/innovation-research/experiments/innovation2-batch06/src/core.py) · [配置](../work/innovation-research/experiments/innovation2-batch06/config) · [训练相关](../work/innovation-research/experiments/innovation2-batch06/src/fit.py) · [评价](../work/innovation-research/experiments/innovation2-batch06/src/check6.py) · [依据](../work/innovation-research/experiments/innovation2-batch06/Batch06_Literature_Review.md) · [报告](../work/innovation-research/experiments/innovation2-batch06/Batch06_GO_STOP_Decision.md) · [复现](../work/innovation-research/experiments/innovation2-batch06/Batch06_Reproduction_Commands.md)。见原结论

开发 STOP 。没有方法通过全部开发标准。主干内部实现 20 项，4090 逐项训练及生成筛查，1 项具有晋级资格，3 项只作诊断。  
- I05 交付 80 份，相对同底座 +0.722%。未过项目为 交付数量、质量护栏、吞吐。  
与历史 I11 同底座原六候选和普通 MLE 同时比较，至少交付 84 份。实际放行还要求逐块数量不退、合理数与属性护栏、质量线保速和额外 5% 吞吐线。正式仍要求六组逐一严格超过固定版 10%。


#### Batch07 · innovation2-batch07 Batch07 开发决策

[目录](../work/innovation-research/experiments/innovation2-batch07) · [代码](../work/innovation-research/experiments/innovation2-batch07/src/core.py) · [配置](../work/innovation-research/experiments/innovation2-batch07/config) · [训练相关](../work/innovation-research/experiments/innovation2-batch07/src/fit.py) · [评价](../work/innovation-research/experiments/innovation2-batch07/src/check_archive.py) · [依据](../work/innovation-research/experiments/innovation2-batch07/Batch07_Literature_Review.md) · [报告](../work/innovation-research/experiments/innovation2-batch07/Batch07_GO_STOP_Decision.md) · [复现](../work/innovation-research/experiments/innovation2-batch07/Batch07_Reproduction_Commands.md)。见原结论

开发 STOP 。没有方法通过全部开发标准。主干内部实现 20 项，4090 逐项训练及生成筛查，3 项具有晋级资格，1 项只作诊断。  
- I04 交付 68 份，相对同底座 +2.331%。未过项目为 交付数量、质量护栏、吞吐。  
与历史 I11 同底座原六候选和普通 MLE 同时比较，至少交付 71 份。实际放行还要求逐块数量不退、合理数与属性护栏、质量线保速和额外 5% 吞吐线。正式仍要求六组逐一严格超过固定版 10%。


#### Batch08 · innovation2-batch08 Batch08 开发决策

[目录](../work/innovation-research/experiments/innovation2-batch08) · [代码](../work/innovation-research/experiments/innovation2-batch08/src/core.py) · [配置](../work/innovation-research/experiments/innovation2-batch08/config) · [训练相关](../work/innovation-research/experiments/innovation2-batch08/src/fit.py) · [评价](../work/innovation-research/experiments/innovation2-batch08/src/check_archive.py) · [依据](../work/innovation-research/experiments/innovation2-batch08/Batch08_Literature_Review.md) · [报告](../work/innovation-research/experiments/innovation2-batch08/Batch08_GO_STOP_Decision.md) · [复现](../work/innovation-research/experiments/innovation2-batch08/Batch08_Reproduction_Commands.md)。见原结论

开发 STOP 。没有方法通过全部开发标准。主干内部实现 20 项，4090 逐项训练及生成筛查，2 项具有晋级资格，2 项只作诊断。  
- I11 交付 82 份，相对同底座 -0.656%。未过项目为 交付数量、质量护栏、吞吐、逐块数量。  
与历史 I11 同底座原六候选和普通 MLE 同时比较，至少交付 90 份。实际放行还要求逐块数量不退、合理数与属性护栏、质量线保速和额外 5% 吞吐线。正式仍要求六组逐一严格超过固定版 10%。


#### Batch09 · innovation2-batch09 Batch09 开发决策

[目录](../work/innovation-research/experiments/innovation2-batch09) · [代码](../work/innovation-research/experiments/innovation2-batch09/src/core.py) · [配置](../work/innovation-research/experiments/innovation2-batch09/config) · [训练相关](../work/innovation-research/experiments/innovation2-batch09/src/fit.py) · [评价](../work/innovation-research/experiments/innovation2-batch09/src/check_archive.py) · [依据](../work/innovation-research/experiments/innovation2-batch09/Batch09_Literature_Review.md) · [报告](../work/innovation-research/experiments/innovation2-batch09/Batch09_GO_STOP_Decision.md) · [复现](../work/innovation-research/experiments/innovation2-batch09/Batch09_Reproduction_Commands.md)。见原结论

数据更正 原 I17 和 I18 的特征实现有误。两项重测均未过筛，原 I18 冷启动仅保留资源记录，排除出有效比较。三项正式开发候选名单和判定不变。另见训练条件覆盖。  
- I03 交付 73 份，相对同底座 -0.567%。未过项目为 交付数量、质量护栏、吞吐。


#### Batch09-fix · innovation2-batch09-fix

[目录](../work/innovation-research/experiments/innovation2-batch09-fix) · [代码](../work/innovation-research/experiments/innovation2-batch09-fix/src/core.py) · [配置](../work/innovation-research/experiments/innovation2-batch09-fix/config) · [训练相关](../work/innovation-research/experiments/innovation2-batch09-fix/src/fit.py) · [评价](../work/innovation-research/experiments/innovation2-batch09-fix/src/check_archive.py)。见原结论

innovation2-batch09-fix


#### Batch10 · innovation2-batch10 Batch10 开发决策

[目录](../work/innovation-research/experiments/innovation2-batch10) · [代码](../work/innovation-research/experiments/innovation2-batch10/src/core.py) · [配置](../work/innovation-research/experiments/innovation2-batch10/config) · [训练相关](../work/innovation-research/experiments/innovation2-batch10/src/fit.py) · [评价](../work/innovation-research/experiments/innovation2-batch10/src/check_archive.py) · [依据](../work/innovation-research/experiments/innovation2-batch10/Batch10_Literature_Review.md) · [报告](../work/innovation-research/experiments/innovation2-batch10/Batch10_GO_STOP_Decision.md) · [复现](../work/innovation-research/experiments/innovation2-batch10/Batch10_Reproduction_Commands.md)。见原结论

开发 STOP 。没有方法通过全部开发标准。主干内部实现 20 项，4090 逐项训练及生成筛查，2 项具有晋级资格，2 项只作诊断。  
- I06 交付 67 份，相对同底座 -3.218%。未过项目为 交付数量、质量护栏、吞吐、逐块数量。  
与历史 I11 同底座原六候选和普通 MLE 同时比较，至少交付 73 份。实际放行还要求逐块数量不退、合理数与属性护栏、质量线保速和额外 5% 吞吐线。正式仍要求六组逐一严格超过固定版 10%。


#### Batch11 · innovation2-batch11 第六至十一批的研究判定

[目录](../work/innovation-research/experiments/innovation2-batch11) · [代码](../work/innovation-research/experiments/innovation2-batch11/src/core.py) · [配置](../work/innovation-research/experiments/innovation2-batch11/config) · [训练相关](../work/innovation-research/experiments/innovation2-batch11/src/fit.py) · [评价](../work/innovation-research/experiments/innovation2-batch11/src/check_archive.py) · [依据](../work/innovation-research/experiments/innovation2-batch11/Prior_Labels.md) · [报告](../work/innovation-research/experiments/innovation2-batch11/Research_Decision.md) · [复现](../work/innovation-research/experiments/innovation2-batch11/Batch11_Reproduction_Commands.md)。见原结论

开发未通过。没有可以据此确定的创新点二。 原系统正式条件不变。没有使用预留的独立确认和正式六组来选择或训练原型。  
第七批 I04 在冻结主干第二至五层训练 12,288 个新增偏置参数。两套随机带各自比同底座多交付一份。总量 68 对 66，普通 MLE 为 67。开发数量线为 71。与同底座相比吞吐从 109.60 到 112.15 份/分，增幅 2.33%，四个配对块的重抽样敏感区间为 −1.90% 到 +7.90%，只在两个块更快。相对 W49 S2 增加 1.05%。带隙命中从 64 到 60，联合合理唯一从 37 到 35。新增…


#### Batch12 · innovation2-batch12 Batch12 决策 STOP

[目录](../work/innovation-research/experiments/innovation2-batch12) · [代码](../work/innovation-research/experiments/innovation2-batch12/src/analyze.py) · [配置](../work/innovation-research/experiments/innovation2-batch12/config) · [评价](../work/innovation-research/experiments/innovation2-batch12/src/analyze.py) · [依据](../work/innovation-research/experiments/innovation2-batch12/Batch12_Literature_and_History_Audit.md) · [报告](../work/innovation-research/experiments/innovation2-batch12/Batch12_GO_STOP_Decision.md) · [复现](../work/innovation-research/experiments/innovation2-batch12/Batch12_Reproduction_Commands.md)。STOP

没有证据支持把标准有限等价序列边缘似然定为创新点二。 2026-12-14 按历史重复条款关闭这一候选。真实的 1k/4k 从零训练效果尚未测得。判定不等于已经证伪所有结构概率学习方法。  
1. 命中相同目标及强对照。 P62/P63 已做两视图温度 1 的边缘化，P105 专门复核重复性。P252 进一步完成三视图固定原序、随机增强、均值、边缘似然及硬选择的等算力训练。将新的三个不同 SLICES 序列代入本批 M3 与 P252 E3 源码，四个模型状态下验证探针的全参数梯度最大绝对差均为零。换初始化有研究意义，但不改变既有优化规则。  
对核心问题的回答 历史上改目标有时能超过某个均值基线，但未稳定超过强基线。此次禁止重复训练的约束下，不能宣称同数据同计算预算的实际生成能力提升，也不能给出可节约训练样本的数字。保持此前各阶段原裁决。停止本条有限求和路线，不再追加近似正则或启动 Batch13。


#### Batch13 · innovation2-batch13 Batch13 最终研究决策

[目录](../work/innovation-research/experiments/innovation2-batch13) · [代码](../work/innovation-research/experiments/innovation2-batch13/src/analyze.py) · [配置](../work/innovation-research/experiments/innovation2-batch13/config) · [评价](../work/innovation-research/experiments/innovation2-batch13/src/analyze.py) · [依据](../work/innovation-research/experiments/innovation2-batch13/Batch13_Independent_Novelty_Assessment.md) · [报告](../work/innovation-research/experiments/innovation2-batch13/Batch13_GO_STOP_Decision.md) · [复现](../work/innovation-research/experiments/innovation2-batch13/Batch13_Reproduction_Commands.md)。STOP

主判断依据为历史机制重复与强对照增量为零。占用时间小只是补充证据。事件来自多个时期、相同输入和复验运行，不能解读为独立样本置信度，不能把分阶段节省或不同候选池的机会相加。  
当前有一个真实、可解释、可以复核的验证问题。现有算法已经覆盖大部分解决办法。剩余的预算判据没有在历史输入上增加早期识别能力，也没有证据表明可以提高实际合理唯一 CIF 交付。 创新点二仍未确定。  
2026-12-14 STOP，关闭周期图语义验证作为独立创新点二的路线


#### Batch14 · innovation2-batch14 Batch14 最终裁决

[目录](../work/innovation-research/experiments/innovation2-batch14) · [代码](../work/innovation-research/experiments/innovation2-batch14/src/flow14.py) · [配置](../work/innovation-research/experiments/innovation2-batch14/config) · [训练相关](../work/innovation-research/experiments/innovation2-batch14/src/train.py) · [评价](../work/innovation-research/experiments/innovation2-batch14/src/check.py) · [依据](../work/innovation-research/experiments/innovation2-batch14/Batch14_Literature_and_History_Audit.md) · [报告](../work/innovation-research/experiments/innovation2-batch14/Batch14_GO_STOP_Decision.md) · [复现](../work/innovation-research/experiments/innovation2-batch14/Batch14_Reproduction_Commands.md)。STOP

2026-12-14 · STOP，PM-DFM 暂不能确定为创新点二。 结束本轮联合生成路线，保留代码、权重和负结果。不追加训练、校准、采样步数筛选或第二轮持出，不启动 Batch15。R3 暂缓，原系统六组各自吞吐提升严格超过 10% 的要求不变。本轮没有进行该项正式验收。  
3. 联合机制是否有独立收益？对局部概率建模有信号，对最终交付未确立。 在同一 A3 模型和状态下，纯噪声时联合密度相对精确边缘乘积使真实多重边组负对数似然降低 1.512 和 1.489 nat/对。主评测控制权重和时钟后，A3 相对独立抽样 A3m 的两次交付增量为 −1、+4，合计 +3，配对槽交付率差 95% 描述区间 [−0.69,+4.86] 个百分点，吞吐 −0.05%。A3 相对 A2 两次均多 1 份，但同时…


#### Batch15 · innovation2-batch15 Batch15 最终决策

[目录](../work/innovation-research/experiments/innovation2-batch15) · [代码](../work/innovation-research/experiments/innovation2-batch15/src/validate.py) · [配置](../work/innovation-research/experiments/innovation2-batch15/config) · [评价](../work/innovation-research/experiments/innovation2-batch15/src/validate.py) · [报告](../work/innovation-research/experiments/innovation2-batch15/Batch15_GO_STOP_Decision.md) · [复现](../work/innovation-research/experiments/innovation2-batch15/Batch15_Reproduction_Commands.md)。STOP

联合概率路径在验证图上改善了多重边概率拟合，独立开发面板没有显示超越标准离散流和强扩散的稳定交付收益。新面板为这个问题提供了区分空间。不能把本次结论推广为所有离散流模型均无效。  
48 个全新组成、两套种子，每臂 576 条提议、288 槽。代表面板的 A2 达 139/144，提升 5% 仍不可行。困难面板最高受控数为 A1g 的 108/144。按全样本预定规则，最强受控方法为 A2 的 244/288，满额相对提升空间为 18.03%。提升至少 5% 需 257 份，A3 为 243 份，差 14 份。此次总体 STOP 不由天花板决定。  
2026-12-14 · STOP。关闭当前 PM-DFM 路线，不列为第二创新点正式验收候选。


#### Batch16 · innovation2-batch16 Batch16 D4 质量约束集合优化决策

[目录](../work/innovation-research/experiments/innovation2-batch16) · [代码](../work/innovation-research/experiments/innovation2-batch16/raw/frozen/select111.py) · [配置](../work/innovation-research/experiments/innovation2-batch16/config) · [评价](../work/innovation-research/experiments/innovation2-batch16/src/stats.py) · [依据](../work/innovation-research/experiments/innovation2-batch16/Batch16_Literature_and_Deduplication.md) · [报告](../work/innovation-research/experiments/innovation2-batch16/Batch16_GO_STOP_Decision.md) · [复现](../work/innovation-research/experiments/innovation2-batch16/Batch16_Reproduction_Commands.md)。STOP

STOP。保留冻结 D4 及其已有应用贡献，停止以当前固定池集合优化作为独立原创算法的正式开发。创新点二未确认。 2026 年 12 月 14 日完成。只重放历史 CPU 数据。  
1. D4 可以作为应用型计算机算法贡献吗？ 可以作为同组成多解交付的应用方法和实验章节。原始 P116 的 128 个外部目标上，C2 池内相对 D2，指纹均距从 0.09677 提高到 0.14767，增幅 52.60%。合理唯一结构从 1,072 到 1,129 / 1,152，增加 4.95 个百分点。原四项代理护栏通过。最远点策略与质量过滤有成熟先例，不能据此认定独立原创算法。


## Q 系列


#### Q01 · innovation2-q01-oracle Q01 六选三 Oracle 上界

[目录](../work/innovation-research/experiments/innovation2-q01-oracle) · [代码](../work/innovation-research/experiments/innovation2-q01-oracle/src/check_proposals.py) · [配置](../work/innovation-research/experiments/innovation2-q01-oracle/config) · [评价](../work/innovation-research/experiments/innovation2-q01-oracle/src/check_proposals.py) · [报告](../work/innovation-research/experiments/innovation2-q01-oracle/reports/Q01_Oracle.md)。STOP

在 64 个新开发组成和 192 个正式重构槽下，当前 A3 交付 161 份合理唯一 CIF，Oracle 在真实冻结 E3/D4 下最多交付 165 份。剩余产出空间 2.48% ，槽利用率 83.85% → 85.94% ，提升 2.08 个百分点 。按事前开发判据，Q01 低于 5% 放行线。后续研究重点转向候选生成质量，Q02–Q06 未启动。  
RTX 4090 用八组封存种子生成 384 条候选，全部自然终止并通过冻结 C2 的 36,750 个自由生成词元检查。384 条都提交至冻结 B3 入口，375 条通过原生检查并进入求解，9 条由冻结入口判退。冻结 B3 返回 340 份具体 CIF、23 个参数化结构族、11 个数值失败和 1 个几何拒绝。参考训练、验证、测试分割和已归档开发组成在封存时排除。


#### Q07 · innovation2-q07 Q07 GO / STOP 决策

[目录](../work/innovation-research/experiments/innovation2-q07) · [代码](../work/innovation-research/experiments/innovation2-q07/src/run_plan.py) · [配置](../work/innovation-research/experiments/innovation2-q07/config) · [评价](../work/innovation-research/experiments/innovation2-q07/src/compare.py) · [报告](../work/innovation-research/experiments/innovation2-q07/reports/Q07_GO_STOP_Decision.md) · [复现](../work/innovation-research/experiments/innovation2-q07/reports/Q07_Reproduction.md)。STOP

Q07 STOP。 在 64 组成的归因中，池内重复造成 23 个 Oracle 缺额，合理候选不足造成 4 个。受限候选池的主要问题是生成了相同或等效的周期图。  
新开发组实测基线为 57 份，数量门槛为至少 60 份。历史 Q01 若以 161 份为分母，仍需至少 170 份。  
- G1 温度与 Top-p 的开发交付变化 +5.26%，吞吐变化 +6.76%，判定 通过。


#### Q08 · innovation2-q08 Q08 GO / STOP 决策

[目录](../work/innovation-research/experiments/innovation2-q08) · [代码](../work/innovation-research/experiments/innovation2-q08/src/distribution.py) · [配置](../work/innovation-research/experiments/innovation2-q08/config) · [报告](../work/innovation-research/experiments/innovation2-q08/reports/Q08_GO_STOP_Decision.md)。STOP

Q08 CPU 审计完成。决定 STOP，RTX 4090 训练未放行。 冻结模型在部分目标上的生成集中已有直接证据。最后一轮训练集的图频次尚无法认证，当前可部署的模式表示也没有证明能在低产出组成上引导多个可交付结构。  
本轮仅完成可行性研究，M1–M4 的质量、吞吐及训练时间没有实测结果。 前置结论不足以开新训练。C2、B3、E3、D4 保持冻结，原 R2 已保留，R3 暂缓。正式要求仍为固定共享快版主基线、同六候选受控对照、三 B3 槽、独立六组逐组 严格超过 10% 。本轮没有对保护持出样本拟合参数、挑选模型或调整门槛，没有生成新的 CIF 或提交新的 B3 作业。


#### Q09 · innovation2-q09 Q09 最终 GO／STOP 决策

[目录](../work/innovation-research/experiments/innovation2-q09) · [代码](../work/innovation-research/experiments/innovation2-q09/src/audit_tokens.py) · [评价](../work/innovation-research/experiments/innovation2-q09/src/audit_tokens.py) · [报告](../work/innovation-research/experiments/innovation2-q09/reports/Q09_Final_GO_STOP_Decision.md) · [复现](../work/innovation-research/experiments/innovation2-q09/reports/Q09_Reproduction_Commands.md)。STOP

STOP。关闭当前周期图条件化 Transformer 与周期图等价类生成分布优化路线。 Q09 完成 A、B、C 三项 CPU 审计。证据支持保留之前的算法、配对结果和概率集中分析，未支持以这条路线继续推进创新点 2 的正式验收。  
已排除继续用历史图边调权、EOS／末边重分配、前四边统一匹配、原 Top-p 定向分叉和 Q02–Q06 路由改动追求本轮目标。Q09 也关闭当前 Z1–Z3 条件化、未经认证的等价类均衡训练及配套 M0–M4 训练计划。没有启动 Z4、Z5、对比学习、等价类 unlikelihood 或集合多样性目标。Q08 的候选方法与既有实验作为研究记录留档，仍不满足正式创新点 2 验收。


#### Q10 · innovation2-q10 Q10 GO／STOP 决策

[目录](../work/innovation-research/experiments/innovation2-q10) · [代码](../work/innovation-research/experiments/innovation2-q10/src/data_audit.py) · [配置](../work/innovation-research/experiments/innovation2-q10/config) · [评价](../work/innovation-research/experiments/innovation2-q10/src/data_audit.py) · [报告](../work/innovation-research/experiments/innovation2-q10/reports/Q10_GO_STOP_Decision.md) · [复现](../work/innovation-research/experiments/innovation2-q10/reports/Q10_Reproduction_Commands.md)。STOP

STOP。现有证据给出了属性条件控制的明确缺陷，尚未定位到有充分依据、可以通过训练改善的 Transformer 机制。 属性条件方向未被确定为第二创新点。本轮停在 CPU 审计和算法设计阶段。  
不选择训练主方案。 M1 的条件隔离设计仅归档，B1 普通 MLE 是对应的等预算机制对照。M2 和 M3 保留设计比较，无训练计划生效。没有启动 RTX 4090、任何模型训练、B3 新重构或 R3。C2、B3、E3、D4 和原始 MatterGPT checkpoint 保持冻结，R2 保留。原 Q09 STOP 不受本轮影响。研究仍处于重新评估第二创新点的阶段。  
生成概率随形成能输入变化已得到因果控制证据。新分叉的独立物性、形成能和带隙的可达范围，以及把弱端点响应单独归因于表示、训练损失或数据分布，都仍为 UNKNOWN 。有效的下一步训练必须能回答生成交付是否改善。当前阶段只有标签匹配或辅助预测更好也不足以放行。


## 后续研究与论文证据


#### B3_Rescue_20261222 · B3_Rescue_20261222 B3 能否独立支撑第二创新点

[目录](../outputs/B3_Rescue_20261222) · [代码](../outputs/B3_Rescue_20261222/src/solver.py) · [配置](../outputs/B3_Rescue_20261222/config) · [评价](../outputs/B3_Rescue_20261222/src/stats.py) · [报告](../outputs/B3_Rescue_20261222/README.md) · [复现](../outputs/B3_Rescue_20261222/04_%E5%A4%8D%E7%8E%B0%E8%AF%B4%E6%98%8E.md)。见原结论

实现了利用单坐标扰动依赖关系的保序列复用与后缀重算。方法沿用原有优化器、有限差分、物理预算和质量要求。代码在独立目录，未覆盖原 B3。  
- 确有算法增量。 在 84 个历史组成的求解段，排除编译、合批、只算目标槽之后，列复用和续算合计降时 14.92% / 15.14%。其中逐行断点相对简单列复用只有 1.22% / 1.08%。简单列合并可由 NumPy 三列一组实现并匹配历史参考，不能主张保序能力独占。  
- 正确性成立于本机已测输入。 在 96 个已有组成、133,456 个扰动上，新方法逐位复现参考，直接做最终值增量却引起 58,181 个梯度分量变化。18 个新组成、两协议三轮，Replay 对原 B3 的 108 个配对请求全部复现求解摘要和 CIF 字节。严格协议零超支。


#### B3_Special_20261218 · B3_Special_20261218 B3 能否成为第二创新点

[目录](../outputs/B3_Special_20261218) · [代码](../outputs/B3_Special_20261218/raw/source/work/innovation-research/experiments/innovation2-b3-ablation-wave47/src/main_stats47.py) · [配置](../outputs/B3_Special_20261218/config) · [评价](../outputs/B3_Special_20261218/src/check.py) · [依据](../outputs/B3_Special_20261218/B3_02_Literature_Review.md) · [报告](../outputs/B3_Special_20261218/B3_Final_GO_STOP_Decision.md) · [复现](../outputs/B3_Special_20261218/B3_Reproduction_Commands.md)。见原结论

结论为 GO，建议将 B3 作为面向晶体重构的改进型数值算法提交导师评估。 核心主张是，在指定参考程序和同一停止协议下，重组几何计算以减少求值开销，同时保留原求解语义。若以“比同等优化的成熟实现稳定加速完整重构”为核心主张，当前证据不支持定题。  
- P406 的 58 组成相对历史串行完整耗时降低 7.05%、5.14%，原生求解段降低约 75.95%。两协议各 51 个进入目标求解，51/51 轨迹和 CIF 字节通过。P402 的 506/506 限于保序情景。


#### Charge_Audit_20261223 · Charge_Audit_20261223 不同电荷方程能否共享求解结果

[目录](../outputs/Charge_Audit_20261223) · [代码](../outputs/Charge_Audit_20261223/src/replay.py) · [配置](../outputs/Charge_Audit_20261223/config) · [评价](../outputs/Charge_Audit_20261223/src/replay.py) · [报告](../outputs/Charge_Audit_20261223/README.md) · [复现](../outputs/Charge_Audit_20261223/04_Reproduction.md)。见原结论

本轮最值得反证的假设是，利用片段电荷守恒和下游只读取局部电荷差的特点，即使两次请求的数值输入不同，也能证明所需输出相同，从而跳过求解。这个问题与 C2 的合法序列生成、B3 的有限差分、短环的图遍历均有明确边界。独立创新的关键在于能否处理普通相等判断与重编号都处理不了的查询。  
耗时相对降幅，正数表示更快。只计 NBF 邻接表进入 GFN-FF 到返回四组键角参数。历史生成候选与外部复验分开统计。  
2026 年 12 月 23 日 · 创新点二方向筛查 · STOP，工程成果保留


#### Inversion_Audit_20261223 · Inversion_Audit_20261223 从周期图预判重构后是否存在反演中心

[目录](../outputs/Inversion_Audit_20261223) · [代码](../outputs/Inversion_Audit_20261223/src/check.py) · [配置](../outputs/Inversion_Audit_20261223/config) · [评价](../outputs/Inversion_Audit_20261223/src/check.py) · [报告](../outputs/Inversion_Audit_20261223/README.md) · [复现](../outputs/Inversion_Audit_20261223/04_Reproduction.md)。见原结论

2026 年 12 月 23 日 新问题有研究依据。新增方法 STOP，创新点二未确定。  
研究建议 保留无坐标的拓扑反演检查作为审计工具。当前数据不足以把扰动响应独立定题。后续如有新数据，优先核对跨拓扑、跨容差仍稳定的反演标签，尤其缺少未见连接且有反演中心的正对照。没有这些数据前，停止本项模型扩展。  
把逆向生成的用途改为结构对称性筛选。给定一条生成完毕的 SLICES，能否只用元素和带平移的边，在重构前预判最终 CIF 是否缺少反演中心？这次研究只读取历史输出，完全不改变生成器、重构、去重或交付过程。


#### Lift_Falsification_20261223 · Lift_Falsification_20261223 有限超胞保序多根短环枚举｜定题裁决

[目录](../outputs/Lift_Falsification_20261223) · [代码](../outputs/Lift_Falsification_20261223/src/analyse.py) · [配置](../outputs/Lift_Falsification_20261223/config) · [评价](../outputs/Lift_Falsification_20261223/src/analyse.py) · [报告](../outputs/Lift_Falsification_20261223/README.md) · [复现](../outputs/Lift_Falsification_20261223/03_%E5%A4%8D%E7%8E%B0%E4%B8%8E%E6%95%B0%E6%8D%AE%E8%AF%B4%E6%98%8E.md)。见原结论

建议保留为有独立实验支持的应用型图算法贡献，停止把本轮泛化或首见掩码单独认定为原创创新点二。 原定局部研究筛查通过，通用编号与原系统增量主张没有通过。若学校要求第二项独立算法原理，目前不建议据此正式定题。  
1. 固定 27 块限制已突破。 MP-20 和 Alexandria 各选 30 个新组成。按图排重后保留 53 个来源、261 张有限图、四种编号。只读有序邻接表时，计入识别、预处理、失败、回退及写回，Auto 相对各库最快外部对照降时 21.80% 和 28.34%，两个库均 7/7 轮更快。排除 27 块仍有 21.85% 和 28.30%。294,480 个根的 220 个原生字段全部一致。


#### Ordered_Cycles_20261222 · Ordered_Cycles_20261222 保序双限额短环枚举能否独立支撑创新点二

[目录](../outputs/Ordered_Cycles_20261222) · [代码](../outputs/Ordered_Cycles_20261222/src/run.py) · [配置](../outputs/Ordered_Cycles_20261222/config) · [评价](../outputs/Ordered_Cycles_20261222/src/check.py) · [报告](../outputs/Ordered_Cycles_20261222/README.md) · [复现](../outputs/Ordered_Cycles_20261222/04_%E5%A4%8D%E7%8E%B0.md)。见原结论

评审建议为保留应用贡献，停止以“双限额枚举新算法”单独定题。 本次确认了有实际价值的保序短环加速。已能写成有证明、消融和独立样本的方法章节。若论文要求两项具备独立算法新颖性的贡献，当前证据仍不足。  
- 不能据此宣布系统验收。 39 张图相对 Lazy 合计节约约 1.625 毫秒。上轮常驻重构相对冻结库省 58.92%，相对早停 DFS 仅省 0.156%，区间跨零。两次分别测图查询和完整重构，面板不同，不能叠加。此次没有运行新的端到端生成、B3 重构或 D4。原六组逐组超过 10% 标准保留。


#### P96_Bottleneck_20261222 · P96_Bottleneck_20261222 重构瓶颈复核与创新点二判断

[目录](../outputs/P96_Bottleneck_20261222) · [代码](../outputs/P96_Bottleneck_20261222/src/sample.py) · [配置](../outputs/P96_Bottleneck_20261222/config) · [评价](../outputs/P96_Bottleneck_20261222/src/compare_source.py) · [报告](../outputs/P96_Bottleneck_20261222/README.md) · [复现](../outputs/P96_Bottleneck_20261222/04_%E5%A4%8D%E7%8E%B0%E8%AF%B4%E6%98%8E.md)。见原结论

本轮找到值得保留的应用算法候选，尚不足以认定为已通过的第二创新点。 建议暂名“面向材料逆向重构的保序有界短环枚举与逆向闭合剪枝”。停止 B3 内部提速和短环微调。两者剩余时间都不足以支持显著的全程加速主张。  
97.5% 是上轮增强 NumPy 对照 QY 的求解外占比。原始请求累计时间中 GFN-FF 目标构造占 76.42%，结构松弛占 13.68%。细拆后，最值得改变的环节是力场初始化时为每个原子重复枚举 3–6 元短环。历史上已停止的并发调度、拓扑输出裁剪、差分求解与轨迹后校正均未重启。


#### Root_Translation_20261222 · Root_Translation_20261222 创新点二评议｜面向有限超胞的保序多根短环枚举

[目录](../outputs/Root_Translation_20261222) · [代码](../outputs/Root_Translation_20261222/src/stats.py) · [配置](../outputs/Root_Translation_20261222/config) · [评价](../outputs/Root_Translation_20261222/src/stats.py) · [报告](../outputs/Root_Translation_20261222/README.md) · [复现](../outputs/Root_Translation_20261222/04_%E5%A4%8D%E7%8E%B0%E8%AF%B4%E6%98%8E.md)。见原结论

2026 年 12 月 22 日 · 材料逆向生成 · 独立 CPU 图算法研究  
材料重构对一个有限超胞中的每个原子分别查询短环。看似重复的晶胞在边界上会缺边，并且每个根必须交付原顺序下的首条代表路径。直接复制会改变结果。新原型先验证各块的实际邻接序列能否对齐。能对齐时，让多个根共走一条相对路径，每走一步都保留哪些根仍有这条边、哪些根已见过该顶点集合。不能对齐就回退。无需改变物理图或调整限额。  
建议把这项工作列为创新点二的优先候选，暂缓正式认定。 独立图上的机制验证通过，具备应用型计算机硕士方法章节所需的任务定义、正确性论证、可复算实验和失败边界。若要求证明通用图搜索突破，或要求整套生成系统逐组提速超过 10%，现有证据不足。


#### Thesis_Final_Preparation · Thesis_Final_Preparation 《材料逆向生成研究》第一阶段裁决

[目录](../outputs/Thesis_Final_Preparation) · [代码](../outputs/Thesis_Final_Preparation/raw/i11/wave49/src/live49.py) · [配置](../outputs/Thesis_Final_Preparation/config) · [评价](../outputs/Thesis_Final_Preparation/src/check_delivery.py) · [依据](../outputs/Thesis_Final_Preparation/Thesis_02_C2_Novelty_Assessment.md) · [报告](../outputs/Thesis_Final_Preparation/Thesis_Final_Decision.md) · [复现](../outputs/Thesis_Final_Preparation/Thesis_Reproduction_Commands.md)。见原结论

建议按 C2 和 B3 双方法向导师申请定题。可以开始定稿准备，尚不能直接送审。  
2. 最大风险。 C2 可能被质疑为语法掩码且单组件归因不全。演示端点集合、覆盖余量与结束规则，按整策略报告。B3 可能被质疑为普通向量化。展示顺序敏感反例和同核对照，承认不具备稳定整程领先证据。  
1. 证据是否充分。 C2 在 128 个外部固定组成目标上取得 20.67 个百分点的合理率改善，第一项有充分实证。B3 能支撑独立方法章和应用改进型送评。其局部效率与同环境保序有机制证据，学术资格待导师确认。


#### Thesis_Phase2_20261222 · Thesis_Phase2_20261222 P352 裁决

[目录](../outputs/Thesis_Phase2_20261222) · [代码](../outputs/Thesis_Phase2_20261222/src/check_gate.py) · [配置](../outputs/Thesis_Phase2_20261222/config) · [评价](../outputs/Thesis_Phase2_20261222/src/check_gate.py) · [依据](../outputs/Thesis_Phase2_20261222/03_Prior_Art.md) · [报告](../outputs/Thesis_Phase2_20261222/config/P352_GO_STOP_Decision.md) · [复现](../outputs/Thesis_Phase2_20261222/05_Reproduction.md)。见原结论

真实 C 批次带来的收益与成熟向量化和有序归约叠加相符，禁止包装为独立算法。64 条未使用请求身份以及相交检查已经核实。P352 未执行任何确认请求。冻结第一点 C2、工程 D01、系统 D4。 P351 · 论文  
SECOND_CONTRIBUTION_NOT_FOUND。 B6 有序批次相对 D01 的 Stage2 累计降时 40.07%（95% CI -29.48% 至 56.12%），完整 P96 降时 10.12%（95% CI -7.61% 至 21.50%）。对应 P6 稠密路径降时 8.28%（95% CI -8.45% 至 19.14%）。P6 强解析对照的完整耗时方向为 -1.70%（95% CI -17.41% 至…


#### Thesis_R3 · Thesis_R3

[目录](../outputs/Thesis_R3) · [代码](../outputs/Thesis_R3/scripts/eval_local.py) · [评价](../outputs/Thesis_R3/scripts/eval_local.py)。见原结论

Thesis_R3


#### Thesis_R4 · Thesis_R4

[目录](../outputs/Thesis_R4) · [代码](../outputs/Thesis_R4/figure_sources/methods.py) · [评价](../outputs/Thesis_R4/scripts/check.py)。见原结论

Thesis_R4


#### Thesis_R5 · Thesis_R5

[目录](../outputs/Thesis_R5) · [代码](../outputs/Thesis_R5/figure_sources/methods.py) · [评价](../outputs/Thesis_R5/scripts/check.py)。见原结论

Thesis_R5


#### Thesis_R5_Linux · Thesis_R5_Linux

[目录](../outputs/Thesis_R5_Linux) · [代码](../outputs/Thesis_R5_Linux/figure_sources/methods.py) · [评价](../outputs/Thesis_R5_Linux/scripts/check.py)。见原结论

Thesis_R5_Linux


#### Thesis_R5_final · Thesis_R5_final

[目录](../outputs/Thesis_R5_final) · [代码](../outputs/Thesis_R5_final/figure_sources/methods.py) · [评价](../outputs/Thesis_R5_final/scripts/check.py)。见原结论

Thesis_R5_final


#### innovation2-progress · innovation2-progress 材料逆向生成研究｜完整进度

[目录](../outputs/innovation2-progress) · [代码](../outputs/innovation2-progress/build_progress_20261223.py) · [报告](../outputs/innovation2-progress/Full_Progress_20261223.md)。见原结论

目前有一项证据充分的约束生成算法 C2，一项可以独立成章的数值计算应用改进 B3，以及 D4、I11 和短环等有实测收益的系统成果。若要求两项均为独立原创的计算机算法，第二项仍未通过。 现阶段适合把双方法结构交导师评议，尚不宜直接送审。R2 已保留，R3 暂缓。  
- 106 个目标改善、22 个持平、0 个下降。单条配对仍有 5 次基线成功而 C2 失败。三权重的合理率增量分别为 23.63、16.21、22.17 个百分点。审计范围内未见组成子集的增量为 16.86 个百分点。


#### rebuild_report · rebuild_report MatterGPT / SLICES 新机验收

[目录](../outputs/rebuild_report) · [代码](../outputs/rebuild_report/evidence/cpu-pool-adapter.diff) · [报告](../outputs/rebuild_report/Final_Rebuild_Decision.md) · [复现](../outputs/rebuild_report/P116_Reproduction_Status.md)。见原结论

PUBLIC_CPU_REBUILD_GO。 公开 CPU 的 verify、fetch 和真实 cli-smoke 已完成。原入口的下载调用使用基于 GitHub 签名链接的分段续传，原脚本的 SHA256 与上游固定提交检查均通过。  
8→3 管线得到 8 个合理 CIF，去重后 6 个，D4 选出 3 个不同结构。P116 改善 20.67 个百分点 。P406 Native/Hard 分别降时 7.05%/5.14% ，各 51/51 轨迹及 CIF 字节一致。P410 保留固定资源重放吞吐 70.50 → 52.92 ，152 秒预算产出 176 → 138 。


## Batch01–11 的 220 个原型

开发块含作废记录。没有开发块时只解释初筛，不能据此推断端到端收益。各批共用运行环境和训练器，run.py 为分派入口。训练步数来自各自记录，0 或 UNKNOWN 不作为训练成功证据。I11 的原始阻断和后续补测分别保留。


#### Batch01-I01 · 子空间门控注意力 Gated Subspace Attention

把 h 切为 8×64，以 8 个子空间做键值，逐块门控回写。同位置交互，避免 W28 的时序遮罩，也不同于原文序列 SDPA。通道分组无物理语义

STOP / 提前停止。开发块 2（含作废），六候选 → 该方法 40 → 39，速度差 -8.003%。dev-b seed[0] 19 21 (paired no-decline)

[实现](../work/innovation-research/experiments/innovation2-batch01/I01/algorithm.py) · [配置](../work/innovation-research/experiments/innovation2-batch01/I01/config.json) · [启动](../work/innovation-research/experiments/innovation2-batch01/I01/run.py) · [测试](../work/innovation-research/experiments/innovation2-batch01/I01/test.py) · [实测记录](../work/innovation-research/experiments/innovation2-batch01/I01/record.json) · [方法及来源](../work/innovation-research/experiments/innovation2-batch01/I01/README.md)。符号 Method, Method.__init__, Method.forward。参考 本批来源标记 P1。训练步数 24。


#### Batch01-I02 · 词类平衡原型注意力 Typed Prototype Cross-Attention

查询共享输出词向量，编号、位移、EOS、其余各给等质量后残差融合。词表内部跨注意力，仅用当前隐态，区别 W39 的双图对消。平均分配放大无关词类

STOP / 提前停止。开发块 2（含作废），六候选 → 该方法 40 → 39，速度差 -3.284%。dev-b seed[0] 19 21 (paired no-decline)

[实现](../work/innovation-research/experiments/innovation2-batch01/I02/algorithm.py) · [配置](../work/innovation-research/experiments/innovation2-batch01/I02/config.json) · [启动](../work/innovation-research/experiments/innovation2-batch01/I02/run.py) · [测试](../work/innovation-research/experiments/innovation2-batch01/I02/test.py) · [实测记录](../work/innovation-research/experiments/innovation2-batch01/I02/record.json) · [方法及来源](../work/innovation-research/experiments/innovation2-batch01/I02/README.md)。符号 Method, Method.__init__, Method.forward。参考 本批来源标记 B。训练步数 24。


#### Batch01-I03 · 双线性读出 Bilinear Interaction Head

双通道乘积并行预测词残差。读出二阶交互，区别 PRA 节点指针。共线特征叠加噪声

STOP / 提前停止。开发块 2（含作废），六候选 → 该方法 40 → 38，速度差 -2.83%。dev-b seed[0] 19 21 (paired no-decline)

[实现](../work/innovation-research/experiments/innovation2-batch01/I03/algorithm.py) · [配置](../work/innovation-research/experiments/innovation2-batch01/I03/config.json) · [启动](../work/innovation-research/experiments/innovation2-batch01/I03/run.py) · [测试](../work/innovation-research/experiments/innovation2-batch01/I03/test.py) · [实测记录](../work/innovation-research/experiments/innovation2-batch01/I03/record.json) · [方法及来源](../work/innovation-research/experiments/innovation2-batch01/I03/README.md)。符号 Method, Method.__init__, Method.forward。参考 本批来源标记 B。训练步数 24。


#### Batch01-I04 · 一致性投票胶囊 Agreement Capsules

四个向量胶囊按当前证据余弦一致性迭代两轮。单词内部迭代，无候选替换或多模型切换。同质投票坍缩

STOP / 提前停止。开发块 2（含作废），六候选 → 该方法 40 → 39，速度差 -2.916%。dev-b seed[0] 19 21 (paired no-decline)

[实现](../work/innovation-research/experiments/innovation2-batch01/I04/algorithm.py) · [配置](../work/innovation-research/experiments/innovation2-batch01/I04/config.json) · [启动](../work/innovation-research/experiments/innovation2-batch01/I04/run.py) · [测试](../work/innovation-research/experiments/innovation2-batch01/I04/test.py) · [实测记录](../work/innovation-research/experiments/innovation2-batch01/I04/record.json) · [方法及来源](../work/innovation-research/experiments/innovation2-batch01/I04/README.md)。符号 Method, Method.__init__, Method.forward。参考 本批来源标记 B。训练步数 24。


#### Batch01-I05 · 词类共享尺度的方向适配 Type-Tied Directional Readout

冻结原权重，用类别共享的四个增益，独立低秩方向修正。区别逐向量 DoRA，按 SLICES 词类共享范数增量，不用 Q08 图模式。增益共享可能限制端点细调

STOP / 开发停止。开发块 4（含作废），六候选 → 该方法 78 → 79，速度差 -0.298%。quantity、quality 未通过

[实现](../work/innovation-research/experiments/innovation2-batch01/I05/algorithm.py) · [配置](../work/innovation-research/experiments/innovation2-batch01/I05/config.json) · [启动](../work/innovation-research/experiments/innovation2-batch01/I05/run.py) · [测试](../work/innovation-research/experiments/innovation2-batch01/I05/test.py) · [实测记录](../work/innovation-research/experiments/innovation2-batch01/I05/record.json) · [方法及来源](../work/innovation-research/experiments/innovation2-batch01/I05/README.md)。符号 Method, Method.__init__, Method.forward。参考 本批来源标记 P2。训练步数 24。


#### Batch01-I06 · 边内困难度损失 Edge Block Risk

按边聚合负对数似然并加平滑阈值风险。监督完整边风险，非 Q07 在线调权。罕见噪声边支配梯度

STOP / 提前停止。开发块 2（含作废），六候选 → 该方法 40 → 38，速度差 -5.506%。dev-b seed[0] 19 21 (paired no-decline)

[实现](../work/innovation-research/experiments/innovation2-batch01/I06/algorithm.py) · [配置](../work/innovation-research/experiments/innovation2-batch01/I06/config.json) · [启动](../work/innovation-research/experiments/innovation2-batch01/I06/run.py) · [测试](../work/innovation-research/experiments/innovation2-batch01/I06/test.py) · [实测记录](../work/innovation-research/experiments/innovation2-batch01/I06/record.json) · [方法及来源](../work/innovation-research/experiments/innovation2-batch01/I06/README.md)。符号 Method, Method.loss。参考 本批来源标记 B。训练步数 24。


#### Batch01-I07 · 尾部组成风险 Tail Composition Risk

每批按序列平均损失选最差四分之一。按组成风险优化，不引入 Q09 图标签。高难样本梯度方差

STOP / 提前停止。开发块 2（含作废），六候选 → 该方法 40 → 37，速度差 -5.056%。dev-b seed[0] 18 21 (paired no-decline)

[实现](../work/innovation-research/experiments/innovation2-batch01/I07/algorithm.py) · [配置](../work/innovation-research/experiments/innovation2-batch01/I07/config.json) · [启动](../work/innovation-research/experiments/innovation2-batch01/I07/run.py) · [测试](../work/innovation-research/experiments/innovation2-batch01/I07/test.py) · [实测记录](../work/innovation-research/experiments/innovation2-batch01/I07/record.json) · [方法及来源](../work/innovation-research/experiments/innovation2-batch01/I07/README.md)。符号 Method, Method.loss。参考 本批来源标记 B。训练步数 24。


#### Batch01-I08 · 三轴边际似然 Axis Marginal Likelihood

对完整词分布按各坐标值分别边际化。按轴反传，区别 W18 首边校准。非平移码映射到负向桶会偏置边际

STOP / 提前停止。开发块 2（含作废），六候选 → 该方法 40 → 38，速度差 -6.275%。dev-b seed[0] 18 21 (paired no-decline)

[实现](../work/innovation-research/experiments/innovation2-batch01/I08/algorithm.py) · [配置](../work/innovation-research/experiments/innovation2-batch01/I08/config.json) · [启动](../work/innovation-research/experiments/innovation2-batch01/I08/run.py) · [测试](../work/innovation-research/experiments/innovation2-batch01/I08/test.py) · [实测记录](../work/innovation-research/experiments/innovation2-batch01/I08/record.json) · [方法及来源](../work/innovation-research/experiments/innovation2-batch01/I08/README.md)。符号 Method, Method.__init__, Method.loss。参考 本批来源标记 B。训练步数 24。


#### Batch01-I09 · 读出缺失通道去噪 Interleaved Latent Inpainting

每四通道留三，通过完整分布自蒸馏。隐空间缺失重建，无图编辑和双向输入。教师受自身偏差限制

STOP / 提前停止。开发块 2（含作废），六候选 → 该方法 40 → 39，速度差 -3.6%。dev-b seed[0] 19 21 (paired no-decline)

[实现](../work/innovation-research/experiments/innovation2-batch01/I09/algorithm.py) · [配置](../work/innovation-research/experiments/innovation2-batch01/I09/config.json) · [启动](../work/innovation-research/experiments/innovation2-batch01/I09/run.py) · [测试](../work/innovation-research/experiments/innovation2-batch01/I09/test.py) · [实测记录](../work/innovation-research/experiments/innovation2-batch01/I09/record.json) · [方法及来源](../work/innovation-research/experiments/innovation2-batch01/I09/README.md)。符号 Method, Method.loss。参考 本批来源标记 B。训练步数 24。


#### Batch01-I10 · 同语法位置对比 Role-Matched Contrast

同一位置的两次 dropout 为正，同角色异位置为负。在活跃角色内选对比项，区别 Q09 完整图类别。同值平移可能互为假负

STOP / 提前停止。开发块 2（含作废），六候选 → 该方法 40 → 37，速度差 -6.871%。dev-b seed[0] 18 21 (paired no-decline)

[实现](../work/innovation-research/experiments/innovation2-batch01/I10/algorithm.py) · [配置](../work/innovation-research/experiments/innovation2-batch01/I10/config.json) · [启动](../work/innovation-research/experiments/innovation2-batch01/I10/run.py) · [测试](../work/innovation-research/experiments/innovation2-batch01/I10/test.py) · [实测记录](../work/innovation-research/experiments/innovation2-batch01/I10/record.json) · [方法及来源](../work/innovation-research/experiments/innovation2-batch01/I10/README.md)。符号 Method, Method.loss。参考 本批来源标记 B。训练步数 24。


#### Batch01-I11 · 提示末层依赖裁剪 Last-Block Prompt Liveness

非最后提示在最后层写 KV 后提前退出，最后提示正常计算。区别 W19 并行预填，逐 Token 保序且删除无消费者算子。删除的层只占提示小部分

STOP / 开发停止。开发块 4（含作废），六候选 → 该方法 78 → 78，速度差 -1.3%。rate 未通过

[实现](../work/innovation-research/experiments/innovation2-batch01/I11/algorithm.py) · [配置](../work/innovation-research/experiments/innovation2-batch01/I11/config.json) · [启动](../work/innovation-research/experiments/innovation2-batch01/I11/run.py) · [测试](../work/innovation-research/experiments/innovation2-batch01/I11/test.py) · [实测记录](../work/innovation-research/experiments/innovation2-batch01/I11/record.json) · [方法及来源](../work/innovation-research/experiments/innovation2-batch01/I11/README.md)。符号 shorten, install, unit。参考 本批来源标记 B。训练步数 0。


#### Batch01-I12 · 联合缓存写入 Joint KV Scatter

沿现有 KV 维打包散写。区别 W24 跨分支移植，不交换任何路径状态。临时栈复制多于节省的启动

STOP / 开发停止。开发块 4（含作废），六候选 → 该方法 78 → 78，速度差 0.247%。rate 未通过

[实现](../work/innovation-research/experiments/innovation2-batch01/I12/algorithm.py) · [配置](../work/innovation-research/experiments/innovation2-batch01/I12/config.json) · [启动](../work/innovation-research/experiments/innovation2-batch01/I12/run.py) · [测试](../work/innovation-research/experiments/innovation2-batch01/I12/test.py) · [实测记录](../work/innovation-research/experiments/innovation2-batch01/I12/record.json) · [方法及来源](../work/innovation-research/experiments/innovation2-batch01/I12/README.md)。符号 fused, install, unit。参考 本批来源标记 B。训练步数 0。


#### Batch01-I13 · 读出子网分布搜索 Cross-Entropy Subnetwork Search

在 16 个不重叠通道组上采样保留掩码，以训练集似然扣稀疏代价作反馈。优化参数动作，不操作 W31 的随机带。小规模精英样本偏差

STOP / 提前停止。开发块 2（含作废），六候选 → 该方法 40 → 39，速度差 -2.522%。dev-b seed[0] 19 21 (paired no-decline)

[实现](../work/innovation-research/experiments/innovation2-batch01/I13/algorithm.py) · [配置](../work/innovation-research/experiments/innovation2-batch01/I13/config.json) · [启动](../work/innovation-research/experiments/innovation2-batch01/I13/run.py) · [测试](../work/innovation-research/experiments/innovation2-batch01/I13/test.py) · [实测记录](../work/innovation-research/experiments/innovation2-batch01/I13/record.json) · [方法及来源](../work/innovation-research/experiments/innovation2-batch01/I13/README.md)。符号 Method, Method.optimize。参考 本批来源标记 B。训练步数 24。


#### Batch01-I14 · 奇异方向贪心追踪 Singular Residual Pursuit

从空子集出发逐步接受收益最高的一个正增益方向。连续增量的正交分解，区别 W39 整权重切换和 I13 通道搜索。最佳组合可能必须联合加入

STOP / 提前停止。开发块 2（含作废），六候选 → 该方法 40 → 41，速度差 3.401%。dev-b seed[0] 20 21 (paired no-decline)

[实现](../work/innovation-research/experiments/innovation2-batch01/I14/algorithm.py) · [配置](../work/innovation-research/experiments/innovation2-batch01/I14/config.json) · [启动](../work/innovation-research/experiments/innovation2-batch01/I14/run.py) · [测试](../work/innovation-research/experiments/innovation2-batch01/I14/test.py) · [实测记录](../work/innovation-research/experiments/innovation2-batch01/I14/record.json) · [方法及来源](../work/innovation-research/experiments/innovation2-batch01/I14/README.md)。符号 Method, Method.optimize。参考 本批来源标记 B。训练步数 24。


#### Batch01-I15 · 声明径向风险核 Prompt RBF Critic

由元素与头声明直方图到四个可学习中心的距离估计失败概率。只用生成前信息，区别事后结构去重。罕见失败中心不稳定

STOP / 初筛停止。开发块 0（含作废）。校准门未过

[实现](../work/innovation-research/experiments/innovation2-batch01/I15/algorithm.py) · [配置](../work/innovation-research/experiments/innovation2-batch01/I15/config.json) · [启动](../work/innovation-research/experiments/innovation2-batch01/I15/run.py) · [测试](../work/innovation-research/experiments/innovation2-batch01/I15/test.py) · [实测记录](../work/innovation-research/experiments/innovation2-batch01/I15/record.json) · [方法及来源](../work/innovation-research/experiments/innovation2-batch01/I15/README.md)。符号 Classifier, Classifier.__init__, Classifier.forward。参考 本批来源标记 B。训练步数 24。


#### Batch01-I16 · 声明共享权重集成 Prompt Shared Ensemble

共享隐藏投影，五个成员的输入输出尺度及投票向量独立。借鉴 TabM，在生成前声明上处理稀有事件，不用成品图。多个成员相关错误

STOP / 初筛停止。开发块 0（含作废）。校准门未过

[实现](../work/innovation-research/experiments/innovation2-batch01/I16/algorithm.py) · [配置](../work/innovation-research/experiments/innovation2-batch01/I16/config.json) · [启动](../work/innovation-research/experiments/innovation2-batch01/I16/run.py) · [测试](../work/innovation-research/experiments/innovation2-batch01/I16/test.py) · [实测记录](../work/innovation-research/experiments/innovation2-batch01/I16/record.json) · [方法及来源](../work/innovation-research/experiments/innovation2-batch01/I16/README.md)。符号 Classifier, Classifier.__init__, Classifier.forward, Classifier.loss, Classifier.prob。参考 本批来源标记 P3。训练步数 24。


#### Batch01-I17 · 声明二阶风险分解 Prompt Factorized Interactions

显式减去二阶自交互，只保留声明间成对作用。输入仅头声明，无 Q10 双属性标签。稀有组合缺乏支持

STOP / 初筛停止。开发块 0（含作废）。校准门未过

[实现](../work/innovation-research/experiments/innovation2-batch01/I17/algorithm.py) · [配置](../work/innovation-research/experiments/innovation2-batch01/I17/config.json) · [启动](../work/innovation-research/experiments/innovation2-batch01/I17/run.py) · [测试](../work/innovation-research/experiments/innovation2-batch01/I17/test.py) · [实测记录](../work/innovation-research/experiments/innovation2-batch01/I17/record.json) · [方法及来源](../work/innovation-research/experiments/innovation2-batch01/I17/README.md)。符号 Classifier, Classifier.__init__, Classifier.forward。参考 本批来源标记 B。训练步数 24。


#### Batch01-I18 · 残差原型记忆 Residual Prototype Memory

在训练态上做球面聚类，检索平滑的局部 onehot 与冻结概率之差。非整原型移植，不以图键检索成品。跨组成近邻误导

STOP / 提前停止。开发块 2（含作废），六候选 → 该方法 40 → 38，速度差 -4.556%。dev-b seed[0] 19 21 (paired no-decline)

[实现](../work/innovation-research/experiments/innovation2-batch01/I18/algorithm.py) · [配置](../work/innovation-research/experiments/innovation2-batch01/I18/config.json) · [启动](../work/innovation-research/experiments/innovation2-batch01/I18/run.py) · [测试](../work/innovation-research/experiments/innovation2-batch01/I18/test.py) · [实测记录](../work/innovation-research/experiments/innovation2-batch01/I18/record.json) · [方法及来源](../work/innovation-research/experiments/innovation2-batch01/I18/README.md)。符号 Method, Method.__init__, Method.prepare, Method.forward。参考 本批来源标记 B。训练步数 24。


#### Batch01-I19 · 多尺度差分幅度 Haar Detail Readout

64 块均值逐级配对，提取六尺度的绝对高频系数。沿通道提取差值，区别 W39 全序列傅里叶混合。序列表示不保证通道相邻

STOP / 提前停止。开发块 2（含作废），六候选 → 该方法 40 → 39，速度差 -1.964%。dev-b seed[0] 19 21 (paired no-decline)

[实现](../work/innovation-research/experiments/innovation2-batch01/I19/algorithm.py) · [配置](../work/innovation-research/experiments/innovation2-batch01/I19/config.json) · [启动](../work/innovation-research/experiments/innovation2-batch01/I19/run.py) · [测试](../work/innovation-research/experiments/innovation2-batch01/I19/test.py) · [实测记录](../work/innovation-research/experiments/innovation2-batch01/I19/record.json) · [方法及来源](../work/innovation-research/experiments/innovation2-batch01/I19/README.md)。符号 Method, Method.__init__, Method.forward。参考 本批来源标记 B。训练步数 24。


#### Batch01-I20 · 冗余奇偶码词典 Parity-Coded Vocabulary

Gray 编号及 31 个校验位投票，位预测与词预测联合拟合。预测冗余码，保持原 SLICES 分词及 C2。词编号的邻域可能无意义

STOP / 提前停止。开发块 1（含作废），六候选 → 该方法 19 → 18，速度差 -3.979%。dev-a seed[0] 18 19 (paired no-decline)

[实现](../work/innovation-research/experiments/innovation2-batch01/I20/algorithm.py) · [配置](../work/innovation-research/experiments/innovation2-batch01/I20/config.json) · [启动](../work/innovation-research/experiments/innovation2-batch01/I20/run.py) · [测试](../work/innovation-research/experiments/innovation2-batch01/I20/test.py) · [实测记录](../work/innovation-research/experiments/innovation2-batch01/I20/record.json) · [方法及来源](../work/innovation-research/experiments/innovation2-batch01/I20/README.md)。符号 Method, Method.__init__, Method.forward, Method.loss。参考 本批来源标记 B。训练步数 24。


#### Batch02-I01 · 双随机通道输运 Sinkhorn Channel Transport

预测 8×8 非负通道映射，交替归一行列三次回写输运差。以行列平衡替代 Batch01 的逐头门控。子空间未必可交换

STOP / 初筛停止。开发块 0（含作废）。生成筛查未过，见筛查原始分项

[实现](../work/innovation-research/experiments/innovation2-batch02/I01/algorithm.py) · [配置](../work/innovation-research/experiments/innovation2-batch02/I01/config.json) · [启动](../work/innovation-research/experiments/innovation2-batch02/I01/run.py) · [测试](../work/innovation-research/experiments/innovation2-batch02/I01/test.py) · [实测记录](../work/innovation-research/experiments/innovation2-batch02/I01/record.json) · [方法及来源](../work/innovation-research/experiments/innovation2-batch02/I01/README.md)。符号 Method, Method.__init__, Method.forward。参考 本批来源标记 B。训练步数 24。


#### Batch02-I02 · 反对称关系注意力 Exterior Relation Attention

求六路双投影的反对称点积，用归一化有向差读出。有向面积特征，区别特征直接相乘。差值噪声放大

STOP / 初筛停止。开发块 0（含作废）。生成筛查未过，见筛查原始分项

[实现](../work/innovation-research/experiments/innovation2-batch02/I02/algorithm.py) · [配置](../work/innovation-research/experiments/innovation2-batch02/I02/config.json) · [启动](../work/innovation-research/experiments/innovation2-batch02/I02/run.py) · [测试](../work/innovation-research/experiments/innovation2-batch02/I02/test.py) · [实测记录](../work/innovation-research/experiments/innovation2-batch02/I02/record.json) · [方法及来源](../work/innovation-research/experiments/innovation2-batch02/I02/README.md)。符号 Method, Method.__init__, Method.forward。参考 本批来源标记 B。训练步数 24。


#### Batch02-I03 · 保内积读出旋转 Isometric Paired Readout

三个间距的共享二维 Givens 因子作用于输出矩阵。相对 Batch01-I05 严格约束全部行内积，区别 BOFT 的一般块参数。可表达空间不足

STOP / 开发停止。开发块 4（含作废），六候选 → 该方法 81 → 81，速度差 -0.95%。quantity、quality 未通过

[实现](../work/innovation-research/experiments/innovation2-batch02/I03/algorithm.py) · [配置](../work/innovation-research/experiments/innovation2-batch02/I03/config.json) · [启动](../work/innovation-research/experiments/innovation2-batch02/I03/run.py) · [测试](../work/innovation-research/experiments/innovation2-batch02/I03/test.py) · [实测记录](../work/innovation-research/experiments/innovation2-batch02/I03/record.json) · [方法及来源](../work/innovation-research/experiments/innovation2-batch02/I03/README.md)。符号 Method, Method.__init__, Method.forward。参考 本批来源标记 P4。训练步数 24。


#### Batch02-I04 · 三元平移词图网络 Voltage-Lexicon GNN

构造 27 节点单坐标相异邻接，对权重做拉普拉斯消息传递。词图无目标晶体信息，区别 Q08 图模式。相邻平移不保证物理相近

STOP / 初筛停止。开发块 0（含作废）。生成筛查未过，见筛查原始分项

[实现](../work/innovation-research/experiments/innovation2-batch02/I04/algorithm.py) · [配置](../work/innovation-research/experiments/innovation2-batch02/I04/config.json) · [启动](../work/innovation-research/experiments/innovation2-batch02/I04/run.py) · [测试](../work/innovation-research/experiments/innovation2-batch02/I04/test.py) · [实测记录](../work/innovation-research/experiments/innovation2-batch02/I04/record.json) · [方法及来源](../work/innovation-research/experiments/innovation2-batch02/I04/README.md)。符号 Method, Method.__init__, Method.forward。参考 本批来源标记 B。训练步数 24。


#### Batch02-I05 · 线性样条读出 Hinge Spline Readout

隐状态投影到 24 维，以紧支撑基展开。非原型检索，显式分段线性基函数。边界外无梯度

STOP / 初筛停止。开发块 0（含作废）。生成筛查未过，见筛查原始分项

[实现](../work/innovation-research/experiments/innovation2-batch02/I05/algorithm.py) · [配置](../work/innovation-research/experiments/innovation2-batch02/I05/config.json) · [启动](../work/innovation-research/experiments/innovation2-batch02/I05/run.py) · [测试](../work/innovation-research/experiments/innovation2-batch02/I05/test.py) · [实测记录](../work/innovation-research/experiments/innovation2-batch02/I05/record.json) · [方法及来源](../work/innovation-research/experiments/innovation2-batch02/I05/README.md)。符号 Method, Method.__init__, Method.forward。参考 本批来源标记 B。训练步数 24。


#### Batch02-I06 · 词概率二次评分 Quadratic Proper Score

在 MLE 上联合多类概率平方误差。直接约束全词概率，区别图级去重标签。高频词可能进一步集中

STOP / 初筛停止。开发块 0（含作废）。生成筛查未过，见筛查原始分项

[实现](../work/innovation-research/experiments/innovation2-batch02/I06/algorithm.py) · [配置](../work/innovation-research/experiments/innovation2-batch02/I06/config.json) · [启动](../work/innovation-research/experiments/innovation2-batch02/I06/run.py) · [测试](../work/innovation-research/experiments/innovation2-batch02/I06/test.py) · [实测记录](../work/innovation-research/experiments/innovation2-batch02/I06/record.json) · [方法及来源](../work/innovation-research/experiments/innovation2-batch02/I06/README.md)。符号 Method, Method.loss。参考 本批来源标记 B。训练步数 24。


#### Batch02-I07 · 困难竞争词间隔 Rival Margin Loss

去掉目标后取三个分数最高的负例。按当前竞争词动态选负例，非组成尾部重权。正确替代词被当作负例

STOP / 初筛停止。开发块 0（含作废）。生成筛查未过，见筛查原始分项

[实现](../work/innovation-research/experiments/innovation2-batch02/I07/algorithm.py) · [配置](../work/innovation-research/experiments/innovation2-batch02/I07/config.json) · [启动](../work/innovation-research/experiments/innovation2-batch02/I07/run.py) · [测试](../work/innovation-research/experiments/innovation2-batch02/I07/test.py) · [实测记录](../work/innovation-research/experiments/innovation2-batch02/I07/record.json) · [方法及来源](../work/innovation-research/experiments/innovation2-batch02/I07/README.md)。符号 Method, Method.loss。参考 本批来源标记 B。训练步数 24。


#### Batch02-I08 · 终止生存积分 Integrated Survival Risk

累乘逐步继续概率，在边界上比较生存函数。学习整段长度校准，区别解码时回退 EOS。长序列乘积饱和

STOP / 初筛停止。开发块 0（含作废）。生成筛查未过，见筛查原始分项

[实现](../work/innovation-research/experiments/innovation2-batch02/I08/algorithm.py) · [配置](../work/innovation-research/experiments/innovation2-batch02/I08/config.json) · [启动](../work/innovation-research/experiments/innovation2-batch02/I08/run.py) · [测试](../work/innovation-research/experiments/innovation2-batch02/I08/test.py) · [实测记录](../work/innovation-research/experiments/innovation2-batch02/I08/record.json) · [方法及来源](../work/innovation-research/experiments/innovation2-batch02/I08/README.md)。符号 Method, Method.loss。参考 本批来源标记 B。训练步数 24。


#### Batch02-I09 · 受保护相位恢复 Protected Phase Recovery

以真实前缀自标记下一语法角色，阻止辅助梯度直接作用于目标词。不预测图模式，无未来结构输入。语法已由 C2 保证，作用可能冗余

STOP / 初筛停止。开发块 0（含作废）。生成筛查未过，见筛查原始分项

[实现](../work/innovation-research/experiments/innovation2-batch02/I09/algorithm.py) · [配置](../work/innovation-research/experiments/innovation2-batch02/I09/config.json) · [启动](../work/innovation-research/experiments/innovation2-batch02/I09/run.py) · [测试](../work/innovation-research/experiments/innovation2-batch02/I09/test.py) · [实测记录](../work/innovation-research/experiments/innovation2-batch02/I09/record.json) · [方法及来源](../work/innovation-research/experiments/innovation2-batch02/I09/README.md)。符号 Method, Method.__init__, Method.loss。参考 本批来源标记 B。训练步数 24。


#### Batch02-I10 · 同角色隐空间插值 Role-Local Mixup

同角色样本对做凸混合，目标随之插值。混合两个训练位置，不是同一隐态缺失重建。混合态不落在模型可达域

STOP / 初筛停止。开发块 0（含作废）。生成筛查未过，见筛查原始分项

[实现](../work/innovation-research/experiments/innovation2-batch02/I10/algorithm.py) · [配置](../work/innovation-research/experiments/innovation2-batch02/I10/config.json) · [启动](../work/innovation-research/experiments/innovation2-batch02/I10/run.py) · [测试](../work/innovation-research/experiments/innovation2-batch02/I10/test.py) · [实测记录](../work/innovation-research/experiments/innovation2-batch02/I10/record.json) · [方法及来源](../work/innovation-research/experiments/innovation2-batch02/I10/README.md)。符号 Method, Method.loss。参考 本批来源标记 B。训练步数 24。


#### Batch02-I11 · 跨阶段导入复用决策 Cross-Stage Import Sharing

估计共享导入的节省及派生成本，选择独立或从只读几何祖先进程派生的 D4 执行计划。原 359 只在同类 B3 进程间共享，W06 裁剪原生校验依赖。此处跨阶段且保留 D4 代码。启动估计受 CPU 争用影响，论文独立性有限

STOP / 开发停止。开发块 4（含作废），六候选 → 该方法 81 → 81，速度差 0.928%。rate 未通过

[实现](../work/innovation-research/experiments/innovation2-batch02/I11/algorithm.py) · [配置](../work/innovation-research/experiments/innovation2-batch02/I11/config.json) · [启动](../work/innovation-research/experiments/innovation2-batch02/I11/run.py) · [测试](../work/innovation-research/experiments/innovation2-batch02/I11/test.py) · [实测记录](../work/innovation-research/experiments/innovation2-batch02/I11/record.json) · [方法及来源](../work/innovation-research/experiments/innovation2-batch02/I11/README.md)。符号 plan, unit, install, launch。参考 本批来源标记 P5。训练步数 0。


#### Batch02-I12 · 精确融合嵌入查表 Exact Position-Token Lookup

冷启动预合成所有位置与词向量，步内索引访问。区别 W19 预填，作用于每个自由生成步。额外约 156 MB 表与启动时间

STOP / 开发停止。开发块 4（含作废），六候选 → 该方法 81 → 81，速度差 0.299%。rate 未通过

[实现](../work/innovation-research/experiments/innovation2-batch02/I12/algorithm.py) · [配置](../work/innovation-research/experiments/innovation2-batch02/I12/config.json) · [启动](../work/innovation-research/experiments/innovation2-batch02/I12/run.py) · [测试](../work/innovation-research/experiments/innovation2-batch02/I12/test.py) · [实测记录](../work/innovation-research/experiments/innovation2-batch02/I12/record.json) · [方法及来源](../work/innovation-research/experiments/innovation2-batch02/I12/README.md)。符号 make_table, install, unit。参考 本批来源标记 B。训练步数 0。


#### Batch02-I13 · 词表树剪枝更新 Trie-Pruned Updates

以词类和前缀形成树，后序选择合并或拆分节点。搜索树分区，区别 Batch01 的隐通道和奇异方向。词表前缀偏置

STOP / 初筛停止。开发块 0（含作废）。生成筛查未过，见筛查原始分项

[实现](../work/innovation-research/experiments/innovation2-batch02/I13/algorithm.py) · [配置](../work/innovation-research/experiments/innovation2-batch02/I13/config.json) · [启动](../work/innovation-research/experiments/innovation2-batch02/I13/run.py) · [测试](../work/innovation-research/experiments/innovation2-batch02/I13/test.py) · [实测记录](../work/innovation-research/experiments/innovation2-batch02/I13/record.json) · [方法及来源](../work/innovation-research/experiments/innovation2-batch02/I13/README.md)。符号 Method, Method.optimize。参考 本批来源标记 B。训练步数 24。


#### Batch02-I14 · 词类信赖域搜索 Lexical Trust Search

对四类参数沿 MLE 增量三分搜索，只使用训练态估计 KL 惩罚。连续约束的分块步长，区别离散通道选择。贪心顺序影响结果

STOP / 初筛停止。开发块 0（含作废）。生成筛查未过，见筛查原始分项

[实现](../work/innovation-research/experiments/innovation2-batch02/I14/algorithm.py) · [配置](../work/innovation-research/experiments/innovation2-batch02/I14/config.json) · [启动](../work/innovation-research/experiments/innovation2-batch02/I14/run.py) · [测试](../work/innovation-research/experiments/innovation2-batch02/I14/test.py) · [实测记录](../work/innovation-research/experiments/innovation2-batch02/I14/record.json) · [方法及来源](../work/innovation-research/experiments/innovation2-batch02/I14/README.md)。符号 Method, Method.optimize。参考 本批来源标记 B。训练步数 24。


#### Batch02-I15 · 两边前缀软决策树 Prefix Soft Tree

四个可微分裂产生十六个叶节点的联合路径概率。已完成两条边时仅预警，不给边重新加权。叶样本稀疏

STOP / 初筛停止。开发块 0（含作废）。校准门未过

[实现](../work/innovation-research/experiments/innovation2-batch02/I15/algorithm.py) · [配置](../work/innovation-research/experiments/innovation2-batch02/I15/config.json) · [启动](../work/innovation-research/experiments/innovation2-batch02/I15/run.py) · [测试](../work/innovation-research/experiments/innovation2-batch02/I15/test.py) · [实测记录](../work/innovation-research/experiments/innovation2-batch02/I15/record.json) · [方法及来源](../work/innovation-research/experiments/innovation2-batch02/I15/README.md)。符号 Classifier, Classifier.__init__, Classifier.forward。参考 本批来源标记 B。训练步数 24。


#### Batch02-I16 · 前缀证据强度预测 Evidence Prefix Critic

输出 Beta 两个形状参数，以期望负对数和证据惩罚学习。相对上批集成，直接预测分布浓度。先验过强

STOP / 初筛停止。开发块 0（含作废）。校准门未过

[实现](../work/innovation-research/experiments/innovation2-batch02/I16/algorithm.py) · [配置](../work/innovation-research/experiments/innovation2-batch02/I16/config.json) · [启动](../work/innovation-research/experiments/innovation2-batch02/I16/run.py) · [测试](../work/innovation-research/experiments/innovation2-batch02/I16/test.py) · [实测记录](../work/innovation-research/experiments/innovation2-batch02/I16/record.json) · [方法及来源](../work/innovation-research/experiments/innovation2-batch02/I16/README.md)。符号 Classifier, Classifier.__init__, Classifier.concentrations, Classifier.forward, Classifier.loss。参考 本批来源标记 B。训练步数 24。


#### Batch02-I17 · 失效风险排序训练 Pairwise Failure Ranking

训练内正负配对，二元似然与排序损失联合优化。学习原生判退风险，不重排六候选。分值未校准

STOP / 初筛停止。开发块 0（含作废）。校准门未过

[实现](../work/innovation-research/experiments/innovation2-batch02/I17/algorithm.py) · [配置](../work/innovation-research/experiments/innovation2-batch02/I17/config.json) · [启动](../work/innovation-research/experiments/innovation2-batch02/I17/run.py) · [测试](../work/innovation-research/experiments/innovation2-batch02/I17/test.py) · [实测记录](../work/innovation-research/experiments/innovation2-batch02/I17/record.json) · [方法及来源](../work/innovation-research/experiments/innovation2-batch02/I17/README.md)。符号 Classifier, Classifier.__init__, Classifier.forward, Classifier.loss。参考 本批来源标记 B。训练步数 24。


#### Batch02-I18 · 闭式联想读出 Ridge Associative Readout

训练态与下一词的正则最小二乘解析记忆。全局求解，不做 Batch01 原型聚类。线性外推偏差

STOP / 初筛停止。开发块 0（含作废）。生成筛查未过，见筛查原始分项

[实现](../work/innovation-research/experiments/innovation2-batch02/I18/algorithm.py) · [配置](../work/innovation-research/experiments/innovation2-batch02/I18/config.json) · [启动](../work/innovation-research/experiments/innovation2-batch02/I18/run.py) · [测试](../work/innovation-research/experiments/innovation2-batch02/I18/test.py) · [实测记录](../work/innovation-research/experiments/innovation2-batch02/I18/record.json) · [方法及来源](../work/innovation-research/experiments/innovation2-batch02/I18/README.md)。符号 Method, Method.__init__, Method.prepare, Method.forward。参考 本批来源标记 B。训练步数 24。


#### Batch02-I19 · 后继共现回投 Continuation Backprojection

历史训练邻接转移矩阵估计后继，再回投至词表。仅用教师训练相邻词，无未来样本信息或多步提议。高频后继可能主导

STOP / 初筛停止。开发块 0（含作废）。生成筛查未过，见筛查原始分项

[实现](../work/innovation-research/experiments/innovation2-batch02/I19/algorithm.py) · [配置](../work/innovation-research/experiments/innovation2-batch02/I19/config.json) · [启动](../work/innovation-research/experiments/innovation2-batch02/I19/run.py) · [测试](../work/innovation-research/experiments/innovation2-batch02/I19/test.py) · [实测记录](../work/innovation-research/experiments/innovation2-batch02/I19/record.json) · [方法及来源](../work/innovation-research/experiments/innovation2-batch02/I19/README.md)。符号 Method, Method.__init__, Method.prepare, Method.forward。参考 本批来源标记 B。训练步数 24。


#### Batch02-I20 · 圆周隐变量读出 Circular Latent Features

计算 24 个学习相位的正余弦拼接。在同一步嵌入周期特征，不混合历史词元频谱。表示周期与物理周期无保证

STOP / 初筛停止。开发块 0（含作废）。生成筛查未过，见筛查原始分项

[实现](../work/innovation-research/experiments/innovation2-batch02/I20/algorithm.py) · [配置](../work/innovation-research/experiments/innovation2-batch02/I20/config.json) · [启动](../work/innovation-research/experiments/innovation2-batch02/I20/run.py) · [测试](../work/innovation-research/experiments/innovation2-batch02/I20/test.py) · [实测记录](../work/innovation-research/experiments/innovation2-batch02/I20/record.json) · [方法及来源](../work/innovation-research/experiments/innovation2-batch02/I20/README.md)。符号 Method, Method.__init__, Method.forward。参考 本批来源标记 B。训练步数 24。


#### Batch03-I01 · 迭代联想注意力 Iterative Associative Attention

通过键内积将查询第一次命中的分布反馈到第二次键寻址。两步检索动态不使用 Batch01 的静态聚类标签。反馈集中于少量键

STOP / 初筛停止。开发块 0（含作废）。生成筛查未过，见筛查原始分项

[实现](../work/innovation-research/experiments/innovation2-batch03/I01/algorithm.py) · [配置](../work/innovation-research/experiments/innovation2-batch03/I01/config.json) · [启动](../work/innovation-research/experiments/innovation2-batch03/I01/run.py) · [测试](../work/innovation-research/experiments/innovation2-batch03/I01/test.py) · [实测记录](../work/innovation-research/experiments/innovation2-batch03/I01/record.json) · [方法及来源](../work/innovation-research/experiments/innovation2-batch03/I01/README.md)。符号 Method, Method.__init__, Method.forward。参考 本批来源标记 B。训练步数 24。


#### Batch03-I02 · 柯西核头混合 Cauchy Kernel Attention

从隐态预测正查询与正键，建立递减核并行归一。非 Softmax 差分和双随机传输。方向表达能力有限

STOP / 初筛停止。开发块 0（含作废）。生成筛查未过，见筛查原始分项

[实现](../work/innovation-research/experiments/innovation2-batch03/I02/algorithm.py) · [配置](../work/innovation-research/experiments/innovation2-batch03/I02/config.json) · [启动](../work/innovation-research/experiments/innovation2-batch03/I02/run.py) · [测试](../work/innovation-research/experiments/innovation2-batch03/I02/test.py) · [实测记录](../work/innovation-research/experiments/innovation2-batch03/I02/record.json) · [方法及来源](../work/innovation-research/experiments/innovation2-batch03/I02/README.md)。符号 Method, Method.__init__, Method.forward。参考 本批来源标记 B。训练步数 24。


#### Batch03-I03 · 克罗内克通道适配 Kronecker Adapter

在 16×32 重排后的融合张量上做双边映射。不限制成对旋转和正交性。低分离秩带来偏差

STOP / 初筛停止。开发块 0（含作废）。生成筛查未过，见筛查原始分项

[实现](../work/innovation-research/experiments/innovation2-batch03/I03/algorithm.py) · [配置](../work/innovation-research/experiments/innovation2-batch03/I03/config.json) · [启动](../work/innovation-research/experiments/innovation2-batch03/I03/run.py) · [测试](../work/innovation-research/experiments/innovation2-batch03/I03/test.py) · [实测记录](../work/innovation-research/experiments/innovation2-batch03/I03/record.json) · [方法及来源](../work/innovation-research/experiments/innovation2-batch03/I03/README.md)。符号 Method, Method.__init__, Method.forward。参考 本批来源标记 B。训练步数 24。


#### Batch03-I04 · 稀疏赢家神经头 K-Winner Residual

只保留投影中最大幅值的五个坐标并回投。隐藏特征竞争，不操作可选 Token 集。排名不稳定

STOP / 初筛停止。开发块 0（含作废）。生成筛查未过，见筛查原始分项

[实现](../work/innovation-research/experiments/innovation2-batch03/I04/algorithm.py) · [配置](../work/innovation-research/experiments/innovation2-batch03/I04/config.json) · [启动](../work/innovation-research/experiments/innovation2-batch03/I04/run.py) · [测试](../work/innovation-research/experiments/innovation2-batch03/I04/test.py) · [实测记录](../work/innovation-research/experiments/innovation2-batch03/I04/record.json) · [方法及来源](../work/innovation-research/experiments/innovation2-batch03/I04/README.md)。符号 Method, Method.__init__, Method.forward。参考 本批来源标记 B。训练步数 24。


#### Batch03-I05 · 张量列车残差 Tensor-Train Residual

输入投影为六段，依次收缩共享三阶核。沿同位置特征收缩，不回写 KV。串行收缩慢

STOP / 初筛停止。开发块 0（含作废）。生成筛查未过，见筛查原始分项

[实现](../work/innovation-research/experiments/innovation2-batch03/I05/algorithm.py) · [配置](../work/innovation-research/experiments/innovation2-batch03/I05/config.json) · [启动](../work/innovation-research/experiments/innovation2-batch03/I05/run.py) · [测试](../work/innovation-research/experiments/innovation2-batch03/I05/test.py) · [实测记录](../work/innovation-research/experiments/innovation2-batch03/I05/record.json) · [方法及来源](../work/innovation-research/experiments/innovation2-batch03/I05/README.md)。符号 Method, Method.__init__, Method.forward。参考 本批来源标记 B。训练步数 24。


#### Batch03-I06 · 置信残差聚焦 Focal Residual Risk

以真实标签的概率残差连续加权。按真词置信度反传，不分组筛候选。持续鼓励噪声

STOP / 初筛停止。开发块 0（含作废）。生成筛查未过，见筛查原始分项

[实现](../work/innovation-research/experiments/innovation2-batch03/I06/algorithm.py) · [配置](../work/innovation-research/experiments/innovation2-batch03/I06/config.json) · [启动](../work/innovation-research/experiments/innovation2-batch03/I06/run.py) · [测试](../work/innovation-research/experiments/innovation2-batch03/I06/test.py) · [实测记录](../work/innovation-research/experiments/innovation2-batch03/I06/record.json) · [方法及来源](../work/innovation-research/experiments/innovation2-batch03/I06/README.md)。符号 Method, Method.loss。参考 本批来源标记 B。训练步数 24。


#### Batch03-I07 · 原型几何漂移惩罚 Soft Gram Retention

对全词典内积矩阵变化施加软惩罚。与正交网络不同，允许在损失支持下改变词间关系。可能过度保守

STOP / 初筛停止。开发块 0（含作废）。生成筛查未过，见筛查原始分项

[实现](../work/innovation-research/experiments/innovation2-batch03/I07/algorithm.py) · [配置](../work/innovation-research/experiments/innovation2-batch03/I07/config.json) · [启动](../work/innovation-research/experiments/innovation2-batch03/I07/run.py) · [测试](../work/innovation-research/experiments/innovation2-batch03/I07/test.py) · [实测记录](../work/innovation-research/experiments/innovation2-batch03/I07/record.json) · [方法及来源](../work/innovation-research/experiments/innovation2-batch03/I07/README.md)。符号 Method, Method.__init__, Method.loss。参考 本批来源标记 B。训练步数 24。


#### Batch03-I08 · 端点累积分布风险 Endpoint CDF Risk

将编号位置分布归一后对齐目标阶跃函数。按顺序监督，不是独立端点分类头。编号距离未必对应空间距离

STOP / 初筛停止。开发块 0（含作废）。生成筛查未过，见筛查原始分项

[实现](../work/innovation-research/experiments/innovation2-batch03/I08/algorithm.py) · [配置](../work/innovation-research/experiments/innovation2-batch03/I08/config.json) · [启动](../work/innovation-research/experiments/innovation2-batch03/I08/run.py) · [测试](../work/innovation-research/experiments/innovation2-batch03/I08/test.py) · [实测记录](../work/innovation-research/experiments/innovation2-batch03/I08/record.json) · [方法及来源](../work/innovation-research/experiments/innovation2-batch03/I08/README.md)。符号 Method, Method.__init__, Method.loss。参考 本批来源标记 B。训练步数 24。


#### Batch03-I09 · 次序自辨别 Relative Order Probe

相邻完整端点自标注先后，用投影差学习排序。学习相邻有序关系，非单词角色分类。语法捷径

STOP / 初筛停止。开发块 0（含作废）。生成筛查未过，见筛查原始分项

[实现](../work/innovation-research/experiments/innovation2-batch03/I09/algorithm.py) · [配置](../work/innovation-research/experiments/innovation2-batch03/I09/config.json) · [启动](../work/innovation-research/experiments/innovation2-batch03/I09/run.py) · [测试](../work/innovation-research/experiments/innovation2-batch03/I09/test.py) · [实测记录](../work/innovation-research/experiments/innovation2-batch03/I09/record.json) · [方法及来源](../work/innovation-research/experiments/innovation2-batch03/I09/README.md)。符号 Method, Method.__init__, Method.loss。参考 本批来源标记 B。训练步数 24。


#### Batch03-I10 · 同角色半样本矩对齐 Split-Moment Matching

将角色内奇偶子样本的二阶矩拉近。不需要对比正负对，也不插值。降低真实异质性

STOP / 初筛停止。开发块 0（含作废）。生成筛查未过，见筛查原始分项

[实现](../work/innovation-research/experiments/innovation2-batch03/I10/algorithm.py) · [配置](../work/innovation-research/experiments/innovation2-batch03/I10/config.json) · [启动](../work/innovation-research/experiments/innovation2-batch03/I10/run.py) · [测试](../work/innovation-research/experiments/innovation2-batch03/I10/test.py) · [实测记录](../work/innovation-research/experiments/innovation2-batch03/I10/record.json) · [方法及来源](../work/innovation-research/experiments/innovation2-batch03/I10/README.md)。符号 Method, Method.loss。参考 本批来源标记 B。训练步数 24。


#### Batch03-I11 · 按输出需求裁剪能量求导 Output-Selective Energy Execution

只在 P0 的单结构路径执行原权重的能量子图，与现有共享选择器构成四臂实验。贡献候选是输出需求的精确特化，原共享不计新方法。省下的求导可能被几何尾部覆盖

STOP / 正式 4/6。开发块 4（含作废），六候选 → 该方法 73 → 73，速度差 13.216%。开发和独立确认通过，正式 D、E 分别 +6.09%、+8.67%，未逐组过线。

[实现](../work/innovation-research/experiments/innovation2-batch03/I11/algorithm.py) · [配置](../work/innovation-research/experiments/innovation2-batch03/I11/config.json) · [启动](../work/innovation-research/experiments/innovation2-batch03/I11/run.py) · [测试](../work/innovation-research/experiments/innovation2-batch03/I11/test.py) · [实测记录](../work/innovation-research/experiments/innovation2-batch03/I11/record.json) · [方法及来源](../work/innovation-research/experiments/innovation2-batch03/I11/README.md)。符号 unit, install, main。参考 本批来源标记 P6。训练步数 0。


#### Batch03-I12 · 基于支持上限的排序消除 Support-Bounded Top-K Elision

证明各阶段合法数最多 27，直接省去第 50 大值查询和二次掩码。不更改采样分布或合规集。单个算子未必可测

STOP / 开发停止。开发块 4（含作废），六候选 → 该方法 73 → 73，速度差 -2.663%。rate 未通过

[实现](../work/innovation-research/experiments/innovation2-batch03/I12/algorithm.py) · [配置](../work/innovation-research/experiments/innovation2-batch03/I12/config.json) · [启动](../work/innovation-research/experiments/innovation2-batch03/I12/run.py) · [测试](../work/innovation-research/experiments/innovation2-batch03/I12/test.py) · [实测记录](../work/innovation-research/experiments/innovation2-batch03/I12/record.json) · [方法及来源](../work/innovation-research/experiments/innovation2-batch03/I12/README.md)。符号 install, unit。参考 本批来源标记 B。训练步数 0。


#### Batch03-I13 · 残差字典量化搜索 Residual Quantizer Search

在增量上交替求离散指派和九个码字，按误差收敛。与 Batch02 词表树不同，按值聚合跨行标量。折叠后不会直接加速

STOP / 初筛停止。开发块 0（含作废）。生成筛查未过，见筛查原始分项

[实现](../work/innovation-research/experiments/innovation2-batch03/I13/algorithm.py) · [配置](../work/innovation-research/experiments/innovation2-batch03/I13/config.json) · [启动](../work/innovation-research/experiments/innovation2-batch03/I13/run.py) · [测试](../work/innovation-research/experiments/innovation2-batch03/I13/test.py) · [实测记录](../work/innovation-research/experiments/innovation2-batch03/I13/record.json) · [方法及来源](../work/innovation-research/experiments/innovation2-batch03/I13/README.md)。符号 Method, Method.optimize。参考 本批来源标记 B。训练步数 24。


#### Batch03-I14 · 行增量退火搜索 Vocabulary Row Annealing

依照训练词频采样输出行，翻转原始或更新状态，以退火准则接受。搜索对象为输出词行，与通道选择和奇异方向不同。轨迹短且动作不充分

STOP / 初筛停止。开发块 0（含作废）。生成筛查未过，见筛查原始分项

[实现](../work/innovation-research/experiments/innovation2-batch03/I14/algorithm.py) · [配置](../work/innovation-research/experiments/innovation2-batch03/I14/config.json) · [启动](../work/innovation-research/experiments/innovation2-batch03/I14/run.py) · [测试](../work/innovation-research/experiments/innovation2-batch03/I14/test.py) · [实测记录](../work/innovation-research/experiments/innovation2-batch03/I14/record.json) · [方法及来源](../work/innovation-research/experiments/innovation2-batch03/I14/README.md)。符号 Method, Method.optimize。参考 本批来源标记 B。训练步数 24。


#### Batch03-I15 · 前缀序列扫描风险 GRU Histogram Critic

循环扫描前两条边和声明的频率向量。预测最终拓扑准入，非 B3 或原生单标签。特征次序是词典次序

STOP / 初筛停止。开发块 0（含作废）。校准门未过

[实现](../work/innovation-research/experiments/innovation2-batch03/I15/algorithm.py) · [配置](../work/innovation-research/experiments/innovation2-batch03/I15/config.json) · [启动](../work/innovation-research/experiments/innovation2-batch03/I15/run.py) · [测试](../work/innovation-research/experiments/innovation2-batch03/I15/test.py) · [实测记录](../work/innovation-research/experiments/innovation2-batch03/I15/record.json) · [方法及来源](../work/innovation-research/experiments/innovation2-batch03/I15/README.md)。符号 Classifier, Classifier.__init__, Classifier.forward。参考 本批来源标记 B。训练步数 24。


#### Batch03-I16 · 局部卷积风险 Convolutional Eligibility Critic

两层一维卷积和全局最大池化。在频率特征上识别模式，不修改 Transformer 注意力。词典邻近不表示物理邻近

STOP / 初筛停止。开发块 0（含作废）。校准门未过

[实现](../work/innovation-research/experiments/innovation2-batch03/I16/algorithm.py) · [配置](../work/innovation-research/experiments/innovation2-batch03/I16/config.json) · [启动](../work/innovation-research/experiments/innovation2-batch03/I16/run.py) · [测试](../work/innovation-research/experiments/innovation2-batch03/I16/test.py) · [实测记录](../work/innovation-research/experiments/innovation2-batch03/I16/record.json) · [方法及来源](../work/innovation-research/experiments/innovation2-batch03/I16/README.md)。符号 Classifier, Classifier.__init__, Classifier.forward。参考 本批来源标记 B。训练步数 24。


#### Batch03-I17 · 非对称风险预测 Asymmetric Eligibility Loss

为正负类使用不同的难度指数。按标签非对称抑制易负例，无事后重排。概率可能偏高

STOP / 初筛停止。开发块 0（含作废）。校准门未过

[实现](../work/innovation-research/experiments/innovation2-batch03/I17/algorithm.py) · [配置](../work/innovation-research/experiments/innovation2-batch03/I17/config.json) · [启动](../work/innovation-research/experiments/innovation2-batch03/I17/run.py) · [测试](../work/innovation-research/experiments/innovation2-batch03/I17/test.py) · [实测记录](../work/innovation-research/experiments/innovation2-batch03/I17/record.json) · [方法及来源](../work/innovation-research/experiments/innovation2-batch03/I17/README.md)。符号 Classifier, Classifier.__init__, Classifier.forward, Classifier.loss。参考 本批来源标记 B。训练步数 24。


#### Batch03-I18 · 协方差白化读出 Shrunk Whitening

训练集估计带岭项的逆平方根协方差。无目标标签的白化，不是闭式监督记忆。放大冗余方向

STOP / 初筛停止。开发块 0（含作废）。生成筛查未过，见筛查原始分项

[实现](../work/innovation-research/experiments/innovation2-batch03/I18/algorithm.py) · [配置](../work/innovation-research/experiments/innovation2-batch03/I18/config.json) · [启动](../work/innovation-research/experiments/innovation2-batch03/I18/run.py) · [测试](../work/innovation-research/experiments/innovation2-batch03/I18/test.py) · [实测记录](../work/innovation-research/experiments/innovation2-batch03/I18/record.json) · [方法及来源](../work/innovation-research/experiments/innovation2-batch03/I18/README.md)。符号 Method, Method.__init__, Method.prepare, Method.forward。参考 本批来源标记 B。训练步数 24。


#### Batch03-I19 · 符号哈希记忆 Hyperplane Hash Memory

七个随机超平面将训练态分到 128 个桶并检索平滑频率。不聚类，按二进制地址固定访问。哈希碰撞

STOP / 初筛停止。开发块 0（含作废）。生成筛查未过，见筛查原始分项

[实现](../work/innovation-research/experiments/innovation2-batch03/I19/algorithm.py) · [配置](../work/innovation-research/experiments/innovation2-batch03/I19/config.json) · [启动](../work/innovation-research/experiments/innovation2-batch03/I19/run.py) · [测试](../work/innovation-research/experiments/innovation2-batch03/I19/test.py) · [实测记录](../work/innovation-research/experiments/innovation2-batch03/I19/record.json) · [方法及来源](../work/innovation-research/experiments/innovation2-batch03/I19/README.md)。符号 Method, Method.__init__, Method.code, Method.prepare, Method.forward。参考 本批来源标记 B。训练步数 24。


#### Batch03-I20 · 双曲词典残差 Hyperbolic Prototype Readout

将隐态与原型映射到球内并使用庞加莱距离扣分。通过非欧距离表达层次，不指定结构模式。缺少层次监督

STOP / 初筛停止。开发块 0（含作废）。生成筛查未过，见筛查原始分项

[实现](../work/innovation-research/experiments/innovation2-batch03/I20/algorithm.py) · [配置](../work/innovation-research/experiments/innovation2-batch03/I20/config.json) · [启动](../work/innovation-research/experiments/innovation2-batch03/I20/run.py) · [测试](../work/innovation-research/experiments/innovation2-batch03/I20/test.py) · [实测记录](../work/innovation-research/experiments/innovation2-batch03/I20/record.json) · [方法及来源](../work/innovation-research/experiments/innovation2-batch03/I20/README.md)。符号 Method, Method.__init__, Method.forward。参考 本批来源标记 B。训练步数 24。


#### Batch04-I01 · 差分注意力 Differential Channel Attention

通道切片分八组反向分布相减。抵消共同值成分，非此前双线性头。差值噪声

STOP / 初筛停止。开发块 0（含作废）。生成筛查未过，见筛查原始分项

[实现](../work/innovation-research/experiments/innovation2-batch04/I01/algorithm.py) · [配置](../work/innovation-research/experiments/innovation2-batch04/I01/config.json) · [启动](../work/innovation-research/experiments/innovation2-batch04/I01/run.py) · [测试](../work/innovation-research/experiments/innovation2-batch04/I01/test.py) · [实测记录](../work/innovation-research/experiments/innovation2-batch04/I01/record.json) · [方法及来源](../work/innovation-research/experiments/innovation2-batch04/I01/README.md)。符号 Method, Method.__init__, Method.forward。参考 本批来源标记 B。训练步数 24。


#### Batch04-I02 · 单纯形稀疏注意力 Simplex Projection Attention

排序后求概率单纯形投影。阈值来自可变支撑集，非固定 K。死键

STOP / 初筛停止。开发块 0（含作废）。生成筛查未过，见筛查原始分项

[实现](../work/innovation-research/experiments/innovation2-batch04/I02/algorithm.py) · [配置](../work/innovation-research/experiments/innovation2-batch04/I02/config.json) · [启动](../work/innovation-research/experiments/innovation2-batch04/I02/run.py) · [测试](../work/innovation-research/experiments/innovation2-batch04/I02/test.py) · [实测记录](../work/innovation-research/experiments/innovation2-batch04/I02/record.json) · [方法及来源](../work/innovation-research/experiments/innovation2-batch04/I02/README.md)。符号 Method, Method.__init__, Method.forward。参考 本批来源标记 B。训练步数 24。


#### Batch04-I03 · 梯度分域低秩读出 Split-Gradient LoRA

首批续写梯度奇异分解。在读出内部保留原权重与首批补偿。单批偏差

STOP / 初筛停止。开发块 0（含作废）。生成筛查未过，见筛查原始分项

[实现](../work/innovation-research/experiments/innovation2-batch04/I03/algorithm.py) · [配置](../work/innovation-research/experiments/innovation2-batch04/I03/config.json) · [启动](../work/innovation-research/experiments/innovation2-batch04/I03/run.py) · [测试](../work/innovation-research/experiments/innovation2-batch04/I03/test.py) · [实测记录](../work/innovation-research/experiments/innovation2-batch04/I03/record.json) · [方法及来源](../work/innovation-research/experiments/innovation2-batch04/I03/README.md)。符号 Method, Method.__init__, Method.prepare, Method.forward。参考 本批来源标记 P7。训练步数 24。


#### Batch04-I04 · 深度卷积极值融合 Depthwise Extremum Fusion

八组深度卷积后融合极值与均值。聚合的是隐通道局部峰，非词元序列。通道顺序任意

STOP / 初筛停止。开发块 0（含作废）。生成筛查未过，见筛查原始分项

[实现](../work/innovation-research/experiments/innovation2-batch04/I04/algorithm.py) · [配置](../work/innovation-research/experiments/innovation2-batch04/I04/config.json) · [启动](../work/innovation-research/experiments/innovation2-batch04/I04/run.py) · [测试](../work/innovation-research/experiments/innovation2-batch04/I04/test.py) · [实测记录](../work/innovation-research/experiments/innovation2-batch04/I04/record.json) · [方法及来源](../work/innovation-research/experiments/innovation2-batch04/I04/README.md)。符号 Method, Method.__init__, Method.forward。参考 本批来源标记 B。训练步数 24。


#### Batch04-I05 · 正弦递归读出 Iterated Sine Readout

三次共享权重状态迭代。共享迭代状态无键检索。非线性欠稳

STOP / 初筛停止。开发块 0（含作废）。生成筛查未过，见筛查原始分项

[实现](../work/innovation-research/experiments/innovation2-batch04/I05/algorithm.py) · [配置](../work/innovation-research/experiments/innovation2-batch04/I05/config.json) · [启动](../work/innovation-research/experiments/innovation2-batch04/I05/run.py) · [测试](../work/innovation-research/experiments/innovation2-batch04/I05/test.py) · [实测记录](../work/innovation-research/experiments/innovation2-batch04/I05/record.json) · [方法及来源](../work/innovation-research/experiments/innovation2-batch04/I05/README.md)。符号 Method, Method.__init__, Method.forward。参考 本批来源标记 B。训练步数 24。


#### Batch04-I06 · 困难位置配分损失 Hard-Position Partition Penalty

仅对 CE 大于 0.1 的位置约束配分。约束绝对配分，非概率校准。抵消标签梯度

STOP / 初筛停止。开发块 0（含作废）。生成筛查未过，见筛查原始分项

[实现](../work/innovation-research/experiments/innovation2-batch04/I06/algorithm.py) · [配置](../work/innovation-research/experiments/innovation2-batch04/I06/config.json) · [启动](../work/innovation-research/experiments/innovation2-batch04/I06/run.py) · [测试](../work/innovation-research/experiments/innovation2-batch04/I06/test.py) · [实测记录](../work/innovation-research/experiments/innovation2-batch04/I06/record.json) · [方法及来源](../work/innovation-research/experiments/innovation2-batch04/I06/README.md)。符号 Method, Method.loss。参考 本批来源标记 B。训练步数 24。


#### Batch04-I07 · 边端点软对齐 Soft Endpoint Assignment

仅作局部辅助，直接和互换两端分数边缘化。保留原图监督，不认定交换即等价。未同步反转平移

STOP / 初筛停止。开发块 0（含作废）。生成筛查未过，见筛查原始分项

[实现](../work/innovation-research/experiments/innovation2-batch04/I07/algorithm.py) · [配置](../work/innovation-research/experiments/innovation2-batch04/I07/config.json) · [启动](../work/innovation-research/experiments/innovation2-batch04/I07/run.py) · [测试](../work/innovation-research/experiments/innovation2-batch04/I07/test.py) · [实测记录](../work/innovation-research/experiments/innovation2-batch04/I07/record.json) · [方法及来源](../work/innovation-research/experiments/innovation2-batch04/I07/README.md)。符号 Method, Method.loss。参考 本批来源标记 B。训练步数 24。


#### Batch04-I08 · 角色校准矩 Role Calibration Moment

按边角色惩罚置信度均差。分组矩约束区别逐词得分。抵消子群误差

STOP / 初筛停止。开发块 0（含作废）。生成筛查未过，见筛查原始分项

[实现](../work/innovation-research/experiments/innovation2-batch04/I08/algorithm.py) · [配置](../work/innovation-research/experiments/innovation2-batch04/I08/config.json) · [启动](../work/innovation-research/experiments/innovation2-batch04/I08/run.py) · [测试](../work/innovation-research/experiments/innovation2-batch04/I08/test.py) · [实测记录](../work/innovation-research/experiments/innovation2-batch04/I08/record.json) · [方法及来源](../work/innovation-research/experiments/innovation2-batch04/I08/README.md)。符号 Method, Method.loss。参考 本批来源标记 B。训练步数 24。


#### Batch04-I09 · 跨位置隐态预见 Delayed State Prediction

以边末位置隐态压缩作训练目标。跨时预测仅训练有教师状态。边内噪声

STOP / 初筛停止。开发块 0（含作废）。生成筛查未过，见筛查原始分项

[实现](../work/innovation-research/experiments/innovation2-batch04/I09/algorithm.py) · [配置](../work/innovation-research/experiments/innovation2-batch04/I09/config.json) · [启动](../work/innovation-research/experiments/innovation2-batch04/I09/run.py) · [测试](../work/innovation-research/experiments/innovation2-batch04/I09/test.py) · [实测记录](../work/innovation-research/experiments/innovation2-batch04/I09/record.json) · [方法及来源](../work/innovation-research/experiments/innovation2-batch04/I09/README.md)。符号 Method, Method.__init__, Method.loss。参考 本批来源标记 B。训练步数 24。


#### Batch04-I10 · 切空间对抗增强 Tangent Adversarial Training

沿与 h 正交的交叉熵梯度归一化扰动。局部最坏方向区别混合样本。多一遍计算

STOP / 初筛停止。开发块 0（含作废）。生成筛查未过，见筛查原始分项

[实现](../work/innovation-research/experiments/innovation2-batch04/I10/algorithm.py) · [配置](../work/innovation-research/experiments/innovation2-batch04/I10/config.json) · [启动](../work/innovation-research/experiments/innovation2-batch04/I10/run.py) · [测试](../work/innovation-research/experiments/innovation2-batch04/I10/test.py) · [实测记录](../work/innovation-research/experiments/innovation2-batch04/I10/record.json) · [方法及来源](../work/innovation-research/experiments/innovation2-batch04/I10/README.md)。符号 Method, Method.loss。参考 本批来源标记 B。训练步数 24。


#### Batch04-I11 · 跨进程导入依赖裁剪 Multi-Process Import Cut

统计调用链，按消费者延迟绘图与分析导入，评测进程选择无图形分支。前批执行子图和进程复用均有独立对照，本项处理可选依赖多入口。导入副作用

BLOCKED / 系统优化。开发块 4（含作废），六候选 → 该方法 71 → 71，速度差 16.893%。原六候选对照 A 组超时。后续另行修复并完成两轮六组达标，强对照下增量有限。

[实现](../work/innovation-research/experiments/innovation2-batch04/I11/algorithm.py) · [配置](../work/innovation-research/experiments/innovation2-batch04/I11/config.json) · [启动](../work/innovation-research/experiments/innovation2-batch04/I11/run.py) · [测试](../work/innovation-research/experiments/innovation2-batch04/I11/test.py) · [实测记录](../work/innovation-research/experiments/innovation2-batch04/I11/record.json) · [方法及来源](../work/innovation-research/experiments/innovation2-batch04/I11/README.md)。符号 choose, defer, unit, install, load, main。参考 本批来源标记 B。训练步数 0。


#### Batch04-I12 · 因果掩码块查表 Causal Tile Bank

按缓存深度和列号预构造三角表。不改语法表和嵌入。访存大于算术

STOP / 开发停止。开发块 4（含作废），六候选 → 该方法 71 → 71，速度差 -0.083%。rate 未通过

[实现](../work/innovation-research/experiments/innovation2-batch04/I12/algorithm.py) · [配置](../work/innovation-research/experiments/innovation2-batch04/I12/config.json) · [启动](../work/innovation-research/experiments/innovation2-batch04/I12/run.py) · [测试](../work/innovation-research/experiments/innovation2-batch04/I12/test.py) · [实测记录](../work/innovation-research/experiments/innovation2-batch04/I12/record.json) · [方法及来源](../work/innovation-research/experiments/innovation2-batch04/I12/README.md)。符号 bank, install, unit。参考 本批来源标记 B。训练步数 0。


#### Batch04-I13 · 凸线搜索读出 Likelihood Line Search

首 32 个训练组成似然导数二分。凸截线，非退火。训练子集过拟合

STOP / 初筛停止。开发块 0（含作废）。生成筛查未过，见筛查原始分项

[实现](../work/innovation-research/experiments/innovation2-batch04/I13/algorithm.py) · [配置](../work/innovation-research/experiments/innovation2-batch04/I13/config.json) · [启动](../work/innovation-research/experiments/innovation2-batch04/I13/run.py) · [测试](../work/innovation-research/experiments/innovation2-batch04/I13/test.py) · [实测记录](../work/innovation-research/experiments/innovation2-batch04/I13/record.json) · [方法及来源](../work/innovation-research/experiments/innovation2-batch04/I13/README.md)。符号 Method, Method.optimize。参考 本批来源标记 B。训练步数 24。


#### Batch04-I14 · 置信上界通道删减 UCB Block Removal

按移除各组后的训练收益分配观测。动作是禁止某组更新而非行量化。动作间依赖

STOP / 初筛停止。开发块 0（含作废）。生成筛查未过，见筛查原始分项

[实现](../work/innovation-research/experiments/innovation2-batch04/I14/algorithm.py) · [配置](../work/innovation-research/experiments/innovation2-batch04/I14/config.json) · [启动](../work/innovation-research/experiments/innovation2-batch04/I14/run.py) · [测试](../work/innovation-research/experiments/innovation2-batch04/I14/test.py) · [实测记录](../work/innovation-research/experiments/innovation2-batch04/I14/record.json) · [方法及来源](../work/innovation-research/experiments/innovation2-batch04/I14/README.md)。符号 Method, Method.optimize。参考 本批来源标记 B。训练步数 24。


#### Batch04-I15 · 前缀谱风险 Spectral Prefix Critic

多频余弦投影后训练拒绝分数。无径向中心。频率混叠

STOP / 初筛停止。开发块 0（含作废）。校准门未过

[实现](../work/innovation-research/experiments/innovation2-batch04/I15/algorithm.py) · [配置](../work/innovation-research/experiments/innovation2-batch04/I15/config.json) · [启动](../work/innovation-research/experiments/innovation2-batch04/I15/run.py) · [测试](../work/innovation-research/experiments/innovation2-batch04/I15/test.py) · [实测记录](../work/innovation-research/experiments/innovation2-batch04/I15/record.json) · [方法及来源](../work/innovation-research/experiments/innovation2-batch04/I15/README.md)。符号 Classifier, Classifier.__init__, Classifier.forward。参考 本批来源标记 B。训练步数 24。


#### Batch04-I16 · 收缩判别校正 Shrunk Density Critic

分组估计方差和均值叠加残差。显式利用类别条件二次密度。相关特征重复计数

STOP / 初筛停止。开发块 0（含作废）。校准门未过

[实现](../work/innovation-research/experiments/innovation2-batch04/I16/algorithm.py) · [配置](../work/innovation-research/experiments/innovation2-batch04/I16/config.json) · [启动](../work/innovation-research/experiments/innovation2-batch04/I16/run.py) · [测试](../work/innovation-research/experiments/innovation2-batch04/I16/test.py) · [实测记录](../work/innovation-research/experiments/innovation2-batch04/I16/record.json) · [方法及来源](../work/innovation-research/experiments/innovation2-batch04/I16/README.md)。符号 Classifier, Classifier.__init__, Classifier.forward, Classifier.loss。参考 本批来源标记 B。训练步数 24。


#### Batch04-I17 · 输入梯度正则敏感性 Jacobian Critic

训练中约束输入 Jacobian。约束敏感性，非类别损失。欠拟合

STOP / 初筛停止。开发块 0（含作废）。校准门未过

[实现](../work/innovation-research/experiments/innovation2-batch04/I17/algorithm.py) · [配置](../work/innovation-research/experiments/innovation2-batch04/I17/config.json) · [启动](../work/innovation-research/experiments/innovation2-batch04/I17/run.py) · [测试](../work/innovation-research/experiments/innovation2-batch04/I17/test.py) · [实测记录](../work/innovation-research/experiments/innovation2-batch04/I17/record.json) · [方法及来源](../work/innovation-research/experiments/innovation2-batch04/I17/README.md)。符号 Classifier, Classifier.__init__, Classifier.forward, Classifier.loss。参考 本批来源标记 B。训练步数 24。


#### Batch04-I18 · 隐通道相关表示 Channel Autocorrelation

分段环移一格计算标准化自相关。非多尺度幅值。局部性不足

STOP / 初筛停止。开发块 0（含作废）。生成筛查未过，见筛查原始分项

[实现](../work/innovation-research/experiments/innovation2-batch04/I18/algorithm.py) · [配置](../work/innovation-research/experiments/innovation2-batch04/I18/config.json) · [启动](../work/innovation-research/experiments/innovation2-batch04/I18/run.py) · [测试](../work/innovation-research/experiments/innovation2-batch04/I18/test.py) · [实测记录](../work/innovation-research/experiments/innovation2-batch04/I18/record.json) · [方法及来源](../work/innovation-research/experiments/innovation2-batch04/I18/README.md)。符号 Method, Method.__init__, Method.forward。参考 本批来源标记 B。训练步数 24。


#### Batch04-I19 · 训练态近邻投票 Nearest-State Vote

训练索引 128 个真实隐态并查五邻居。逐实例投票区别原型残差。近邻身份偏差

STOP / 初筛停止。开发块 0（含作废）。生成筛查未过，见筛查原始分项

[实现](../work/innovation-research/experiments/innovation2-batch04/I19/algorithm.py) · [配置](../work/innovation-research/experiments/innovation2-batch04/I19/config.json) · [启动](../work/innovation-research/experiments/innovation2-batch04/I19/run.py) · [测试](../work/innovation-research/experiments/innovation2-batch04/I19/test.py) · [实测记录](../work/innovation-research/experiments/innovation2-batch04/I19/record.json) · [方法及来源](../work/innovation-research/experiments/innovation2-batch04/I19/README.md)。符号 Method, Method.__init__, Method.prepare, Method.forward。参考 本批来源标记 B。训练步数 24。


#### Batch04-I20 · 周期平移轴对词表 Axis-Pair Codebook

每个周期词映射三个相邻轴对码。轴对交互不改损失或图。低阶编码不够

STOP / 初筛停止。开发块 0（含作废）。生成筛查未过，见筛查原始分项

[实现](../work/innovation-research/experiments/innovation2-batch04/I20/algorithm.py) · [配置](../work/innovation-research/experiments/innovation2-batch04/I20/config.json) · [启动](../work/innovation-research/experiments/innovation2-batch04/I20/run.py) · [测试](../work/innovation-research/experiments/innovation2-batch04/I20/test.py) · [实测记录](../work/innovation-research/experiments/innovation2-batch04/I20/record.json) · [方法及来源](../work/innovation-research/experiments/innovation2-batch04/I20/README.md)。符号 Method, Method.__init__, Method.forward。参考 本批来源标记 B。训练步数 24。


#### Batch05-I01 · 跨头双投影 Talking-Heads Readout

将单步状态分为 8 个 64 维切片，在 4 个头的 softmax 前后混合。区别于 B04 差分头，学习两个跨头投影，沿切片而非时间计算。切片不对应真实原子，未必可迁移

生成初筛 STOP / 初筛停止。开发块 0（含作废）。验证 NLL 0.42673 高于冻结 0.42278，未测 B3 产出。

[实现](../work/innovation-research/experiments/innovation2-batch05/I01/algorithm.py) · [配置](../work/innovation-research/experiments/innovation2-batch05/I01/config.json) · [启动](../work/innovation-research/experiments/innovation2-batch05/I01/run.py) · [测试](../work/innovation-research/experiments/innovation2-batch05/I01/test.py) · [实测记录](../work/innovation-research/experiments/innovation2-batch05/I01/record.json) · [方法及来源](../work/innovation-research/experiments/innovation2-batch05/I01/README.md)。符号 Method, Method.__init__, Method.forward。参考 https://arxiv.org/pdf/2003.02436。训练步数 24。


#### Batch05-I02 · 双轴读出 Axial Readout

将状态排为 4×4×32，沿两轴依次注意力并做残差。B02 Sinkhorn 使用双随机归一化，这里串联两次轴向通信。人为网格可能无物理意义

生成初筛 STOP / 初筛停止。开发块 0（含作废）。验证 NLL 0.42667 高于冻结 0.42278，未测 B3 产出。

[实现](../work/innovation-research/experiments/innovation2-batch05/I02/algorithm.py) · [配置](../work/innovation-research/experiments/innovation2-batch05/I02/config.json) · [启动](../work/innovation-research/experiments/innovation2-batch05/I02/run.py) · [测试](../work/innovation-research/experiments/innovation2-batch05/I02/test.py) · [实测记录](../work/innovation-research/experiments/innovation2-batch05/I02/record.json) · [方法及来源](../work/innovation-research/experiments/innovation2-batch05/I02/README.md)。符号 Method, Method.__init__, Method.forward。参考 https://arxiv.org/pdf/1912.12180。训练步数 24。


#### Batch05-I03 · 加乘门控 Arithmetic Readout

对 32 维投影并置加法与对数乘法，门控后送回状态。B01 双线性没有对数域运算，现用截断的连续加乘门。数值截断抹平罕见状态

生成初筛 STOP / 初筛停止。开发块 0（含作废）。验证 NLL 0.42675 高于冻结 0.42278，未测 B3 产出。

[实现](../work/innovation-research/experiments/innovation2-batch05/I03/algorithm.py) · [配置](../work/innovation-research/experiments/innovation2-batch05/I03/config.json) · [启动](../work/innovation-research/experiments/innovation2-batch05/I03/run.py) · [测试](../work/innovation-research/experiments/innovation2-batch05/I03/test.py) · [实测记录](../work/innovation-research/experiments/innovation2-batch05/I03/record.json) · [方法及来源](../work/innovation-research/experiments/innovation2-batch05/I03/README.md)。符号 Method, Method.__init__, Method.forward。参考 https://arxiv.org/pdf/1808.00508。训练步数 24。


#### Batch05-I04 · 收缩平衡层 Contractive Refinement

对列绝对和做上界约束，共享参数展开十次。不同于 B03 联想寻址。借用固定点思想，显式反传，无隐式求根。多重小算子增加时延

生成初筛 STOP / 初筛停止。开发块 0（含作废）。验证 NLL 0.42710 高于冻结 0.42278，未测 B3 产出。

[实现](../work/innovation-research/experiments/innovation2-batch05/I04/algorithm.py) · [配置](../work/innovation-research/experiments/innovation2-batch05/I04/config.json) · [启动](../work/innovation-research/experiments/innovation2-batch05/I04/run.py) · [测试](../work/innovation-research/experiments/innovation2-batch05/I04/test.py) · [实测记录](../work/innovation-research/experiments/innovation2-batch05/I04/record.json) · [方法及来源](../work/innovation-research/experiments/innovation2-batch05/I04/README.md)。符号 Method, Method.__init__, Method.fixed, Method.forward。参考 https://arxiv.org/pdf/1909.01377。训练步数 24。


#### Batch05-I05 · 置换块矩阵 Monarch Channel Mixer

16 个 32 维块后对每一列使用不同的 16 维混合。B03 Kronecker 在组间共享因子，此处随组及列改变，仅迁移通道因子。小矩阵访存开销可抵消节省

生成初筛 STOP / 初筛停止。开发块 0（含作废）。验证 NLL 0.42683 高于冻结 0.42278，未测 B3 产出。

[实现](../work/innovation-research/experiments/innovation2-batch05/I05/algorithm.py) · [配置](../work/innovation-research/experiments/innovation2-batch05/I05/config.json) · [启动](../work/innovation-research/experiments/innovation2-batch05/I05/run.py) · [测试](../work/innovation-research/experiments/innovation2-batch05/I05/test.py) · [实测记录](../work/innovation-research/experiments/innovation2-batch05/I05/record.json) · [方法及来源](../work/innovation-research/experiments/innovation2-batch05/I05/README.md)。符号 Method, Method.__init__, Method.forward。参考 https://arxiv.org/pdf/2310.12109。训练步数 24。


#### Batch05-I06 · 语法角色梯度投影 Role PCGrad

在共享读出参数空间计算三类梯度，按固定环序去除负投影。B04 是词类概率矩，这里直接改变反传方向，含终止位所属相位。冲突可能本来就有用

生成初筛 STOP / 初筛停止。开发块 0（含作废）。验证 NLL 0.42656 高于冻结 0.42278，未测 B3 产出。

[实现](../work/innovation-research/experiments/innovation2-batch05/I06/algorithm.py) · [配置](../work/innovation-research/experiments/innovation2-batch05/I06/config.json) · [启动](../work/innovation-research/experiments/innovation2-batch05/I06/run.py) · [测试](../work/innovation-research/experiments/innovation2-batch05/I06/test.py) · [实测记录](../work/innovation-research/experiments/innovation2-batch05/I06/record.json) · [方法及来源](../work/innovation-research/experiments/innovation2-batch05/I06/README.md)。符号 Method, Method.loss。参考 https://arxiv.org/pdf/2001.06782。训练步数 24。


#### Batch05-I07 · 双扰动一致性 Dual-Pass R-Drop

对同一状态独立丢弃两次，最小化对称 KL 和平均交叉熵。B01 恢复隐态，本项约束输出分布；仅训练读出。增加训练成本，分布偏平

生成初筛 STOP / 初筛停止。开发块 0（含作废）。验证 NLL 0.42646 高于冻结 0.42278，未测 B3 产出。

[实现](../work/innovation-research/experiments/innovation2-batch05/I07/algorithm.py) · [配置](../work/innovation-research/experiments/innovation2-batch05/I07/config.json) · [启动](../work/innovation-research/experiments/innovation2-batch05/I07/run.py) · [测试](../work/innovation-research/experiments/innovation2-batch05/I07/test.py) · [实测记录](../work/innovation-research/experiments/innovation2-batch05/I07/record.json) · [方法及来源](../work/innovation-research/experiments/innovation2-batch05/I07/README.md)。符号 Method, Method.forward, Method.loss。参考 https://arxiv.org/pdf/2106.14448。训练步数 24。


#### Batch05-I08 · 符号动量更新 Sign Momentum

用独立快慢动量权重计算参数步长符号并衰减参数。替代自适应二阶更新，属于优化器迁移对照，无新网络。同一学习率可能不适合符号步长

生成初筛 STOP / 初筛停止。开发块 0（含作废）。验证 NLL 0.43425 高于冻结 0.42278，未测 B3 产出。

[实现](../work/innovation-research/experiments/innovation2-batch05/I08/algorithm.py) · [配置](../work/innovation-research/experiments/innovation2-batch05/I08/config.json) · [启动](../work/innovation-research/experiments/innovation2-batch05/I08/run.py) · [测试](../work/innovation-research/experiments/innovation2-batch05/I08/test.py) · [实测记录](../work/innovation-research/experiments/innovation2-batch05/I08/record.json) · [方法及来源](../work/innovation-research/experiments/innovation2-batch05/I08/README.md)。符号 Lion, Lion.__init__, Lion.step, Method, Method.optimizer。参考 https://arxiv.org/pdf/2302.06675。训练步数 24。


#### Batch05-I09 · 停止梯度双视图 Stop-Gradient Siamese Head

两个遮蔽视图经共享投影和单侧预测对齐。B01 同角色对比包含负例，本项无负例且使用停止梯度，部署移除预测器。视图过于相似，可能忽略真实结构

生成初筛 STOP / 初筛停止。开发块 0（含作废）。验证 NLL 0.42682 高于冻结 0.42278，未测 B3 产出。

[实现](../work/innovation-research/experiments/innovation2-batch05/I09/algorithm.py) · [配置](../work/innovation-research/experiments/innovation2-batch05/I09/config.json) · [启动](../work/innovation-research/experiments/innovation2-batch05/I09/run.py) · [测试](../work/innovation-research/experiments/innovation2-batch05/I09/test.py) · [实测记录](../work/innovation-research/experiments/innovation2-batch05/I09/record.json) · [方法及来源](../work/innovation-research/experiments/innovation2-batch05/I09/README.md)。符号 Method, Method.__init__, Method.forward, Method.loss。参考 https://arxiv.org/pdf/2011.10566。训练步数 24。


#### Batch05-I10 · 替换词鉴别 Replaced-Token Auxiliary

训练时用当前分布替换教师目标，检测替换结果是否真实改变。不用编辑已生成候选，不送入未来 Token，不加第二个在线模型。辅助任务可能学习频率偏差

生成初筛 STOP / 初筛停止。开发块 0（含作废）。验证 NLL 0.42676 高于冻结 0.42278，未测 B3 产出。

[实现](../work/innovation-research/experiments/innovation2-batch05/I10/algorithm.py) · [配置](../work/innovation-research/experiments/innovation2-batch05/I10/config.json) · [启动](../work/innovation-research/experiments/innovation2-batch05/I10/run.py) · [测试](../work/innovation-research/experiments/innovation2-batch05/I10/test.py) · [实测记录](../work/innovation-research/experiments/innovation2-batch05/I10/record.json) · [方法及来源](../work/innovation-research/experiments/innovation2-batch05/I10/README.md)。符号 Method, Method.__init__, Method.forward, Method.loss。参考 https://arxiv.org/pdf/2003.10555。训练步数 24。


#### Batch05-I11 · 按需捕获与状态恢复 Transactional Bucket Capture

首桶预捕获，首次跨桶保存设备状态及预热会触及的 KV 行，捕获后原址恢复。参考论文持久化模板；本地为按需捕获。与 B04-I11 进程依赖裁剪、B04-I12 掩码表无关。长尾序列会触发所有桶

开发 STOP / 开发停止。开发块 4（含作废），六候选 → 该方法 63 → 63，速度差 -0.613%。完整吞吐相对同底座 -0.61%，低于 5%。

[实现](../work/innovation-research/experiments/innovation2-batch05/I11/algorithm.py) · [配置](../work/innovation-research/experiments/innovation2-batch05/I11/config.json) · [启动](../work/innovation-research/experiments/innovation2-batch05/I11/run.py) · [测试](../work/innovation-research/experiments/innovation2-batch05/I11/test.py) · [实测记录](../work/innovation-research/experiments/innovation2-batch05/I11/record.json) · [方法及来源](../work/innovation-research/experiments/innovation2-batch05/I11/README.md)。符号 Demand, Demand.__init__, Demand.__missing__, install, unit。参考 https://arxiv.org/pdf/2604.06664。训练步数 0。


#### Batch05-I12 · 跨层缓存地址公共式提升 Cross-Layer KV Address Hoist

在不可变索引作用域内提取公共整数表达式，使掩码与所有层读写共享。参考等价重写思想，不构造等价图，与 B01 联合散写不同，K/V 写操作保留。小整数核可能被其他阶段掩盖

开发 STOP / 开发停止。开发块 4（含作废），六候选 → 该方法 63 → 63，速度差 0.377%。完整吞吐相对同底座 +0.38%，低于 5%。

[实现](../work/innovation-research/experiments/innovation2-batch05/I12/algorithm.py) · [配置](../work/innovation-research/experiments/innovation2-batch05/I12/config.json) · [启动](../work/innovation-research/experiments/innovation2-batch05/I12/run.py) · [测试](../work/innovation-research/experiments/innovation2-batch05/I12/test.py) · [实测记录](../work/innovation-research/experiments/innovation2-batch05/I12/record.json) · [方法及来源](../work/innovation-research/experiments/innovation2-batch05/I12/README.md)。符号 lift, install, unit。参考 https://arxiv.org/pdf/2101.01332。训练步数 0。


#### Batch05-I13 · 潜分支最大后验分配 Latent Expert Decoder

三个专家共享底座，训练内搜索目标词最优专家并加边际损失，在线精确边际化。有别于手工改采样权重，无额外生成分支，加入硬分配辅助项。专家可能坍缩

生成初筛 STOP / 初筛停止。开发块 0（含作废）。验证 NLL 0.42749 高于冻结 0.42278，未测 B3 产出。

[实现](../work/innovation-research/experiments/innovation2-batch05/I13/algorithm.py) · [配置](../work/innovation-research/experiments/innovation2-batch05/I13/config.json) · [启动](../work/innovation-research/experiments/innovation2-batch05/I13/run.py) · [测试](../work/innovation-research/experiments/innovation2-batch05/I13/test.py) · [实测记录](../work/innovation-research/experiments/innovation2-batch05/I13/record.json) · [方法及来源](../work/innovation-research/experiments/innovation2-batch05/I13/README.md)。符号 Method, Method.__init__, Method.forward, Method.loss。参考 https://arxiv.org/pdf/1711.03953。训练步数 24。


#### Batch05-I14 · 最短加权码树解码 Huffman Mass Decoder

仅用拟合集频率贪心合并最小两节点；修正子树概率比并沿路径还原全词表。B02 词表树仅剪更新，本项改变分支概率并解码所有叶，仍执行原 C2 掩码。频率相近不代表结构相近

生成初筛 STOP / 初筛停止。开发块 0（含作废）。验证 NLL 0.42683 高于冻结 0.42278，未测 B3 产出。

[实现](../work/innovation-research/experiments/innovation2-batch05/I14/algorithm.py) · [配置](../work/innovation-research/experiments/innovation2-batch05/I14/config.json) · [启动](../work/innovation-research/experiments/innovation2-batch05/I14/run.py) · [测试](../work/innovation-research/experiments/innovation2-batch05/I14/test.py) · [实测记录](../work/innovation-research/experiments/innovation2-batch05/I14/record.json) · [方法及来源](../work/innovation-research/experiments/innovation2-batch05/I14/README.md)。符号 Method, Method.__init__, Method.prepare, Method.forward。参考 https://arxiv.org/pdf/1310.4546。训练步数 24。


#### Batch05-I15 · 多实例前缀危险率 Noisy-OR Prefix Risk

将出现词视为危险事件，学习并联失败概率。无需后缀，与 B02 证据头不同，直接组合生存概率。词相关会重复计数

预测初筛 STOP / 初筛停止。开发块 0（含作废）。校准 Brier 高于常数。盲集结果仅展示。

[实现](../work/innovation-research/experiments/innovation2-batch05/I15/algorithm.py) · [配置](../work/innovation-research/experiments/innovation2-batch05/I15/config.json) · [启动](../work/innovation-research/experiments/innovation2-batch05/I15/run.py) · [测试](../work/innovation-research/experiments/innovation2-batch05/I15/test.py) · [实测记录](../work/innovation-research/experiments/innovation2-batch05/I15/record.json) · [方法及来源](../work/innovation-research/experiments/innovation2-batch05/I15/README.md)。符号 Classifier, Classifier.__init__, Classifier.forward。参考 https://arxiv.org/pdf/1804.01146。训练步数 24。


#### Batch05-I16 · 逐词形状函数 Neural Additive Risk

逐特征用独立 6 通道非线性后减去零点，汇总为风险。B03 卷积共享权重学习邻域，本项独立单变量函数。不能表示联合结构

预测初筛 STOP / 初筛停止。开发块 0（含作废）。校准 Brier 高于常数。盲集结果仅展示。

[实现](../work/innovation-research/experiments/innovation2-batch05/I16/algorithm.py) · [配置](../work/innovation-research/experiments/innovation2-batch05/I16/config.json) · [启动](../work/innovation-research/experiments/innovation2-batch05/I16/run.py) · [测试](../work/innovation-research/experiments/innovation2-batch05/I16/test.py) · [实测记录](../work/innovation-research/experiments/innovation2-batch05/I16/record.json) · [方法及来源](../work/innovation-research/experiments/innovation2-batch05/I16/README.md)。符号 Classifier, Classifier.__init__, Classifier.forward。参考 https://arxiv.org/pdf/2004.13912。训练步数 24。


#### Batch05-I17 · 缺席词证据 Bernoulli Absence Critic

按训练类别估计平滑的出现和缺席概率，学习似然比温度与偏置。B04 收缩密度基于连续二阶统计，本项二元生成模型显式处理缺席。独立性不成立时失准

预测初筛 STOP / 初筛停止。开发块 0（含作废）。校准 Brier 高于常数。盲集结果仅展示。

[实现](../work/innovation-research/experiments/innovation2-batch05/I17/algorithm.py) · [配置](../work/innovation-research/experiments/innovation2-batch05/I17/config.json) · [启动](../work/innovation-research/experiments/innovation2-batch05/I17/run.py) · [测试](../work/innovation-research/experiments/innovation2-batch05/I17/test.py) · [实测记录](../work/innovation-research/experiments/innovation2-batch05/I17/record.json) · [方法及来源](../work/innovation-research/experiments/innovation2-batch05/I17/README.md)。符号 Classifier, Classifier.__init__, Classifier.setup, Classifier.forward。参考 https://cdn.aaai.org/Workshops/1998/WS-98-05/WS98-05-007.pdf。训练步数 24。


#### Batch05-I18 · 乘积键专家检索 Product-Key Experts

两个 12 键表联合索引 144 个单神经元专家，保留 8 个响应。B04 近邻读训练样本，此处学习组合键和值。小规模稠密算后门控。不能推断大规模稀疏加速

生成初筛 STOP / 初筛停止。开发块 0（含作废）。验证 NLL 0.42670 高于冻结 0.42278，未测 B3 产出。

[实现](../work/innovation-research/experiments/innovation2-batch05/I18/algorithm.py) · [配置](../work/innovation-research/experiments/innovation2-batch05/I18/config.json) · [启动](../work/innovation-research/experiments/innovation2-batch05/I18/run.py) · [测试](../work/innovation-research/experiments/innovation2-batch05/I18/test.py) · [实测记录](../work/innovation-research/experiments/innovation2-batch05/I18/record.json) · [方法及来源](../work/innovation-research/experiments/innovation2-batch05/I18/README.md)。符号 Method, Method.__init__, Method.forward。参考 https://arxiv.org/pdf/2407.04153。训练步数 24。


#### Batch05-I19 · 三值残差编码 Ternary Residual

两个投影按均值绝对值做三值投影，以直通梯度训练。B03 搜索量化码本，此处在训练中量化新增投影，无专用整型核。FP32 模拟不意味着加速

生成初筛 STOP / 初筛停止。开发块 0（含作废）。验证 NLL 0.42681 高于冻结 0.42278，未测 B3 产出。

[实现](../work/innovation-research/experiments/innovation2-batch05/I19/algorithm.py) · [配置](../work/innovation-research/experiments/innovation2-batch05/I19/config.json) · [启动](../work/innovation-research/experiments/innovation2-batch05/I19/run.py) · [测试](../work/innovation-research/experiments/innovation2-batch05/I19/test.py) · [实测记录](../work/innovation-research/experiments/innovation2-batch05/I19/record.json) · [方法及来源](../work/innovation-research/experiments/innovation2-batch05/I19/README.md)。符号 Method, Method.__init__, Method.code, Method.forward。参考 https://arxiv.org/pdf/2402.17764。训练步数 24。


#### Batch05-I20 · 词面子串共享 Subword Logit Tying

带边界二三元组词典，归一计数矩阵映射词表残差。B04 轴对只处理平移词，本项按词面共享所有输出词，不改分词。相同字符并不保证相同语义

生成初筛 STOP / 初筛停止。开发块 0（含作废）。验证 NLL 0.42701 高于冻结 0.42278，未测 B3 产出。

[实现](../work/innovation-research/experiments/innovation2-batch05/I20/algorithm.py) · [配置](../work/innovation-research/experiments/innovation2-batch05/I20/config.json) · [启动](../work/innovation-research/experiments/innovation2-batch05/I20/run.py) · [测试](../work/innovation-research/experiments/innovation2-batch05/I20/test.py) · [实测记录](../work/innovation-research/experiments/innovation2-batch05/I20/record.json) · [方法及来源](../work/innovation-research/experiments/innovation2-batch05/I20/README.md)。符号 Method, Method.__init__, Method.forward。参考 https://arxiv.org/pdf/1607.04606。训练步数 24。


#### Batch06-I01 · 深度注意力 Depth Attention

第六层以分支专用向量对前五层归一化状态打分，按深度 softmax 读取原状态。借用深度检索，不累加注意力分数。浅层信号可能干扰深层

SCREEN_STOP / 初筛停止。开发块 0（含作废）。初筛未通过，详见双带记录

[实现](../work/innovation-research/experiments/innovation2-batch06/I01/algorithm.py) · [配置](../work/innovation-research/experiments/innovation2-batch06/I01/config.json) · [启动](../work/innovation-research/experiments/innovation2-batch06/I01/run.py) · [测试](../work/innovation-research/experiments/innovation2-batch06/I01/test.py) · [实测记录](../work/innovation-research/experiments/innovation2-batch06/I01/record.json) · [方法及来源](../work/innovation-research/experiments/innovation2-batch06/I01/README.md)。符号 Method, Method.__init__, Method.post。参考 https://arxiv.org/pdf/2603.15031。训练步数 24。


#### Batch06-I02 · 守恒双流传输 Conservative Two-Stream

第三至五层在主流和辅助流间按二阶双随机矩阵搬运状态差，另学残差写入。只保留双流闭式约束，未使用完整 mHC。与通道双随机注意力作用轴不同

SCREEN_STOP / 初筛停止。开发块 0（含作废）。初筛未通过，详见双带记录

[实现](../work/innovation-research/experiments/innovation2-batch06/I02/algorithm.py) · [配置](../work/innovation-research/experiments/innovation2-batch06/I02/config.json) · [启动](../work/innovation-research/experiments/innovation2-batch06/I02/run.py) · [测试](../work/innovation-research/experiments/innovation2-batch06/I02/test.py) · [实测记录](../work/innovation-research/experiments/innovation2-batch06/I02/record.json) · [方法及来源](../work/innovation-research/experiments/innovation2-batch06/I02/README.md)。符号 Method, Method.__init__, Method.post。参考 https://arxiv.org/pdf/2512.24880。训练步数 24。


#### Batch06-I03 · 首层值残差 First-Value Skip

第 4、6 层逐通道插值本层和首层 V。改写值而非改输出词。早期位置信息可能过强

SCREEN_STOP / 初筛停止。开发块 0（含作废）。初筛未通过，详见双带记录

[实现](../work/innovation-research/experiments/innovation2-batch06/I03/algorithm.py) · [配置](../work/innovation-research/experiments/innovation2-batch06/I03/config.json) · [启动](../work/innovation-research/experiments/innovation2-batch06/I03/run.py) · [测试](../work/innovation-research/experiments/innovation2-batch06/I03/test.py) · [实测记录](../work/innovation-research/experiments/innovation2-batch06/I03/record.json) · [方法及来源](../work/innovation-research/experiments/innovation2-batch06/I03/README.md)。符号 Method, Method.__init__, Method.pre。参考 https://arxiv.org/pdf/2410.17897。训练步数 24。


#### Batch06-I04 · 跨层键值重读 Shallow KV Retrieval

第六层查询第三层缓存，用头级门融合两次注意力结果。保留原缓存与主通路，未主张压缩显存。多一次注意力

SCREEN_STOP / 初筛停止。开发块 0（含作废）。初筛未通过，详见双带记录

[实现](../work/innovation-research/experiments/innovation2-batch06/I04/algorithm.py) · [配置](../work/innovation-research/experiments/innovation2-batch06/I04/config.json) · [启动](../work/innovation-research/experiments/innovation2-batch06/I04/run.py) · [测试](../work/innovation-research/experiments/innovation2-batch06/I04/test.py) · [实测记录](../work/innovation-research/experiments/innovation2-batch06/I04/record.json) · [方法及来源](../work/innovation-research/experiments/innovation2-batch06/I04/README.md)。符号 Method, Method.__init__, Method.mid。参考 https://arxiv.org/pdf/2405.12981。训练步数 24。


#### Batch06-I05 · 条件分支交叉缝合 Cross-Stitch

第四层属性和晶系状态按每通道可学习 2×2 矩阵交叉混合，从单位矩阵起步。第 5 至 8 层共同处理交互结果。条件可能互相稀释

DEV_STOP / 开发停止。开发块 4（含作废），六候选 → 该方法 80 → 80，速度差 0.722%。未通过 quantity,quality,rate

[实现](../work/innovation-research/experiments/innovation2-batch06/I05/algorithm.py) · [配置](../work/innovation-research/experiments/innovation2-batch06/I05/config.json) · [启动](../work/innovation-research/experiments/innovation2-batch06/I05/run.py) · [测试](../work/innovation-research/experiments/innovation2-batch06/I05/test.py) · [实测记录](../work/innovation-research/experiments/innovation2-batch06/I05/record.json) · [方法及来源](../work/innovation-research/experiments/innovation2-batch06/I05/README.md)。符号 Method, Method.__init__, Method.post。参考 https://arxiv.org/pdf/1604.03539。训练步数 24。


#### Batch06-I06 · 双向条件调制 Reciprocal FiLM

第五层的另一分支产生本分支逐词缩放和偏移，双向同时更新。依赖输入内容的非线性仿射调制，弱条件可能导致偏置

SCREEN_STOP / 初筛停止。开发块 0（含作废）。初筛未通过，详见双带记录

[实现](../work/innovation-research/experiments/innovation2-batch06/I06/algorithm.py) · [配置](../work/innovation-research/experiments/innovation2-batch06/I06/config.json) · [启动](../work/innovation-research/experiments/innovation2-batch06/I06/run.py) · [测试](../work/innovation-research/experiments/innovation2-batch06/I06/test.py) · [实测记录](../work/innovation-research/experiments/innovation2-batch06/I06/record.json) · [方法及来源](../work/innovation-research/experiments/innovation2-batch06/I06/README.md)。符号 Method, Method.__init__, Method.post。参考 https://arxiv.org/pdf/1709.07871。训练步数 24。


#### Batch06-I07 · 查询键长度校正 QK-Norm Bridge

第四层逐头混合原向量及学习尺度的单位查询和键。在点积前柔性校正长度，未屏蔽任何合法词。可能损失置信信息

SCREEN_STOP / 初筛停止。开发块 0（含作废）。初筛未通过，详见双带记录

[实现](../work/innovation-research/experiments/innovation2-batch06/I07/algorithm.py) · [配置](../work/innovation-research/experiments/innovation2-batch06/I07/config.json) · [启动](../work/innovation-research/experiments/innovation2-batch06/I07/run.py) · [测试](../work/innovation-research/experiments/innovation2-batch06/I07/test.py) · [实测记录](../work/innovation-research/experiments/innovation2-batch06/I07/record.json) · [方法及来源](../work/innovation-research/experiments/innovation2-batch06/I07/README.md)。符号 Method, Method.__init__, Method.pre。参考 https://arxiv.org/pdf/2010.04245。训练步数 24。


#### Batch06-I08 · 并行虚拟前缀 Parallel Prefix Bank

第四层查询额外 6 个连续记忆向量，与原注意力分开归一后相加。无文本词和新提议，不挤占词位。额外参数可能过拟合

SCREEN_STOP / 初筛停止。开发块 0（含作废）。初筛未通过，详见双带记录

[实现](../work/innovation-research/experiments/innovation2-batch06/I08/algorithm.py) · [配置](../work/innovation-research/experiments/innovation2-batch06/I08/config.json) · [启动](../work/innovation-research/experiments/innovation2-batch06/I08/run.py) · [测试](../work/innovation-research/experiments/innovation2-batch06/I08/test.py) · [实测记录](../work/innovation-research/experiments/innovation2-batch06/I08/record.json) · [方法及来源](../work/innovation-research/experiments/innovation2-batch06/I08/README.md)。符号 Method, Method.__init__, Method.mid。参考 https://arxiv.org/pdf/2101.00190。训练步数 24。


#### Batch06-I09 · 内部激活重标定 IA3 Scaling

第五层分别调节键、值及前馈扩张通道的幅值。同时进入 KV 和 MLP。通用高效适配对照

DIAGNOSTIC_ONLY / 仅诊断。开发块 4（含作废），六候选 → 该方法 80 → 79，速度差 -1.311%。仅诊断，不允许晋级

[实现](../work/innovation-research/experiments/innovation2-batch06/I09/algorithm.py) · [配置](../work/innovation-research/experiments/innovation2-batch06/I09/config.json) · [启动](../work/innovation-research/experiments/innovation2-batch06/I09/run.py) · [测试](../work/innovation-research/experiments/innovation2-batch06/I09/test.py) · [实测记录](../work/innovation-research/experiments/innovation2-batch06/I09/record.json) · [方法及来源](../work/innovation-research/experiments/innovation2-batch06/I09/README.md)。符号 Method, Method.__init__, Method.pre, Method.ff。参考 https://arxiv.org/pdf/2205.05638。训练步数 24。


#### Batch06-I10 · 前馈组压缩激励 Grouped SE

第四层前馈激活按 32 组计算幅度均值，小网络根据当前输入重新激励各组。不用未来词。组均值可能抹去稀疏激活

SCREEN_STOP / 初筛停止。开发块 0（含作废）。初筛未通过，详见双带记录

[实现](../work/innovation-research/experiments/innovation2-batch06/I10/algorithm.py) · [配置](../work/innovation-research/experiments/innovation2-batch06/I10/config.json) · [启动](../work/innovation-research/experiments/innovation2-batch06/I10/run.py) · [测试](../work/innovation-research/experiments/innovation2-batch06/I10/test.py) · [实测记录](../work/innovation-research/experiments/innovation2-batch06/I10/record.json) · [方法及来源](../work/innovation-research/experiments/innovation2-batch06/I10/README.md)。符号 Method, Method.__init__, Method.ff。参考 https://arxiv.org/pdf/1709.01507。训练步数 24。


#### Batch06-I11 · 历史值时移 Temporal Shift

第五层查询与上一时间步第四层值之间逐通道插值。借用时间混合，不替换整体注意力。跨层坐标系可能不对齐

DIAGNOSTIC_ONLY / 仅诊断。开发块 4（含作废），六候选 → 该方法 80 → 79，速度差 -0.002%。仅诊断，不允许晋级

[实现](../work/innovation-research/experiments/innovation2-batch06/I11/algorithm.py) · [配置](../work/innovation-research/experiments/innovation2-batch06/I11/config.json) · [启动](../work/innovation-research/experiments/innovation2-batch06/I11/run.py) · [测试](../work/innovation-research/experiments/innovation2-batch06/I11/test.py) · [实测记录](../work/innovation-research/experiments/innovation2-batch06/I11/record.json) · [方法及来源](../work/innovation-research/experiments/innovation2-batch06/I11/README.md)。符号 Method, Method.__init__, Method.pre。参考 https://arxiv.org/pdf/2305.13048。训练步数 24。


#### Batch06-I12 · 动态边窗卷积 Dynamic Edge Window

第四层按当前状态为每头预测 4 个非负权重，聚合最近四个值。因果核覆盖一个三元组及相邻词。短窗边界可能错位

SCREEN_STOP / 初筛停止。开发块 0（含作废）。初筛未通过，详见双带记录

[实现](../work/innovation-research/experiments/innovation2-batch06/I12/algorithm.py) · [配置](../work/innovation-research/experiments/innovation2-batch06/I12/config.json) · [启动](../work/innovation-research/experiments/innovation2-batch06/I12/run.py) · [测试](../work/innovation-research/experiments/innovation2-batch06/I12/test.py) · [实测记录](../work/innovation-research/experiments/innovation2-batch06/I12/record.json) · [方法及来源](../work/innovation-research/experiments/innovation2-batch06/I12/README.md)。符号 Method, Method.__init__, Method.mid。参考 https://arxiv.org/pdf/1901.10430。训练步数 24。


#### Batch06-I13 · 正特征核路径 Positive-Kernel Path

第五层用 ELU+1 映射查询与键，归一化正特征点积后聚合历史值。显式计算因果矩阵以核对算法，不声称线性推理复杂度

SCREEN_STOP / 初筛停止。开发块 0（含作废）。初筛未通过，详见双带记录

[实现](../work/innovation-research/experiments/innovation2-batch06/I13/algorithm.py) · [配置](../work/innovation-research/experiments/innovation2-batch06/I13/config.json) · [启动](../work/innovation-research/experiments/innovation2-batch06/I13/run.py) · [测试](../work/innovation-research/experiments/innovation2-batch06/I13/test.py) · [实测记录](../work/innovation-research/experiments/innovation2-batch06/I13/record.json) · [方法及来源](../work/innovation-research/experiments/innovation2-batch06/I13/README.md)。符号 Method, Method.__init__, Method.mid。参考 https://arxiv.org/pdf/2006.16236。训练步数 24。


#### Batch06-I14 · 多尺度指数记忆 Multi-Pole History

第五层按每头可学习衰减生成历史值的因果指数均值，当前查询控制读取强度。未替换缓存。对长程稀有事件可能过度遗忘

SCREEN_STOP / 初筛停止。开发块 0（含作废）。初筛未通过，详见双带记录

[实现](../work/innovation-research/experiments/innovation2-batch06/I14/algorithm.py) · [配置](../work/innovation-research/experiments/innovation2-batch06/I14/config.json) · [启动](../work/innovation-research/experiments/innovation2-batch06/I14/run.py) · [测试](../work/innovation-research/experiments/innovation2-batch06/I14/test.py) · [实测记录](../work/innovation-research/experiments/innovation2-batch06/I14/record.json) · [方法及来源](../work/innovation-research/experiments/innovation2-batch06/I14/README.md)。符号 Method, Method.__init__, Method.mid。参考 https://arxiv.org/pdf/2209.10655。训练步数 24。


#### Batch06-I15 · 前驱寻址后继取值 Induction Retrieval

第五层查询与第四层历史键比较，将检索权重右移一位读取后继值。按隐态相似寻找可用后继，不重排候选。可能强化重复

SCREEN_STOP / 初筛停止。开发块 0（含作废）。初筛未通过，详见双带记录

[实现](../work/innovation-research/experiments/innovation2-batch06/I15/algorithm.py) · [配置](../work/innovation-research/experiments/innovation2-batch06/I15/config.json) · [启动](../work/innovation-research/experiments/innovation2-batch06/I15/run.py) · [测试](../work/innovation-research/experiments/innovation2-batch06/I15/test.py) · [实测记录](../work/innovation-research/experiments/innovation2-batch06/I15/record.json) · [方法及来源](../work/innovation-research/experiments/innovation2-batch06/I15/README.md)。符号 Method, Method.__init__, Method.mid。参考 https://transformer-circuits.pub/2022/in-context-learning-and-induction-heads/index.html。训练步数 24。


#### Batch06-I16 · 周期平移前缀矩 Translation Moments

第四层累积三轴净平移和绝对平移，以已完成边数的平方根归一并投影回残差。受集合聚合启发，自行定义有符号特征，受边定向影响

SCREEN_STOP / 初筛停止。开发块 0（含作废）。初筛未通过，详见双带记录

[实现](../work/innovation-research/experiments/innovation2-batch06/I16/algorithm.py) · [配置](../work/innovation-research/experiments/innovation2-batch06/I16/config.json) · [启动](../work/innovation-research/experiments/innovation2-batch06/I16/run.py) · [测试](../work/innovation-research/experiments/innovation2-batch06/I16/test.py) · [实测记录](../work/innovation-research/experiments/innovation2-batch06/I16/record.json) · [方法及来源](../work/innovation-research/experiments/innovation2-batch06/I16/README.md)。符号 Method, Method.__init__, Method.post。参考 https://arxiv.org/pdf/1703.06114。训练步数 24。


#### Batch06-I17 · 同端点重访间隔 Endpoint Return Time

第四层只对已出现的同编号端点计算距上次出现的词步数，在 17 截断并嵌入。关系条件相对距离，不预测端点指针。未出现与极远共桶

SCREEN_STOP / 初筛停止。开发块 0（含作废）。初筛未通过，详见双带记录

[实现](../work/innovation-research/experiments/innovation2-batch06/I17/algorithm.py) · [配置](../work/innovation-research/experiments/innovation2-batch06/I17/config.json) · [启动](../work/innovation-research/experiments/innovation2-batch06/I17/run.py) · [测试](../work/innovation-research/experiments/innovation2-batch06/I17/test.py) · [实测记录](../work/innovation-research/experiments/innovation2-batch06/I17/record.json) · [方法及来源](../work/innovation-research/experiments/innovation2-batch06/I17/README.md)。符号 Method, Method.__init__, Method.post。参考 https://arxiv.org/pdf/1803.02155。训练步数 24。


#### Batch06-I18 · 前缀关联计数分布 Incidence Profile

第四层记录编号出现次数，聚合为已见、一次、两次、高次及最高频五维量，取 log1p 注入。只用已生成的编号，含未闭合的边，不用目标图。不同拓扑可有同分布

SCREEN_STOP / 初筛停止。开发块 0（含作废）。初筛未通过，详见双带记录

[实现](../work/innovation-research/experiments/innovation2-batch06/I18/algorithm.py) · [配置](../work/innovation-research/experiments/innovation2-batch06/I18/config.json) · [启动](../work/innovation-research/experiments/innovation2-batch06/I18/run.py) · [测试](../work/innovation-research/experiments/innovation2-batch06/I18/test.py) · [实测记录](../work/innovation-research/experiments/innovation2-batch06/I18/record.json) · [方法及来源](../work/innovation-research/experiments/innovation2-batch06/I18/README.md)。符号 Method, Method.__init__, Method.post。参考 https://arxiv.org/pdf/2106.05234。训练步数 24。


#### Batch06-I19 · 闭边三元绑定 Edge Binding

第四层仅在读到平移词时将前两端点值和三轴平移投影后逐维相乘，写入注意力输出。绑定已完成边，不修改任何候选。低秩交互可能丢信息

SCREEN_STOP / 初筛停止。开发块 0（含作废）。初筛未通过，详见双带记录

[实现](../work/innovation-research/experiments/innovation2-batch06/I19/algorithm.py) · [配置](../work/innovation-research/experiments/innovation2-batch06/I19/config.json) · [启动](../work/innovation-research/experiments/innovation2-batch06/I19/run.py) · [测试](../work/innovation-research/experiments/innovation2-batch06/I19/test.py) · [实测记录](../work/innovation-research/experiments/innovation2-batch06/I19/record.json) · [方法及来源](../work/innovation-research/experiments/innovation2-batch06/I19/README.md)。符号 Method, Method.__init__, Method.mid。参考 https://arxiv.org/pdf/1610.04325。训练步数 24。


#### Batch06-I20 · 端点定向消息 Incident Message Memory

第五层遇到端点时汇总此前已完成的入射边，以入出方向和差积累平移和计数，映射回隐藏状态。无需真实图或额外重构。按前缀聚合，非原论文的整图传播

DIAGNOSTIC_ONLY / 仅诊断。开发块 4（含作废），六候选 → 该方法 80 → 79，速度差 -3.464%。仅诊断，不允许晋级

[实现](../work/innovation-research/experiments/innovation2-batch06/I20/algorithm.py) · [配置](../work/innovation-research/experiments/innovation2-batch06/I20/config.json) · [启动](../work/innovation-research/experiments/innovation2-batch06/I20/run.py) · [测试](../work/innovation-research/experiments/innovation2-batch06/I20/test.py) · [实测记录](../work/innovation-research/experiments/innovation2-batch06/I20/record.json) · [方法及来源](../work/innovation-research/experiments/innovation2-batch06/I20/README.md)。符号 Method, Method.__init__, Method.post。参考 https://arxiv.org/pdf/1704.01212。训练步数 24。


#### Batch07-I01 · 主奇异子空间更新 Query PiSSA

第四层双塔查询权重各取前 8 个奇异方向，学习其分解因子并减去初始矩阵，使原始残差冻结。改变内部查询的主奇异方向，区别于词表行搜索。小样本可能扭曲强方向

NOT_SELECTED / 未入选开发。开发块 0（含作废）。合格但未进入方向名额

[实现](../work/innovation-research/experiments/innovation2-batch07/I01/algorithm.py) · [配置](../work/innovation-research/experiments/innovation2-batch07/I01/config.json) · [启动](../work/innovation-research/experiments/innovation2-batch07/I01/run.py) · [测试](../work/innovation-research/experiments/innovation2-batch07/I01/test.py) · [实测记录](../work/innovation-research/experiments/innovation2-batch07/I01/record.json) · [方法及来源](../work/innovation-research/experiments/innovation2-batch07/I01/README.md)。符号 Method, Method.__init__, Method.prepare, Method.pre。参考 https://arxiv.org/pdf/2404.02948。训练步数 24。


#### Batch07-I02 · 分块高秩共享更新 Block MoRA

第五层将状态分成 16 个 32 维组，用一个共享方阵分别更新值通路，合成块对角映射。修改内部 V，有效秩不受单个方阵维数限制，块间共享可能过强

NOT_SELECTED / 未入选开发。开发块 0（含作废）。合格但未进入方向名额

[实现](../work/innovation-research/experiments/innovation2-batch07/I02/algorithm.py) · [配置](../work/innovation-research/experiments/innovation2-batch07/I02/config.json) · [启动](../work/innovation-research/experiments/innovation2-batch07/I02/run.py) · [测试](../work/innovation-research/experiments/innovation2-batch07/I02/test.py) · [实测记录](../work/innovation-research/experiments/innovation2-batch07/I02/record.json) · [方法及来源](../work/innovation-research/experiments/innovation2-batch07/I02/README.md)。符号 Method, Method.__init__, Method.pre。参考 https://arxiv.org/pdf/2405.12130。训练步数 24。


#### Batch07-I03 · 共享随机基对角调节 VeRA

三层值分支共享两个冻结随机投影，只学习层内瓶颈和输出对角尺度。不学习低秩矩阵本身。与直接激活重标定不同，要求固定随机基覆盖有效方向

SCREEN_STOP / 初筛停止。开发块 0（含作废）。初筛未通过，详见双带记录

[实现](../work/innovation-research/experiments/innovation2-batch07/I03/algorithm.py) · [配置](../work/innovation-research/experiments/innovation2-batch07/I03/config.json) · [启动](../work/innovation-research/experiments/innovation2-batch07/I03/run.py) · [测试](../work/innovation-research/experiments/innovation2-batch07/I03/test.py) · [实测记录](../work/innovation-research/experiments/innovation2-batch07/I03/record.json) · [方法及来源](../work/innovation-research/experiments/innovation2-batch07/I03/README.md)。符号 Method, Method.__init__, Method.pre。参考 https://arxiv.org/pdf/2310.11454。训练步数 24。


#### Batch07-I04 · 多层偏置更新 BitFit

第二至五层分别学习每塔的查询、值和前馈输出偏移，不改原矩阵。通用偏置微调对照，参数量少，无法单凭已有方法迁移认定原创

DEV_STOP / 开发停止。开发块 4（含作废），六候选 → 该方法 66 → 68，速度差 2.331%。未通过 quantity,quality,rate

[实现](../work/innovation-research/experiments/innovation2-batch07/I04/algorithm.py) · [配置](../work/innovation-research/experiments/innovation2-batch07/I04/config.json) · [启动](../work/innovation-research/experiments/innovation2-batch07/I04/run.py) · [测试](../work/innovation-research/experiments/innovation2-batch07/I04/test.py) · [实测记录](../work/innovation-research/experiments/innovation2-batch07/I04/record.json) · [方法及来源](../work/innovation-research/experiments/innovation2-batch07/I04/README.md)。符号 Method, Method.__init__, Method.pre, Method.post。参考 https://arxiv.org/pdf/2106.10199。训练步数 24。


#### Batch07-I05 · 随机适配器重组 AdaMix

第四层训练期独立抽取下投影和上投影，推理分别均值合并。不在候选上搜索，单次前向一对矩阵。小样本使专家训练不足

SCREEN_STOP / 初筛停止。开发块 0（含作废）。初筛未通过，详见双带记录

[实现](../work/innovation-research/experiments/innovation2-batch07/I05/algorithm.py) · [配置](../work/innovation-research/experiments/innovation2-batch07/I05/config.json) · [启动](../work/innovation-research/experiments/innovation2-batch07/I05/run.py) · [测试](../work/innovation-research/experiments/innovation2-batch07/I05/test.py) · [实测记录](../work/innovation-research/experiments/innovation2-batch07/I05/record.json) · [方法及来源](../work/innovation-research/experiments/innovation2-batch07/I05/README.md)。符号 Method, Method.__init__, Method.post。参考 https://arxiv.org/pdf/2205.12410。训练步数 24。


#### Batch07-I06 · 阶梯旁路 Ladder Side Network

第 2 至 5 层各取压缩状态，与窄旁路逐层插值，第五层注回主干。不是全模型替换。窄路径可能丢失早期精细信息

NOT_SELECTED / 未入选开发。开发块 0（含作废）。合格但未进入方向名额

[实现](../work/innovation-research/experiments/innovation2-batch07/I06/algorithm.py) · [配置](../work/innovation-research/experiments/innovation2-batch07/I06/config.json) · [启动](../work/innovation-research/experiments/innovation2-batch07/I06/run.py) · [测试](../work/innovation-research/experiments/innovation2-batch07/I06/test.py) · [实测记录](../work/innovation-research/experiments/innovation2-batch07/I06/record.json) · [方法及来源](../work/innovation-research/experiments/innovation2-batch07/I06/README.md)。符号 Method, Method.__init__, Method.post。参考 https://arxiv.org/pdf/2206.06522。训练步数 24。


#### Batch07-I07 · 随机整块旁路 Stochastic Depth

拟合时随机跳过第三层的整块残差或按保留率缩放，更新下游适配器，部署恢复完整路径。跳过的是整层训练残差，未丢弃合法词。训练和部署存在分布差

SCREEN_STOP / 初筛停止。开发块 0（含作废）。初筛未通过，详见双带记录

[实现](../work/innovation-research/experiments/innovation2-batch07/I07/algorithm.py) · [配置](../work/innovation-research/experiments/innovation2-batch07/I07/config.json) · [启动](../work/innovation-research/experiments/innovation2-batch07/I07/run.py) · [测试](../work/innovation-research/experiments/innovation2-batch07/I07/test.py) · [实测记录](../work/innovation-research/experiments/innovation2-batch07/I07/record.json) · [方法及来源](../work/innovation-research/experiments/innovation2-batch07/I07/README.md)。符号 Method, Method.post。参考 https://arxiv.org/pdf/1603.09382。训练步数 24。


#### Batch07-I08 · 输入嵌入噪声 NEFTune

训练时对含条件位的两路输入嵌入加入长度归一的均匀独立噪声，梯度进入中间适配器。区别于输出态对抗梯度，不在生成时扰动 Token。弱属性可能被噪声淹没

NOT_SELECTED / 未入选开发。开发块 0（含作废）。合格但未进入方向名额

[实现](../work/innovation-research/experiments/innovation2-batch07/I08/algorithm.py) · [配置](../work/innovation-research/experiments/innovation2-batch07/I08/config.json) · [启动](../work/innovation-research/experiments/innovation2-batch07/I08/run.py) · [测试](../work/innovation-research/experiments/innovation2-batch07/I08/test.py) · [实测记录](../work/innovation-research/experiments/innovation2-batch07/I08/record.json) · [方法及来源](../work/innovation-research/experiments/innovation2-batch07/I08/README.md)。符号 Method, Method.start。参考 https://arxiv.org/pdf/2310.05914。训练步数 24。


#### Batch07-I09 · 层间在线自蒸馏 Internal Distillation

训练中用停止梯度的末层分布给第四层附加 KL，对两者使用原冻结头进行对齐。不另训学生网络、不复用 W42 编辑器。中层未必适配末层投影

DEV_STOP / 开发停止。开发块 4（含作废），六候选 → 该方法 66 → 67，速度差 1.107%。未通过 quantity,rate

[实现](../work/innovation-research/experiments/innovation2-batch07/I09/algorithm.py) · [配置](../work/innovation-research/experiments/innovation2-batch07/I09/config.json) · [启动](../work/innovation-research/experiments/innovation2-batch07/I09/run.py) · [测试](../work/innovation-research/experiments/innovation2-batch07/I09/test.py) · [实测记录](../work/innovation-research/experiments/innovation2-batch07/I09/record.json) · [方法及来源](../work/innovation-research/experiments/innovation2-batch07/I09/README.md)。符号 Method, Method.objective。参考 https://arxiv.org/pdf/1910.01108。训练步数 24。


#### Batch07-I10 · 跨序列事件预测 Event CPC

用第四层状态区分三步之后同一序列和其他序列的第七层状态，构造时间对比损失。跨样本事件归属判别，区别于未来隐态回归或同相位词对比，推理不用未来状态

NOT_SELECTED / 未入选开发。开发块 0（含作废）。合格但未进入方向名额

[实现](../work/innovation-research/experiments/innovation2-batch07/I10/algorithm.py) · [配置](../work/innovation-research/experiments/innovation2-batch07/I10/config.json) · [启动](../work/innovation-research/experiments/innovation2-batch07/I10/run.py) · [测试](../work/innovation-research/experiments/innovation2-batch07/I10/test.py) · [实测记录](../work/innovation-research/experiments/innovation2-batch07/I10/record.json) · [方法及来源](../work/innovation-research/experiments/innovation2-batch07/I10/README.md)。符号 Method, Method.objective。参考 https://arxiv.org/pdf/1807.03748。训练步数 24。


#### Batch07-I11 · 条件塔交叉寻址 Reciprocal Cross-Attention

第五层每个塔用本塔查询读另一塔的因果键值并学习通道混合。寻址整个可见历史，区别于逐位置交叉缝合。可能稀释自注意力

SCREEN_STOP / 初筛停止。开发块 0（含作废）。初筛未通过，详见双带记录

[实现](../work/innovation-research/experiments/innovation2-batch07/I11/algorithm.py) · [配置](../work/innovation-research/experiments/innovation2-batch07/I11/config.json) · [启动](../work/innovation-research/experiments/innovation2-batch07/I11/run.py) · [测试](../work/innovation-research/experiments/innovation2-batch07/I11/test.py) · [实测记录](../work/innovation-research/experiments/innovation2-batch07/I11/record.json) · [方法及来源](../work/innovation-research/experiments/innovation2-batch07/I11/README.md)。符号 Method, Method.__init__, Method.mid。参考 https://arxiv.org/pdf/1706.03762。训练步数 24。


#### Batch07-I12 · 增广张量融合 Augmented Tensor Fusion

第五层两塔分别压缩到八维，加常数 1 后外积，包含单分支项和交互项再分写两塔。未复用词表双线性读出。外积可能放大条件偏差

DEV_STOP / 开发停止。开发块 4（含作废），六候选 → 该方法 66 → 66，速度差 0.298%。未通过 quantity,quality,rate,paired

[实现](../work/innovation-research/experiments/innovation2-batch07/I12/algorithm.py) · [配置](../work/innovation-research/experiments/innovation2-batch07/I12/config.json) · [启动](../work/innovation-research/experiments/innovation2-batch07/I12/run.py) · [测试](../work/innovation-research/experiments/innovation2-batch07/I12/test.py) · [实测记录](../work/innovation-research/experiments/innovation2-batch07/I12/record.json) · [方法及来源](../work/innovation-research/experiments/innovation2-batch07/I12/README.md)。符号 Method, Method.__init__, Method.post。参考 https://arxiv.org/pdf/1707.07250。训练步数 24。


#### Batch07-I13 · 跨深度头协方差 Depth Head Correlation

第六层查询头和第三层输出头计算归一化相关矩阵，回读第二层头响应。受跨维注意力启发，只在同一时刻跨层对齐，不用未来信息。头语义可能没有对应关系

SCREEN_STOP / 初筛停止。开发块 0（含作废）。初筛未通过，详见双带记录

[实现](../work/innovation-research/experiments/innovation2-batch07/I13/algorithm.py) · [配置](../work/innovation-research/experiments/innovation2-batch07/I13/config.json) · [启动](../work/innovation-research/experiments/innovation2-batch07/I13/run.py) · [测试](../work/innovation-research/experiments/innovation2-batch07/I13/test.py) · [实测记录](../work/innovation-research/experiments/innovation2-batch07/I13/record.json) · [方法及来源](../work/innovation-research/experiments/innovation2-batch07/I13/README.md)。符号 Method, Method.__init__, Method.mid。参考 https://arxiv.org/pdf/2106.09681。训练步数 24。


#### Batch07-I14 · 正交增量融合 Orthogonal Innovation

第五层和第二层共享投影，从当前状态中减去沿浅层方向的投影，只注入正交余量。论文提供适配框架，本地自拟去投影规则。可能删掉需要保留的语义

NOT_SELECTED / 未入选开发。开发块 0（含作废）。合格但未进入方向名额

[实现](../work/innovation-research/experiments/innovation2-batch07/I14/algorithm.py) · [配置](../work/innovation-research/experiments/innovation2-batch07/I14/config.json) · [启动](../work/innovation-research/experiments/innovation2-batch07/I14/run.py) · [测试](../work/innovation-research/experiments/innovation2-batch07/I14/test.py) · [实测记录](../work/innovation-research/experiments/innovation2-batch07/I14/record.json) · [方法及来源](../work/innovation-research/experiments/innovation2-batch07/I14/README.md)。符号 Method, Method.__init__, Method.post。参考 https://arxiv.org/pdf/2110.04366。训练步数 24。


#### Batch07-I15 · 沿深度循环融合 Depth GRU

第 2 至 6 层依深度更新同一 GRU，以 32 维门控记忆注回第六层。不是时间轴前缀分类。深度次序依赖可能引入迟滞

NOT_SELECTED / 未入选开发。开发块 0（含作废）。合格但未进入方向名额

[实现](../work/innovation-research/experiments/innovation2-batch07/I15/algorithm.py) · [配置](../work/innovation-research/experiments/innovation2-batch07/I15/config.json) · [启动](../work/innovation-research/experiments/innovation2-batch07/I15/run.py) · [测试](../work/innovation-research/experiments/innovation2-batch07/I15/test.py) · [实测记录](../work/innovation-research/experiments/innovation2-batch07/I15/record.json) · [方法及来源](../work/innovation-research/experiments/innovation2-batch07/I15/README.md)。符号 Method, Method.__init__, Method.post。参考 https://arxiv.org/pdf/1406.1078。训练步数 24。


#### Batch07-I16 · 相邻位移转角 Adjacent Translation Turns

相邻两条已完成边的平移向量取叉积、点积和模长平方，在第二个平移词后注回。本地自拟关系特征，序列相邻不保证空间相邻，非三维实际键角

SCREEN_STOP / 初筛停止。开发块 0（含作废）。初筛未通过，详见双带记录

[实现](../work/innovation-research/experiments/innovation2-batch07/I16/algorithm.py) · [配置](../work/innovation-research/experiments/innovation2-batch07/I16/config.json) · [启动](../work/innovation-research/experiments/innovation2-batch07/I16/run.py) · [测试](../work/innovation-research/experiments/innovation2-batch07/I16/test.py) · [实测记录](../work/innovation-research/experiments/innovation2-batch07/I16/record.json) · [方法及来源](../work/innovation-research/experiments/innovation2-batch07/I16/README.md)。符号 Method, Method.__init__, Method.post。参考 https://arxiv.org/pdf/1704.01212。训练步数 24。


#### Batch07-I17 · 平移二阶谱矩 Translation Scatter Invariants

对历史平移累积三阶方阵，编码迹、二阶主子式和及行列式。二阶方向共现与上批净平移不同。不是严格周期秩，更不能证明三维有效性

SCREEN_STOP / 初筛停止。开发块 0（含作废）。初筛未通过，详见双带记录

[实现](../work/innovation-research/experiments/innovation2-batch07/I17/algorithm.py) · [配置](../work/innovation-research/experiments/innovation2-batch07/I17/config.json) · [启动](../work/innovation-research/experiments/innovation2-batch07/I17/run.py) · [测试](../work/innovation-research/experiments/innovation2-batch07/I17/test.py) · [实测记录](../work/innovation-research/experiments/innovation2-batch07/I17/record.json) · [方法及来源](../work/innovation-research/experiments/innovation2-batch07/I17/README.md)。符号 Method, Method.__init__, Method.post。参考 https://arxiv.org/pdf/1703.06114。训练步数 24。


#### Batch07-I18 · 无向端点对重数 Pair Multiplicity

在已看到第二端点时，以无向对编号计算此前及当前出现次数并查表注入。显式处理多重边，未修改合法集。相同端点可有不同合法平移

SCREEN_STOP / 初筛停止。开发块 0（含作废）。初筛未通过，详见双带记录

[实现](../work/innovation-research/experiments/innovation2-batch07/I18/algorithm.py) · [配置](../work/innovation-research/experiments/innovation2-batch07/I18/config.json) · [启动](../work/innovation-research/experiments/innovation2-batch07/I18/run.py) · [测试](../work/innovation-research/experiments/innovation2-batch07/I18/test.py) · [实测记录](../work/innovation-research/experiments/innovation2-batch07/I18/record.json) · [方法及来源](../work/innovation-research/experiments/innovation2-batch07/I18/README.md)。符号 Method, Method.__init__, Method.post。参考 https://arxiv.org/pdf/2106.05234。训练步数 24。


#### Batch07-I19 · 按编号回读元素 Declaration Binding

在可见声明中按原子编号找元素位置，读取学习的元素表示进入第四层。固定引用已生成端点，不预测指针或重新排列声明。依赖正确的词表角色

DIAGNOSTIC_ONLY / 仅诊断。开发块 4（含作废），六候选 → 该方法 66 → 67，速度差 -3.971%。仅诊断，不允许晋级

[实现](../work/innovation-research/experiments/innovation2-batch07/I19/algorithm.py) · [配置](../work/innovation-research/experiments/innovation2-batch07/I19/config.json) · [启动](../work/innovation-research/experiments/innovation2-batch07/I19/run.py) · [测试](../work/innovation-research/experiments/innovation2-batch07/I19/test.py) · [实测记录](../work/innovation-research/experiments/innovation2-batch07/I19/record.json) · [方法及来源](../work/innovation-research/experiments/innovation2-batch07/I19/README.md)。符号 Method, Method.__init__, Method.post。参考 https://arxiv.org/pdf/1506.03134。训练步数 24。


#### Batch07-I20 · 前缀短程游走 Local Walk Features

仅用读到的成对编号累积对称邻接阵，取端点的一阶重数、二跳覆盖及闭合游走数。自行实现因果游走特征，未运行整图 GCN。忽略平移，未闭合的端点对也可参与

SCREEN_STOP / 初筛停止。开发块 0（含作废）。初筛未通过，详见双带记录

[实现](../work/innovation-research/experiments/innovation2-batch07/I20/algorithm.py) · [配置](../work/innovation-research/experiments/innovation2-batch07/I20/config.json) · [启动](../work/innovation-research/experiments/innovation2-batch07/I20/run.py) · [测试](../work/innovation-research/experiments/innovation2-batch07/I20/test.py) · [实测记录](../work/innovation-research/experiments/innovation2-batch07/I20/record.json) · [方法及来源](../work/innovation-research/experiments/innovation2-batch07/I20/README.md)。符号 Method, Method.__init__, Method.post。参考 https://arxiv.org/pdf/1609.02907。训练步数 24。


#### Batch08-I01 · RMS 与中心化通路差分

在第四层以按通道学习的 RMS 与 LayerNorm 差值，经冻结 QKV 矩阵同时修正三支。检验是否要保留被中心化丢掉的均值，不是全面替换归一化

SCREEN_STOP / 初筛停止。开发块 0（含作废）。初筛未通过，详见双带记录

[实现](../work/innovation-research/experiments/innovation2-batch08/I01/algorithm.py) · [配置](../work/innovation-research/experiments/innovation2-batch08/I01/config.json) · [启动](../work/innovation-research/experiments/innovation2-batch08/I01/run.py) · [测试](../work/innovation-research/experiments/innovation2-batch08/I01/test.py) · [实测记录](../work/innovation-research/experiments/innovation2-batch08/I01/record.json) · [方法及来源](../work/innovation-research/experiments/innovation2-batch08/I01/README.md)。符号 Method, Method.__init__, Method.pre。参考 https://arxiv.org/pdf/1910.07467。训练步数 24。


#### Batch08-I02 · 前馈乘法门

第五层 12 维瓶颈投影形成输入相关的 SiLU 门，乘入 2048 维原 GELU 激活。检验中间特征的竞争，保留原 FFN，不能声称复现整套 SwiGLU

SCREEN_STOP / 初筛停止。开发块 0（含作废）。初筛未通过，详见双带记录

[实现](../work/innovation-research/experiments/innovation2-batch08/I02/algorithm.py) · [配置](../work/innovation-research/experiments/innovation2-batch08/I02/config.json) · [启动](../work/innovation-research/experiments/innovation2-batch08/I02/run.py) · [测试](../work/innovation-research/experiments/innovation2-batch08/I02/test.py) · [实测记录](../work/innovation-research/experiments/innovation2-batch08/I02/record.json) · [方法及来源](../work/innovation-research/experiments/innovation2-batch08/I02/README.md)。符号 Method, Method.__init__, Method.ff。参考 https://arxiv.org/pdf/2002.05202。训练步数 24。


#### Batch08-I03 · 分组 K/V 汇聚

第六层每两个头共享 K 和 V 均值，学习原头与组中心的插值。测试共享偏置，缓存仍为八头，不主张节省显存

SCREEN_STOP / 初筛停止。开发块 0（含作废）。初筛未通过，详见双带记录

[实现](../work/innovation-research/experiments/innovation2-batch08/I03/algorithm.py) · [配置](../work/innovation-research/experiments/innovation2-batch08/I03/config.json) · [启动](../work/innovation-research/experiments/innovation2-batch08/I03/run.py) · [测试](../work/innovation-research/experiments/innovation2-batch08/I03/test.py) · [实测记录](../work/innovation-research/experiments/innovation2-batch08/I03/record.json) · [方法及来源](../work/innovation-research/experiments/innovation2-batch08/I03/README.md)。符号 Method, Method.__init__, Method.pre。参考 https://arxiv.org/pdf/2305.13245。训练步数 24。


#### Batch08-I04 · 并联 FFN 旁支

第四层用注意力之前的输入再算并行 FFN，并学习替代原串联增量的比例。改变计算图的依赖关系，原型保留两次 FFN 计算

SCREEN_STOP / 初筛停止。开发块 0（含作废）。初筛未通过，详见双带记录

[实现](../work/innovation-research/experiments/innovation2-batch08/I04/algorithm.py) · [配置](../work/innovation-research/experiments/innovation2-batch08/I04/config.json) · [启动](../work/innovation-research/experiments/innovation2-batch08/I04/run.py) · [测试](../work/innovation-research/experiments/innovation2-batch08/I04/test.py) · [实测记录](../work/innovation-research/experiments/innovation2-batch08/I04/record.json) · [方法及来源](../work/innovation-research/experiments/innovation2-batch08/I04/README.md)。符号 Method, Method.__init__, Method.post。参考 https://arxiv.org/pdf/2204.02311。训练步数 24。


#### Batch08-I05 · 局部旋转位置路径

第五层 Q 与 K 两两旋转，按头学习旋转增量，增量解码读取实际步号。W38 讨论过位置编码，本次验证在保留绝对位置的条件下小范围移植，不能归为新发明

SCREEN_STOP / 初筛停止。开发块 0（含作废）。初筛未通过，详见双带记录

[实现](../work/innovation-research/experiments/innovation2-batch08/I05/algorithm.py) · [配置](../work/innovation-research/experiments/innovation2-batch08/I05/config.json) · [启动](../work/innovation-research/experiments/innovation2-batch08/I05/run.py) · [测试](../work/innovation-research/experiments/innovation2-batch08/I05/test.py) · [实测记录](../work/innovation-research/experiments/innovation2-batch08/I05/record.json) · [方法及来源](../work/innovation-research/experiments/innovation2-batch08/I05/README.md)。符号 Method, Method.__init__, Method.pre。参考 https://arxiv.org/pdf/2104.09864。训练步数 24。


#### Batch08-I06 · 可拒收的注意力消息

在第六层注意力写回前按归一化输入与可学习键的内积决定是否接收一个共享空消息。在注意力路径后增设拒收通路，不删除历史键，不改变硬掩码。公共向量可能吞掉有用信息

DIAGNOSTIC_ONLY / 仅诊断。开发块 4（含作废），六候选 → 该方法 84 → 86，速度差 2.443%。仅诊断，不允许晋级

[实现](../work/innovation-research/experiments/innovation2-batch08/I06/algorithm.py) · [配置](../work/innovation-research/experiments/innovation2-batch08/I06/config.json) · [启动](../work/innovation-research/experiments/innovation2-batch08/I06/run.py) · [测试](../work/innovation-research/experiments/innovation2-batch08/I06/test.py) · [实测记录](../work/innovation-research/experiments/innovation2-batch08/I06/record.json) · [方法及来源](../work/innovation-research/experiments/innovation2-batch08/I06/README.md)。符号 Method, Method.__init__, Method.mid。参考 https://arxiv.org/pdf/1706.03762。训练步数 24。


#### Batch08-I07 · 双塔跨相关去冗余

训练时将第四层双塔投影到 24 维，在有效位置上使跨相关矩阵接近单位阵。把两种条件表示看作两视图，风险是过分抹掉条件差别

SCREEN_STOP / 初筛停止。开发块 0（含作废）。初筛未通过，详见双带记录

[实现](../work/innovation-research/experiments/innovation2-batch08/I07/algorithm.py) · [配置](../work/innovation-research/experiments/innovation2-batch08/I07/config.json) · [启动](../work/innovation-research/experiments/innovation2-batch08/I07/run.py) · [测试](../work/innovation-research/experiments/innovation2-batch08/I07/test.py) · [实测记录](../work/innovation-research/experiments/innovation2-batch08/I07/record.json) · [方法及来源](../work/innovation-research/experiments/innovation2-batch08/I07/README.md)。符号 Method, Method.__init__, Method.objective。参考 https://arxiv.org/pdf/2103.03230。训练步数 24。


#### Batch08-I08 · 中层预测末端损失

用第四层表示回归逐词停止梯度的 log(1+交叉熵)，用 Huber 型误差训练。只使用损失预测思路，不进行主动选样，推理时移除辅助头

SCREEN_STOP / 初筛停止。开发块 0（含作废）。初筛未通过，详见双带记录

[实现](../work/innovation-research/experiments/innovation2-batch08/I08/algorithm.py) · [配置](../work/innovation-research/experiments/innovation2-batch08/I08/config.json) · [启动](../work/innovation-research/experiments/innovation2-batch08/I08/run.py) · [测试](../work/innovation-research/experiments/innovation2-batch08/I08/test.py) · [实测记录](../work/innovation-research/experiments/innovation2-batch08/I08/record.json) · [方法及来源](../work/innovation-research/experiments/innovation2-batch08/I08/README.md)。符号 Method, Method.__init__, Method.objective。参考 https://arxiv.org/pdf/1905.03677。训练步数 24。


#### Batch08-I09 · 双塔配对辨识

训练时池化第四层有效状态，区分同一样本的条件塔与批内错位的塔。借用成对一致性目标，不传入未来状态，异组成负对未必能排除捷径

DIAGNOSTIC_ONLY / 仅诊断。开发块 4（含作废），六候选 → 该方法 84 → 85，速度差 1.312%。仅诊断，不允许晋级

[实现](../work/innovation-research/experiments/innovation2-batch08/I09/algorithm.py) · [配置](../work/innovation-research/experiments/innovation2-batch08/I09/config.json) · [启动](../work/innovation-research/experiments/innovation2-batch08/I09/run.py) · [测试](../work/innovation-research/experiments/innovation2-batch08/I09/test.py) · [实测记录](../work/innovation-research/experiments/innovation2-batch08/I09/record.json) · [方法及来源](../work/innovation-research/experiments/innovation2-batch08/I09/README.md)。符号 Method, Method.__init__, Method.objective。参考 https://arxiv.org/pdf/1810.04805。训练步数 24。


#### Batch08-I10 · 剩余边数的算术监督

在中层 Adapter 上预测剩余平移标记数的奇偶、被三整除和被五整除的标签，只有训练使用后缀。论文提供适配器接口，算术目标为本地假设，可能仅记住长度

SCREEN_STOP / 初筛停止。开发块 0（含作废）。初筛未通过，详见双带记录

[实现](../work/innovation-research/experiments/innovation2-batch08/I10/algorithm.py) · [配置](../work/innovation-research/experiments/innovation2-batch08/I10/config.json) · [启动](../work/innovation-research/experiments/innovation2-batch08/I10/run.py) · [测试](../work/innovation-research/experiments/innovation2-batch08/I10/test.py) · [实测记录](../work/innovation-research/experiments/innovation2-batch08/I10/record.json) · [方法及来源](../work/innovation-research/experiments/innovation2-batch08/I10/README.md)。符号 Method, Method.__init__, Method.objective。参考 https://arxiv.org/pdf/1902.00751。训练步数 24。


#### Batch08-I11 · 双条件共享潜变量

第四层以双塔联合状态生成逐通道门，在 32 维空间合并两支非线性映射，共同写回双塔。与线性跨塔混合及乘积特征不同。共同写回可能损失属性分工，与 Batch04 的 I11 无关

DEV_STOP / 开发停止。开发块 4（含作废），六候选 → 该方法 84 → 82，速度差 -0.656%。未通过 quantity,quality,rate,paired

[实现](../work/innovation-research/experiments/innovation2-batch08/I11/algorithm.py) · [配置](../work/innovation-research/experiments/innovation2-batch08/I11/config.json) · [启动](../work/innovation-research/experiments/innovation2-batch08/I11/run.py) · [测试](../work/innovation-research/experiments/innovation2-batch08/I11/test.py) · [实测记录](../work/innovation-research/experiments/innovation2-batch08/I11/record.json) · [方法及来源](../work/innovation-research/experiments/innovation2-batch08/I11/README.md)。符号 Method, Method.__init__, Method.post。参考 https://arxiv.org/pdf/1702.01992。训练步数 24。


#### Batch08-I12 · 浅层选择深层专家

第二层产生四选二路由权重，控制第六层特征经过哪些专家回写。路由器与专家跨深度，原型用稠密张量执行，不声称加速

SCREEN_STOP / 初筛停止。开发块 0（含作废）。初筛未通过，详见双带记录

[实现](../work/innovation-research/experiments/innovation2-batch08/I12/algorithm.py) · [配置](../work/innovation-research/experiments/innovation2-batch08/I12/config.json) · [启动](../work/innovation-research/experiments/innovation2-batch08/I12/run.py) · [测试](../work/innovation-research/experiments/innovation2-batch08/I12/test.py) · [实测记录](../work/innovation-research/experiments/innovation2-batch08/I12/record.json) · [方法及来源](../work/innovation-research/experiments/innovation2-batch08/I12/README.md)。符号 Method, Method.__init__, Method.post。参考 https://arxiv.org/pdf/1701.06538。训练步数 24。


#### Batch08-I13 · 深度三阶差分反馈

把残差层看作离散轨迹，在第五层反馈过去四个深度的三阶差分。仅借用深度动力系统观点，未求解连续方程。差分可能放大噪声

SCREEN_STOP / 初筛停止。开发块 0（含作废）。初筛未通过，详见双带记录

[实现](../work/innovation-research/experiments/innovation2-batch08/I13/algorithm.py) · [配置](../work/innovation-research/experiments/innovation2-batch08/I13/config.json) · [启动](../work/innovation-research/experiments/innovation2-batch08/I13/run.py) · [测试](../work/innovation-research/experiments/innovation2-batch08/I13/test.py) · [实测记录](../work/innovation-research/experiments/innovation2-batch08/I13/record.json) · [方法及来源](../work/innovation-research/experiments/innovation2-batch08/I13/README.md)。符号 Method, Method.__init__, Method.post。参考 https://arxiv.org/pdf/1806.07366。训练步数 24。


#### Batch08-I14 · 跨塔特征离散度交换

第五层按八组通道将一塔状态的标准差向另一塔迁移并保留本塔均值。只跨塔传递二阶尺度，无均值替换，可能混淆属性量纲

SCREEN_STOP / 初筛停止。开发块 0（含作废）。初筛未通过，详见双带记录

[实现](../work/innovation-research/experiments/innovation2-batch08/I14/algorithm.py) · [配置](../work/innovation-research/experiments/innovation2-batch08/I14/config.json) · [启动](../work/innovation-research/experiments/innovation2-batch08/I14/run.py) · [测试](../work/innovation-research/experiments/innovation2-batch08/I14/test.py) · [实测记录](../work/innovation-research/experiments/innovation2-batch08/I14/record.json) · [方法及来源](../work/innovation-research/experiments/innovation2-batch08/I14/README.md)。符号 Method, Method.__init__, Method.post。参考 https://arxiv.org/pdf/1703.06868。训练步数 24。


#### Batch08-I15 · 多层稳健中位数

第六层从前五层归一化表示按坐标取中位数，按通道写回稳健偏差。沿用跨深度访问，以非线性次序统计量取代加权注意力，可能压低关键少数通道

SCREEN_STOP / 初筛停止。开发块 0（含作废）。初筛未通过，详见双带记录

[实现](../work/innovation-research/experiments/innovation2-batch08/I15/algorithm.py) · [配置](../work/innovation-research/experiments/innovation2-batch08/I15/config.json) · [启动](../work/innovation-research/experiments/innovation2-batch08/I15/run.py) · [测试](../work/innovation-research/experiments/innovation2-batch08/I15/test.py) · [实测记录](../work/innovation-research/experiments/innovation2-batch08/I15/record.json) · [方法及来源](../work/innovation-research/experiments/innovation2-batch08/I15/README.md)。符号 Method, Method.__init__, Method.post。参考 https://arxiv.org/pdf/2603.15031。训练步数 24。


#### Batch08-I16 · 平移符号在线重现记忆

第四层仅在平移位置取当前符号在此前含本步的对数频数，通过线性映射回写。借鉴可加聚合，不在池间调权，缺少端点语义

SCREEN_STOP / 初筛停止。开发块 0（含作废）。初筛未通过，详见双带记录

[实现](../work/innovation-research/experiments/innovation2-batch08/I16/algorithm.py) · [配置](../work/innovation-research/experiments/innovation2-batch08/I16/config.json) · [启动](../work/innovation-research/experiments/innovation2-batch08/I16/run.py) · [测试](../work/innovation-research/experiments/innovation2-batch08/I16/test.py) · [实测记录](../work/innovation-research/experiments/innovation2-batch08/I16/record.json) · [方法及来源](../work/innovation-research/experiments/innovation2-batch08/I16/README.md)。符号 Method, Method.__init__, Method.post。参考 https://arxiv.org/pdf/1703.06114。训练步数 24。


#### Batch08-I17 · 周期自环事件累积

检测已闭合边两端编号相等的事件，在平移时刻用累计自环数调节主干。局部前缀图结构编码，不使用完整目标图，自环少时信号弱

SCREEN_STOP / 初筛停止。开发块 0（含作废）。初筛未通过，详见双带记录

[实现](../work/innovation-research/experiments/innovation2-batch08/I17/algorithm.py) · [配置](../work/innovation-research/experiments/innovation2-batch08/I17/config.json) · [启动](../work/innovation-research/experiments/innovation2-batch08/I17/run.py) · [测试](../work/innovation-research/experiments/innovation2-batch08/I17/test.py) · [实测记录](../work/innovation-research/experiments/innovation2-batch08/I17/record.json) · [方法及来源](../work/innovation-research/experiments/innovation2-batch08/I17/README.md)。符号 Method, Method.__init__, Method.post。参考 https://arxiv.org/pdf/2106.05234。训练步数 24。


#### Batch08-I18 · 边内端点编号相对距离

第四层在连续数字端点处嵌入有向编号差，范围截断至正负七。把相对关系从词位置迁移至图编号，原子序号更换可能破坏表达

SCREEN_STOP / 初筛停止。开发块 0（含作废）。初筛未通过，详见双带记录

[实现](../work/innovation-research/experiments/innovation2-batch08/I18/algorithm.py) · [配置](../work/innovation-research/experiments/innovation2-batch08/I18/config.json) · [启动](../work/innovation-research/experiments/innovation2-batch08/I18/run.py) · [测试](../work/innovation-research/experiments/innovation2-batch08/I18/test.py) · [实测记录](../work/innovation-research/experiments/innovation2-batch08/I18/record.json) · [方法及来源](../work/innovation-research/experiments/innovation2-batch08/I18/README.md)。符号 Method, Method.__init__, Method.post。参考 https://arxiv.org/pdf/1803.02155。训练步数 24。


#### Batch08-I19 · 端点平移轴覆盖状态

第六层从已闭合边聚合每个端点被非零平移触及的轴，再向当前端点写回覆盖数。取邻接消息聚合思路，轴覆盖并非真实周期秩

SCREEN_STOP / 初筛停止。开发块 0（含作废）。初筛未通过，详见双带记录

[实现](../work/innovation-research/experiments/innovation2-batch08/I19/algorithm.py) · [配置](../work/innovation-research/experiments/innovation2-batch08/I19/config.json) · [启动](../work/innovation-research/experiments/innovation2-batch08/I19/run.py) · [测试](../work/innovation-research/experiments/innovation2-batch08/I19/test.py) · [实测记录](../work/innovation-research/experiments/innovation2-batch08/I19/record.json) · [方法及来源](../work/innovation-research/experiments/innovation2-batch08/I19/README.md)。符号 Method, Method.__init__, Method.post。参考 https://arxiv.org/pdf/1704.01212。训练步数 24。


#### Batch08-I20 · 平移奇偶支撑谱

第五层按绝对平移的三位掩码查 Walsh 特征，因果累积后检测各奇偶投影是否均已出现两种符号。论文仅提供集合聚合思路。此处使用有限群奇偶特征，区别于二阶矩和单个符号计数，忽略方向与端点

DEV_STOP / 开发停止。开发块 4（含作废），六候选 → 该方法 84 → 80，速度差 -32.572%。未通过 quantity,quality,retention,rate,paired

[实现](../work/innovation-research/experiments/innovation2-batch08/I20/algorithm.py) · [配置](../work/innovation-research/experiments/innovation2-batch08/I20/config.json) · [启动](../work/innovation-research/experiments/innovation2-batch08/I20/run.py) · [测试](../work/innovation-research/experiments/innovation2-batch08/I20/test.py) · [实测记录](../work/innovation-research/experiments/innovation2-batch08/I20/record.json) · [方法及来源](../work/innovation-research/experiments/innovation2-batch08/I20/README.md)。符号 Method, Method.__init__, Method.post。参考 https://arxiv.org/pdf/1703.06114。训练步数 24。


#### Batch09-I01 · 查询方向与模长分解

第四层对两塔冻结 Q 权重的每行分离模长和方向，以低秩更新方向并额外训练每行模长。未把读出层按词类缩放，学习的是注意力打分方向，部署原型不合并投影

SCREEN_STOP / 初筛停止。开发块 0（含作废）。初筛未通过，详见双带记录

[实现](../work/innovation-research/experiments/innovation2-batch09/I01/algorithm.py) · [配置](../work/innovation-research/experiments/innovation2-batch09/I01/config.json) · [启动](../work/innovation-research/experiments/innovation2-batch09/I01/run.py) · [测试](../work/innovation-research/experiments/innovation2-batch09/I01/test.py) · [实测记录](../work/innovation-research/experiments/innovation2-batch09/I01/record.json) · [方法及来源](../work/innovation-research/experiments/innovation2-batch09/I01/README.md)。符号 Method, Method.__init__, Method.pre。参考 https://arxiv.org/pdf/2402.09353。训练步数 24。


#### Batch09-I02 · Hadamard 因子值写入

第五层以两份独立因子积的逐元素乘积构造 V 更新矩阵。复用矩阵参数化，无联邦训练。与块对角更新不同，两个方向均需学习

SCREEN_STOP / 初筛停止。开发块 0（含作废）。初筛未通过，详见双带记录

[实现](../work/innovation-research/experiments/innovation2-batch09/I02/algorithm.py) · [配置](../work/innovation-research/experiments/innovation2-batch09/I02/config.json) · [启动](../work/innovation-research/experiments/innovation2-batch09/I02/run.py) · [测试](../work/innovation-research/experiments/innovation2-batch09/I02/test.py) · [实测记录](../work/innovation-research/experiments/innovation2-batch09/I02/record.json) · [方法及来源](../work/innovation-research/experiments/innovation2-batch09/I02/README.md)。符号 Method, Method.__init__, Method.pre。参考 https://arxiv.org/pdf/2108.06098。训练步数 24。


#### Batch09-I03 · 反射链键适配

在第五层的 K 入缓存前串联八个 Householder 反射，成对同向初始化，仅旋转键。Q 不随之旋转，故改变匹配，单键模长不变。整体 512 维正交不能保证每头范数不变

DEV_STOP / 开发停止。开发块 4（含作废），六候选 → 该方法 72 → 73，速度差 -0.567%。未通过 quantity,quality,rate

[实现](../work/innovation-research/experiments/innovation2-batch09/I03/algorithm.py) · [配置](../work/innovation-research/experiments/innovation2-batch09/I03/config.json) · [启动](../work/innovation-research/experiments/innovation2-batch09/I03/run.py) · [测试](../work/innovation-research/experiments/innovation2-batch09/I03/test.py) · [实测记录](../work/innovation-research/experiments/innovation2-batch09/I03/record.json) · [方法及来源](../work/innovation-research/experiments/innovation2-batch09/I03/README.md)。符号 Method, Method.__init__, Method.pre。参考 https://arxiv.org/pdf/2405.17484。训练步数 24。


#### Batch09-I04 · 动态分段前馈激活

由第四层输入动态给出每组两条直线的斜率截距，取最大值后与激活作残差融合。改变激活曲线，区别于仅乘一个输入门。控制分支可能过拟合

SCREEN_STOP / 初筛停止。开发块 0（含作废）。初筛未通过，详见双带记录

[实现](../work/innovation-research/experiments/innovation2-batch09/I04/algorithm.py) · [配置](../work/innovation-research/experiments/innovation2-batch09/I04/config.json) · [启动](../work/innovation-research/experiments/innovation2-batch09/I04/run.py) · [测试](../work/innovation-research/experiments/innovation2-batch09/I04/test.py) · [实测记录](../work/innovation-research/experiments/innovation2-batch09/I04/record.json) · [方法及来源](../work/innovation-research/experiments/innovation2-batch09/I04/README.md)。符号 Method, Method.__init__, Method.ff。参考 https://arxiv.org/pdf/2003.10027。训练步数 24。


#### Batch09-I05 · 同位置跨头响应归一化

在第五层对一个词的八个头计算响应长度除以头间均值，学习相对响应反馈。将全局响应归一化局限于单词，避免未来信息，幅值不代表重要度

SCREEN_STOP / 初筛停止。开发块 0（含作废）。初筛未通过，详见双带记录

[实现](../work/innovation-research/experiments/innovation2-batch09/I05/algorithm.py) · [配置](../work/innovation-research/experiments/innovation2-batch09/I05/config.json) · [启动](../work/innovation-research/experiments/innovation2-batch09/I05/run.py) · [测试](../work/innovation-research/experiments/innovation2-batch09/I05/test.py) · [实测记录](../work/innovation-research/experiments/innovation2-batch09/I05/record.json) · [方法及来源](../work/innovation-research/experiments/innovation2-batch09/I05/README.md)。符号 Method, Method.__init__, Method.mid。参考 https://arxiv.org/pdf/2301.00808。训练步数 24。


#### Batch09-I06 · 双头联合地址通路

以额外的一条 128 维查询对第六层两个头拼接后的历史键同时寻址，聚合其值并回写。测试单头打分维度瓶颈，不使用新缓存，但增加一次注意力

SCREEN_STOP / 初筛停止。开发块 0（含作废）。初筛未通过，详见双带记录

[实现](../work/innovation-research/experiments/innovation2-batch09/I06/algorithm.py) · [配置](../work/innovation-research/experiments/innovation2-batch09/I06/config.json) · [启动](../work/innovation-research/experiments/innovation2-batch09/I06/run.py) · [测试](../work/innovation-research/experiments/innovation2-batch09/I06/test.py) · [实测记录](../work/innovation-research/experiments/innovation2-batch09/I06/record.json) · [方法及来源](../work/innovation-research/experiments/innovation2-batch09/I06/README.md)。符号 Method, Method.__init__, Method.mid。参考 https://arxiv.org/pdf/2002.07028。训练步数 24。


#### Batch09-I07 · 端点回归等待监督

从第四层有效端点预测到下一次同编号出现的等待区间，包括未再出现一类。借用事件时间建模，未拟合连续强度函数。与记录已经过去的时间区别在于目标为未来等待

SCREEN_STOP / 初筛停止。开发块 0（含作废）。初筛未通过，详见双带记录

[实现](../work/innovation-research/experiments/innovation2-batch09/I07/algorithm.py) · [配置](../work/innovation-research/experiments/innovation2-batch09/I07/config.json) · [启动](../work/innovation-research/experiments/innovation2-batch09/I07/run.py) · [测试](../work/innovation-research/experiments/innovation2-batch09/I07/test.py) · [实测记录](../work/innovation-research/experiments/innovation2-batch09/I07/record.json) · [方法及来源](../work/innovation-research/experiments/innovation2-batch09/I07/README.md)。符号 Method, Method.__init__, Method.objective。参考 https://arxiv.org/pdf/2002.09291。训练步数 24。


#### Batch09-I08 · 新平移到达监督

在普通中层适配器上辅助预测下一个平移是否为本序列首次出现，只在平移目标上计算。适配器沿用原理，标签为本地设计，推理不看下一个词。区别于直接写入当前符号次数

SCREEN_STOP / 初筛停止。开发块 0（含作废）。初筛未通过，详见双带记录

[实现](../work/innovation-research/experiments/innovation2-batch09/I08/algorithm.py) · [配置](../work/innovation-research/experiments/innovation2-batch09/I08/config.json) · [启动](../work/innovation-research/experiments/innovation2-batch09/I08/run.py) · [测试](../work/innovation-research/experiments/innovation2-batch09/I08/test.py) · [实测记录](../work/innovation-research/experiments/innovation2-batch09/I08/record.json) · [方法及来源](../work/innovation-research/experiments/innovation2-batch09/I08/README.md)。符号 Method, Method.__init__, Method.objective。参考 https://arxiv.org/pdf/1902.00751。训练步数 24。


#### Batch09-I09 · 边进度估计

由有效隐藏态预测完整边累计进度的八分位区间，分母仅在训练阶段出现。采用相对进度监督，不要求推理知道总长，容易依赖绝对位置

NOT_SELECTED / 未入选开发。开发块 0（含作废）。合格但未进入方向名额

[实现](../work/innovation-research/experiments/innovation2-batch09/I09/algorithm.py) · [配置](../work/innovation-research/experiments/innovation2-batch09/I09/config.json) · [启动](../work/innovation-research/experiments/innovation2-batch09/I09/run.py) · [测试](../work/innovation-research/experiments/innovation2-batch09/I09/test.py) · [实测记录](../work/innovation-research/experiments/innovation2-batch09/I09/record.json) · [方法及来源](../work/innovation-research/experiments/innovation2-batch09/I09/README.md)。符号 Method, Method.__init__, Method.objective。参考 https://arxiv.org/pdf/1904.07418。训练步数 24。


#### Batch09-I10 · 同源边关系重建

第四层对所有闭合边的中间表示计算余弦相似度，预测两条边是否有同一首端点。只参考关系内积解码器，不引入变分图编码器。辅助目标只在训练使用，有记忆编号的风险

DEV_STOP / 开发停止。开发块 4（含作废），六候选 → 该方法 72 → 72，速度差 -1.878%。未通过 quantity,quality,rate

[实现](../work/innovation-research/experiments/innovation2-batch09/I10/algorithm.py) · [配置](../work/innovation-research/experiments/innovation2-batch09/I10/config.json) · [启动](../work/innovation-research/experiments/innovation2-batch09/I10/run.py) · [测试](../work/innovation-research/experiments/innovation2-batch09/I10/test.py) · [实测记录](../work/innovation-research/experiments/innovation2-batch09/I10/record.json) · [方法及来源](../work/innovation-research/experiments/innovation2-batch09/I10/README.md)。符号 Method, Method.__init__, Method.objective。参考 https://arxiv.org/pdf/1611.07308。训练步数 24。


#### Batch09-I11 · 多深度级联瓶颈

第六层把第一、二、三、五层状态并列拼接，统一降到 32 维再非线性回写。保留层间独立坐标直至投影，不是注意力求和，新增投影尺寸较大

DEV_STOP / 开发停止。开发块 4（含作废），六候选 → 该方法 72 → 70，速度差 -3.006%。未通过 quantity,quality,rate,paired

[实现](../work/innovation-research/experiments/innovation2-batch09/I11/algorithm.py) · [配置](../work/innovation-research/experiments/innovation2-batch09/I11/config.json) · [启动](../work/innovation-research/experiments/innovation2-batch09/I11/run.py) · [测试](../work/innovation-research/experiments/innovation2-batch09/I11/test.py) · [实测记录](../work/innovation-research/experiments/innovation2-batch09/I11/record.json) · [方法及来源](../work/innovation-research/experiments/innovation2-batch09/I11/README.md)。符号 Method, Method.__init__, Method.post。参考 https://arxiv.org/pdf/1608.06993。训练步数 24。


#### Batch09-I12 · 远距离可控直通

第六层由局部输入生成逐词逐维通行门，选择保留第二层输入或接受深层组合。改变远端捷径，区别于同深度两塔门控，不减少前向

SCREEN_STOP / 初筛停止。开发块 0（含作废）。初筛未通过，详见双带记录

[实现](../work/innovation-research/experiments/innovation2-batch09/I12/algorithm.py) · [配置](../work/innovation-research/experiments/innovation2-batch09/I12/config.json) · [启动](../work/innovation-research/experiments/innovation2-batch09/I12/run.py) · [测试](../work/innovation-research/experiments/innovation2-batch09/I12/test.py) · [实测记录](../work/innovation-research/experiments/innovation2-batch09/I12/record.json) · [方法及来源](../work/innovation-research/experiments/innovation2-batch09/I12/README.md)。符号 Method, Method.__init__, Method.post。参考 https://arxiv.org/pdf/1505.00387。训练步数 24。


#### Batch09-I13 · 跨层扩张时间卷积

从两层历史值取一、二、四步延迟，以深度和时间联合卷积回写。与单层移位、动态短边窗不同，直接学习二维非连续模板。仅六参数

SCREEN_STOP / 初筛停止。开发块 0（含作废）。初筛未通过，详见双带记录

[实现](../work/innovation-research/experiments/innovation2-batch09/I13/algorithm.py) · [配置](../work/innovation-research/experiments/innovation2-batch09/I13/config.json) · [启动](../work/innovation-research/experiments/innovation2-batch09/I13/run.py) · [测试](../work/innovation-research/experiments/innovation2-batch09/I13/test.py) · [实测记录](../work/innovation-research/experiments/innovation2-batch09/I13/record.json) · [方法及来源](../work/innovation-research/experiments/innovation2-batch09/I13/README.md)。符号 Method, Method.__init__, Method.post。参考 https://arxiv.org/pdf/1511.07122。训练步数 24。


#### Batch09-I14 · 跨层增量幂均值

将五层状态增量投影到正特征空间，取三次幂均值返回深层。借用幂均值聚合，不构造新 GNN，强调强增量可能放大异常

SCREEN_STOP / 初筛停止。开发块 0（含作废）。初筛未通过，详见双带记录

[实现](../work/innovation-research/experiments/innovation2-batch09/I14/algorithm.py) · [配置](../work/innovation-research/experiments/innovation2-batch09/I14/config.json) · [启动](../work/innovation-research/experiments/innovation2-batch09/I14/run.py) · [测试](../work/innovation-research/experiments/innovation2-batch09/I14/test.py) · [实测记录](../work/innovation-research/experiments/innovation2-batch09/I14/record.json) · [方法及来源](../work/innovation-research/experiments/innovation2-batch09/I14/README.md)。符号 Method, Method.__init__, Method.post。参考 https://arxiv.org/pdf/2006.07739。训练步数 24。


#### Batch09-I15 · 跨层最小二乘重建残差

把当前层和四个历史状态投影到低维，以四步展开的带正则线性迭代近似拟合当前状态，把剩余信息写回。监督目标仍为 MLE，与相邻单步正交化不同，展开增加推理开销，没有改变物理求解器

SCREEN_STOP / 初筛停止。开发块 0（含作废）。初筛未通过，详见双带记录

[实现](../work/innovation-research/experiments/innovation2-batch09/I15/algorithm.py) · [配置](../work/innovation-research/experiments/innovation2-batch09/I15/config.json) · [启动](../work/innovation-research/experiments/innovation2-batch09/I15/run.py) · [测试](../work/innovation-research/experiments/innovation2-batch09/I15/test.py) · [实测记录](../work/innovation-research/experiments/innovation2-batch09/I15/record.json) · [方法及来源](../work/innovation-research/experiments/innovation2-batch09/I15/README.md)。符号 Method, Method.__init__, Method.post。参考 https://arxiv.org/pdf/1912.10557。训练步数 24。


#### Batch09-I16 · 端点有向平移通量

将闭合边平移给首尾节点累加相反有向消息，当前端点读取局部净向量。定向通量与非负轴覆盖不同，正负抵消可能隐去复杂性

SCREEN_STOP / 初筛停止。开发块 0（含作废）。初筛未通过，详见双带记录

[实现](../work/innovation-research/experiments/innovation2-batch09/I16/algorithm.py) · [配置](../work/innovation-research/experiments/innovation2-batch09/I16/config.json) · [启动](../work/innovation-research/experiments/innovation2-batch09/I16/run.py) · [测试](../work/innovation-research/experiments/innovation2-batch09/I16/test.py) · [实测记录](../work/innovation-research/experiments/innovation2-batch09/I16/record.json) · [方法及来源](../work/innovation-research/experiments/innovation2-batch09/I16/README.md)。符号 Method, Method.__init__, Method.post。参考 https://arxiv.org/pdf/1704.01212。训练步数 24。


#### Batch09-I17 · 未触及节点计数

原子声明数减去已出现的端点编号集合大小，端点时向中层回写剩余覆盖。计数只估计当前覆盖缺口，不更改合法词集合，不能保证连通

SCREEN_STOP / 初筛停止。开发块 0（含作废）。更正后须合读 screening0.json 和 screening1.json，原始 record.json 作废。修正原子声明解析后重新筛查，未通过。

[实现](../work/innovation-research/experiments/innovation2-batch09/correction/I17/algorithm.py) · [配置](../work/innovation-research/experiments/innovation2-batch09/I17/config.json) · [启动](../work/innovation-research/experiments/innovation2-batch09/correction/replay.sh) · [测试](../work/innovation-research/experiments/innovation2-batch09/correction/check.py) · [实测记录](../work/innovation-research/experiments/innovation2-batch09/correction/raw/screening0.json) · [方法及来源](../work/innovation-research/experiments/innovation2-batch09/Correction.md)。符号 Method, Method.__init__, Method.post。参考 https://arxiv.org/pdf/1703.06114。训练步数 UNKNOWN。


#### Batch09-I18 · 元素同类连接密度

由两端编号回读原子声明，计算已完成边中同元素边比例并写回区间嵌入。借鉴节点属性聚合。比单点元素读取多一层关系统计，单元素体系退化

SCREEN_STOP / 诊断作废。开发块 4（含作废），六候选 → 该方法 → ，速度差 %。更正后须合读 screening0.json 和 screening1.json，原始 record.json 作废。修正原子声明解析后重新筛查，未通过。原诊断仅计资源消耗。

[实现](../work/innovation-research/experiments/innovation2-batch09/correction/I18/algorithm.py) · [配置](../work/innovation-research/experiments/innovation2-batch09/I18/config.json) · [启动](../work/innovation-research/experiments/innovation2-batch09/correction/replay.sh) · [测试](../work/innovation-research/experiments/innovation2-batch09/correction/check.py) · [实测记录](../work/innovation-research/experiments/innovation2-batch09/correction/raw/screening0.json) · [方法及来源](../work/innovation-research/experiments/innovation2-batch09/Correction.md)。符号 Method, Method.__init__, Method.post。参考 https://arxiv.org/pdf/1706.02216。训练步数 UNKNOWN。


#### Batch09-I19 · 重复行连续游程状态

闭合边后有限状态统计连续重复同一行起点的次数，最多回看四条边。事件模型提供动机。此处用连续出现而非历史总频率，不建模连续时间

SCREEN_STOP / 初筛停止。开发块 0（含作废）。初筛未通过，详见双带记录

[实现](../work/innovation-research/experiments/innovation2-batch09/I19/algorithm.py) · [配置](../work/innovation-research/experiments/innovation2-batch09/I19/config.json) · [启动](../work/innovation-research/experiments/innovation2-batch09/I19/run.py) · [测试](../work/innovation-research/experiments/innovation2-batch09/I19/test.py) · [实测记录](../work/innovation-research/experiments/innovation2-batch09/I19/record.json) · [方法及来源](../work/innovation-research/experiments/innovation2-batch09/I19/README.md)。符号 Method, Method.__init__, Method.post。参考 https://arxiv.org/pdf/2002.09291。训练步数 24。


#### Batch09-I20 · 序列化端点顺序统计

比较相邻边首端和尾端编号相对顺序，对六个升平降计数归一化后回写。使用相邻边序列的序统计，与同一边的编号差不同，依赖线性化次序

SCREEN_STOP / 初筛停止。开发块 0（含作废）。初筛未通过，详见双带记录

[实现](../work/innovation-research/experiments/innovation2-batch09/I20/algorithm.py) · [配置](../work/innovation-research/experiments/innovation2-batch09/I20/config.json) · [启动](../work/innovation-research/experiments/innovation2-batch09/I20/run.py) · [测试](../work/innovation-research/experiments/innovation2-batch09/I20/test.py) · [实测记录](../work/innovation-research/experiments/innovation2-batch09/I20/record.json) · [方法及来源](../work/innovation-research/experiments/innovation2-batch09/I20/README.md)。符号 Method, Method.__init__, Method.post。参考 https://arxiv.org/pdf/1803.02155。训练步数 24。


#### Batch10-I01 · 多层标量残差步长

以零初始化的修正标量控制前六层每一塔的整个块更新步长。保留原残差，新增系数从零学习扰动。区别于逐通道 FFN 重标定

SCREEN_STOP / 初筛停止。开发块 0（含作废）。初筛未通过，详见双带记录

[实现](../work/innovation-research/experiments/innovation2-batch10/I01/algorithm.py) · [配置](../work/innovation-research/experiments/innovation2-batch10/I01/config.json) · [启动](../work/innovation-research/experiments/innovation2-batch10/I01/run.py) · [测试](../work/innovation-research/experiments/innovation2-batch10/I01/test.py) · [实测记录](../work/innovation-research/experiments/innovation2-batch10/I01/record.json) · [方法及来源](../work/innovation-research/experiments/innovation2-batch10/I01/README.md)。符号 Method, Method.__init__, Method.post。参考 https://arxiv.org/pdf/2003.04887。训练步数 24。


#### Batch10-I02 · 可学习因子噪声适配

中层降维适配器的回投矩阵在训练中加入行列因子噪声，学习各位置噪声尺度，部署用均值。区别于输入嵌入噪声及随机适配器切换，未做强化学习

SCREEN_STOP / 初筛停止。开发块 0（含作废）。初筛未通过，详见双带记录

[实现](../work/innovation-research/experiments/innovation2-batch10/I02/algorithm.py) · [配置](../work/innovation-research/experiments/innovation2-batch10/I02/config.json) · [启动](../work/innovation-research/experiments/innovation2-batch10/I02/run.py) · [测试](../work/innovation-research/experiments/innovation2-batch10/I02/test.py) · [实测记录](../work/innovation-research/experiments/innovation2-batch10/I02/record.json) · [方法及来源](../work/innovation-research/experiments/innovation2-batch10/I02/README.md)。符号 Method, Method.__init__, Method.post。参考 https://arxiv.org/pdf/1706.10295。训练步数 24。


#### Batch10-I03 · 跨层共享非线性通道

第二至六层复用同一非线性瓶颈，以共享权重重复写回。仅绑定新增分支，区别于各层单独适配或共享随机基。调用次数增加

NOT_SELECTED / 未入选开发。开发块 0（含作废）。合格但未进入方向名额

[实现](../work/innovation-research/experiments/innovation2-batch10/I03/algorithm.py) · [配置](../work/innovation-research/experiments/innovation2-batch10/I03/config.json) · [启动](../work/innovation-research/experiments/innovation2-batch10/I03/run.py) · [测试](../work/innovation-research/experiments/innovation2-batch10/I03/test.py) · [实测记录](../work/innovation-research/experiments/innovation2-batch10/I03/record.json) · [方法及来源](../work/innovation-research/experiments/innovation2-batch10/I03/README.md)。符号 Method, Method.post。参考 https://arxiv.org/pdf/1909.11942。训练步数 24。


#### Batch10-I04 · 自值与均值校正注意力

学习第四层每头当前值和因果历史均值的带符号修正，合入注意力输出。保留原注意力路径，检验信息中心化。多算一次前缀聚合

SCREEN_STOP / 初筛停止。开发块 0（含作废）。初筛未通过，详见双带记录

[实现](../work/innovation-research/experiments/innovation2-batch10/I04/algorithm.py) · [配置](../work/innovation-research/experiments/innovation2-batch10/I04/config.json) · [启动](../work/innovation-research/experiments/innovation2-batch10/I04/run.py) · [测试](../work/innovation-research/experiments/innovation2-batch10/I04/test.py) · [实测记录](../work/innovation-research/experiments/innovation2-batch10/I04/record.json) · [方法及来源](../work/innovation-research/experiments/innovation2-batch10/I04/README.md)。符号 Method, Method.__init__, Method.mid。参考 https://arxiv.org/pdf/2311.01906。训练步数 24。


#### Batch10-I05 · 块后统计量回投

用第四层块前的均值方差校正块后输出，插值回写。受归一化位置启发，跨整块做统计匹配，不交换双塔的统计量

SCREEN_STOP / 初筛停止。开发块 0（含作废）。初筛未通过，详见双带记录

[实现](../work/innovation-research/experiments/innovation2-batch10/I05/algorithm.py) · [配置](../work/innovation-research/experiments/innovation2-batch10/I05/config.json) · [启动](../work/innovation-research/experiments/innovation2-batch10/I05/run.py) · [测试](../work/innovation-research/experiments/innovation2-batch10/I05/test.py) · [实测记录](../work/innovation-research/experiments/innovation2-batch10/I05/record.json) · [方法及来源](../work/innovation-research/experiments/innovation2-batch10/I05/README.md)。符号 Method, Method.__init__, Method.post。参考 https://arxiv.org/pdf/2002.04745。训练步数 24。


#### Batch10-I06 · 零和 QKV 低秩更新

第四层共用降维投影产生两个增量，分别加到 Q 和 K，V 减去二者之和，逐通道限制更新和为零。零和约束为本地假设，原文仅提供低秩适配原理。三种特征未必同基，不主张保持注意力分布

DEV_STOP / 开发停止。开发块 4（含作废），六候选 → 该方法 69 → 67，速度差 -3.218%。未通过 quantity,quality,rate,paired

[实现](../work/innovation-research/experiments/innovation2-batch10/I06/algorithm.py) · [配置](../work/innovation-research/experiments/innovation2-batch10/I06/config.json) · [启动](../work/innovation-research/experiments/innovation2-batch10/I06/run.py) · [测试](../work/innovation-research/experiments/innovation2-batch10/I06/test.py) · [实测记录](../work/innovation-research/experiments/innovation2-batch10/I06/record.json) · [方法及来源](../work/innovation-research/experiments/innovation2-batch10/I06/README.md)。符号 Method, Method.__init__, Method.pre。参考 https://arxiv.org/pdf/2106.09685。训练步数 24。


#### Batch10-I07 · 同语法位置内的序列去拥挤

第四层比较同一序列内间隔三的倍数且目标词不同的状态，对余弦超阈值的对惩罚。借用对比训练，不执行候选重排，不使用检索原型。异词仍可能语义近似

DEV_STOP / 开发停止。开发块 4（含作废），六候选 → 该方法 69 → 68，速度差 -2.034%。未通过 quantity,quality,rate,paired

[实现](../work/innovation-research/experiments/innovation2-batch10/I07/algorithm.py) · [配置](../work/innovation-research/experiments/innovation2-batch10/I07/config.json) · [启动](../work/innovation-research/experiments/innovation2-batch10/I07/run.py) · [测试](../work/innovation-research/experiments/innovation2-batch10/I07/test.py) · [实测记录](../work/innovation-research/experiments/innovation2-batch10/I07/record.json) · [方法及来源](../work/innovation-research/experiments/innovation2-batch10/I07/README.md)。符号 Method, Method.objective。参考 https://arxiv.org/pdf/2202.06417。训练步数 24。


#### Batch10-I08 · 输出配分稳定项反传至主干

计算有效位置 logsumexp 的平方均值，辅助约束中层适配器。借用 z-loss，在冻结读出下只训练中层，无专家路由

SCREEN_STOP / 初筛停止。开发块 0（含作废）。初筛未通过，详见双带记录

[实现](../work/innovation-research/experiments/innovation2-batch10/I08/algorithm.py) · [配置](../work/innovation-research/experiments/innovation2-batch10/I08/config.json) · [启动](../work/innovation-research/experiments/innovation2-batch10/I08/run.py) · [测试](../work/innovation-research/experiments/innovation2-batch10/I08/test.py) · [实测记录](../work/innovation-research/experiments/innovation2-batch10/I08/record.json) · [方法及来源](../work/innovation-research/experiments/innovation2-batch10/I08/README.md)。符号 Method, Method.objective。参考 https://arxiv.org/pdf/2202.08906。训练步数 24。


#### Batch10-I09 · 前后段损失差正则

训练时按监督位置一分为二，后段平均交叉熵超过停止梯度的前段才追加后段损失。本地生成过程目标，论文仅作适配器来源。不能保证消除推理偏移

SCREEN_STOP / 初筛停止。开发块 0（含作废）。初筛未通过，详见双带记录

[实现](../work/innovation-research/experiments/innovation2-batch10/I09/algorithm.py) · [配置](../work/innovation-research/experiments/innovation2-batch10/I09/config.json) · [启动](../work/innovation-research/experiments/innovation2-batch10/I09/run.py) · [测试](../work/innovation-research/experiments/innovation2-batch10/I09/test.py) · [实测记录](../work/innovation-research/experiments/innovation2-batch10/I09/record.json) · [方法及来源](../work/innovation-research/experiments/innovation2-batch10/I09/README.md)。符号 Method, Method.objective。参考 https://arxiv.org/pdf/1902.00751。训练步数 24。


#### Batch10-I10 · 跨头最近回指重建

用第六层同一条件塔两个头的历史键内积重建上一个同编号位置，因果分类损失仅反传更新第四层适配器。借用关系内积解码，目标是唯一先前位置而非无向同源分类。无辅助部署逻辑

SCREEN_STOP / 初筛停止。开发块 0（含作废）。初筛未通过，详见双带记录

[实现](../work/innovation-research/experiments/innovation2-batch10/I10/algorithm.py) · [配置](../work/innovation-research/experiments/innovation2-batch10/I10/config.json) · [启动](../work/innovation-research/experiments/innovation2-batch10/I10/run.py) · [测试](../work/innovation-research/experiments/innovation2-batch10/I10/test.py) · [实测记录](../work/innovation-research/experiments/innovation2-batch10/I10/record.json) · [方法及来源](../work/innovation-research/experiments/innovation2-batch10/I10/README.md)。符号 Method, Method.objective。参考 https://arxiv.org/pdf/1611.07308。训练步数 24。


#### Batch10-I11 · 浅层生成深层线性算子

第一层逐词生成八维通路上的八乘八矩阵，在第六层做动态线性变换。连续合成参数，不进行离散专家路由。额外小矩阵乘法可能较慢

DIAGNOSTIC_ONLY / 仅诊断。开发块 4（含作废），六候选 → 该方法 69 → 69，速度差 -0.965%。仅诊断，不允许晋级

[实现](../work/innovation-research/experiments/innovation2-batch10/I11/algorithm.py) · [配置](../work/innovation-research/experiments/innovation2-batch10/I11/config.json) · [启动](../work/innovation-research/experiments/innovation2-batch10/I11/run.py) · [测试](../work/innovation-research/experiments/innovation2-batch10/I11/test.py) · [实测记录](../work/innovation-research/experiments/innovation2-batch10/I11/record.json) · [方法及来源](../work/innovation-research/experiments/innovation2-batch10/I11/README.md)。符号 Method, Method.__init__, Method.post。参考 https://arxiv.org/pdf/1609.09106。训练步数 24。


#### Batch10-I12 · 跨深度动态限幅

第二层给第五层 FFN 残差产生八个随输入变化的对称截断阈值，软写回裁剪增量。只借鉴学习截断阈值，不量化权重。过强截断可能压制稀有事件

SCREEN_STOP / 初筛停止。开发块 0（含作废）。初筛未通过，详见双带记录

[实现](../work/innovation-research/experiments/innovation2-batch10/I12/algorithm.py) · [配置](../work/innovation-research/experiments/innovation2-batch10/I12/config.json) · [启动](../work/innovation-research/experiments/innovation2-batch10/I12/run.py) · [测试](../work/innovation-research/experiments/innovation2-batch10/I12/test.py) · [实测记录](../work/innovation-research/experiments/innovation2-batch10/I12/record.json) · [方法及来源](../work/innovation-research/experiments/innovation2-batch10/I12/README.md)。符号 Method, Method.__init__, Method.post。参考 https://arxiv.org/pdf/1805.06085。训练步数 24。


#### Batch10-I13 · 多层注意力有符号对比变换

在四层注意力消息上计算和及三个符号对比，逐项 tanh 再联合压缩投影。跨层访问借用稠密连接，非线性之前做固定变换。指标依赖头坐标的跨层对齐

SCREEN_STOP / 初筛停止。开发块 0（含作废）。初筛未通过，详见双带记录

[实现](../work/innovation-research/experiments/innovation2-batch10/I13/algorithm.py) · [配置](../work/innovation-research/experiments/innovation2-batch10/I13/config.json) · [启动](../work/innovation-research/experiments/innovation2-batch10/I13/run.py) · [测试](../work/innovation-research/experiments/innovation2-batch10/I13/test.py) · [实测记录](../work/innovation-research/experiments/innovation2-batch10/I13/record.json) · [方法及来源](../work/innovation-research/experiments/innovation2-batch10/I13/README.md)。符号 Method, Method.__init__, Method.post。参考 https://arxiv.org/pdf/1608.06993。训练步数 24。


#### Batch10-I14 · 跨塔分歧驱动深浅融合

以两层塔间逐维绝对差决定四个来源的权重，向当前塔写回与共同值的差。同时使用两塔和两个深度的分歧，区别于同层单门。分歧不等于不可靠

SCREEN_STOP / 初筛停止。开发块 0（含作废）。初筛未通过，详见双带记录

[实现](../work/innovation-research/experiments/innovation2-batch10/I14/algorithm.py) · [配置](../work/innovation-research/experiments/innovation2-batch10/I14/config.json) · [启动](../work/innovation-research/experiments/innovation2-batch10/I14/run.py) · [测试](../work/innovation-research/experiments/innovation2-batch10/I14/test.py) · [实测记录](../work/innovation-research/experiments/innovation2-batch10/I14/record.json) · [方法及来源](../work/innovation-research/experiments/innovation2-batch10/I14/README.md)。符号 Method, Method.__init__, Method.post。参考 https://arxiv.org/pdf/1702.01992。训练步数 24。


#### Batch10-I15 · 最大加法深度路径

提取五层残差路径上的逐通道增量，用带偏置最大值与原最大值的差作用于第六层。由残差路径观点提出的次序统计更新，梯度只流向获胜深度，存在饥饿风险

SCREEN_STOP / 初筛停止。开发块 0（含作废）。初筛未通过，详见双带记录

[实现](../work/innovation-research/experiments/innovation2-batch10/I15/algorithm.py) · [配置](../work/innovation-research/experiments/innovation2-batch10/I15/config.json) · [启动](../work/innovation-research/experiments/innovation2-batch10/I15/run.py) · [测试](../work/innovation-research/experiments/innovation2-batch10/I15/test.py) · [实测记录](../work/innovation-research/experiments/innovation2-batch10/I15/record.json) · [方法及来源](../work/innovation-research/experiments/innovation2-batch10/I15/README.md)。符号 Method, Method.__init__, Method.post。参考 https://arxiv.org/pdf/1603.05027。训练步数 24。


#### Batch10-I16 · 连续三平移的定向体积

在第三条闭合边起计算连续三条平移的有符号混合积类别。仅借鉴结构消息写入，以三向量的秩与手性线索替代两向量转角，不代表完整周期秩

SCREEN_STOP / 初筛停止。开发块 0（含作废）。初筛未通过，详见双带记录

[实现](../work/innovation-research/experiments/innovation2-batch10/I16/algorithm.py) · [配置](../work/innovation-research/experiments/innovation2-batch10/I16/config.json) · [启动](../work/innovation-research/experiments/innovation2-batch10/I16/run.py) · [测试](../work/innovation-research/experiments/innovation2-batch10/I16/test.py) · [实测记录](../work/innovation-research/experiments/innovation2-batch10/I16/record.json) · [方法及来源](../work/innovation-research/experiments/innovation2-batch10/I16/README.md)。符号 Method, Method.__init__, Method.post。参考 https://arxiv.org/pdf/1704.01212。训练步数 24。


#### Batch10-I17 · 前缀分量起始事件

对闭合边统计两端全新与单端全新的事件，累计后向第四层回写。以邻域是否出现定义扩张过程，不追踪真实连通分量数量，不修改 C2

SCREEN_STOP / 初筛停止。开发块 0（含作废）。初筛未通过，详见双带记录

[实现](../work/innovation-research/experiments/innovation2-batch10/I17/algorithm.py) · [配置](../work/innovation-research/experiments/innovation2-batch10/I17/config.json) · [启动](../work/innovation-research/experiments/innovation2-batch10/I17/run.py) · [测试](../work/innovation-research/experiments/innovation2-batch10/I17/test.py) · [实测记录](../work/innovation-research/experiments/innovation2-batch10/I17/record.json) · [方法及来源](../work/innovation-research/experiments/innovation2-batch10/I17/README.md)。符号 Method, Method.__init__, Method.post。参考 https://arxiv.org/pdf/1706.02216。训练步数 24。


#### Batch10-I18 · 最长重复后缀记忆

按因果位置比对当前长度一到三的后缀是否曾经出现，将最长匹配级别写入第四层。匹配长度是本地前缀特征，不复制后继词，不重生成后缀

SCREEN_STOP / 初筛停止。开发块 0（含作废）。初筛未通过，详见双带记录

[实现](../work/innovation-research/experiments/innovation2-batch10/I18/algorithm.py) · [配置](../work/innovation-research/experiments/innovation2-batch10/I18/config.json) · [启动](../work/innovation-research/experiments/innovation2-batch10/I18/run.py) · [测试](../work/innovation-research/experiments/innovation2-batch10/I18/test.py) · [实测记录](../work/innovation-research/experiments/innovation2-batch10/I18/record.json) · [方法及来源](../work/innovation-research/experiments/innovation2-batch10/I18/README.md)。符号 Method, Method.__init__, Method.post。参考 https://arxiv.org/pdf/1706.03762。训练步数 24。


#### Batch10-I19 · 声明元素丰富度

按元素词表计算声明种类数和原子数的比值、种类数与规模，对当前端点提供组成上下文。无固定偏移，排除对称标记。仅条件统计，单一组成内部没有独立变化

DIAGNOSTIC_ONLY / 仅诊断。开发块 4（含作废），六候选 → 该方法 69 → 69，速度差 -7.668%。仅诊断，不允许晋级

[实现](../work/innovation-research/experiments/innovation2-batch10/I19/algorithm.py) · [配置](../work/innovation-research/experiments/innovation2-batch10/I19/config.json) · [启动](../work/innovation-research/experiments/innovation2-batch10/I19/run.py) · [测试](../work/innovation-research/experiments/innovation2-batch10/I19/test.py) · [实测记录](../work/innovation-research/experiments/innovation2-batch10/I19/record.json) · [方法及来源](../work/innovation-research/experiments/innovation2-batch10/I19/README.md)。符号 Method, Method.__init__, Method.post。参考 https://arxiv.org/pdf/1703.06114。训练步数 24。


#### Batch10-I20 · 分轴符号翻转过程

每个轴回溯上次非零平移，累积方向反转比例和观测稀疏度，写入第六层。只借用事件历史的思路，按轴跳过零事件，区别于相邻平移夹角

SCREEN_STOP / 初筛停止。开发块 0（含作废）。初筛未通过，详见双带记录

[实现](../work/innovation-research/experiments/innovation2-batch10/I20/algorithm.py) · [配置](../work/innovation-research/experiments/innovation2-batch10/I20/config.json) · [启动](../work/innovation-research/experiments/innovation2-batch10/I20/run.py) · [测试](../work/innovation-research/experiments/innovation2-batch10/I20/test.py) · [实测记录](../work/innovation-research/experiments/innovation2-batch10/I20/record.json) · [方法及来源](../work/innovation-research/experiments/innovation2-batch10/I20/README.md)。符号 Method, Method.__init__, Method.post。参考 https://arxiv.org/pdf/2002.09291。训练步数 24。


#### Batch11-I01 · 六路固定掩码的瓶颈网络

在第 4 层为六路抽取六张瓶颈单元可见表，每条全序列沿用一次固定抽样。借鉴时间一致 dropout，未改变注意力允许边。与训练时随机失活后推理取平均不同

SCREEN_STOP / 初筛停止。开发块 0（含作废）。初筛未通过，详见双带记录

[实现](../work/innovation-research/experiments/innovation2-batch11/I01/algorithm.py) · [配置](../work/innovation-research/experiments/innovation2-batch11/I01/config.json) · [启动](../work/innovation-research/experiments/innovation2-batch11/I01/run.py) · [测试](../work/innovation-research/experiments/innovation2-batch11/I01/test.py) · [实测记录](../work/innovation-research/experiments/innovation2-batch11/I01/record.json) · [方法及来源](../work/innovation-research/experiments/innovation2-batch11/I01/README.md)。符号 Method, Method.__init__, Method.post。参考 https://arxiv.org/pdf/1512.05287。训练步数 24。


#### Batch11-I02 · 批内秩一权值集成

在第 4 层对每路 V 的投影输入、输出设置专属因子，隐式形成六个共享权重的成员。六个成员各负责一个提议，不额外采样也不平均词分布

SCREEN_STOP / 初筛停止。开发块 0（含作废）。初筛未通过，详见双带记录

[实现](../work/innovation-research/experiments/innovation2-batch11/I02/algorithm.py) · [配置](../work/innovation-research/experiments/innovation2-batch11/I02/config.json) · [启动](../work/innovation-research/experiments/innovation2-batch11/I02/run.py) · [测试](../work/innovation-research/experiments/innovation2-batch11/I02/test.py) · [实测记录](../work/innovation-research/experiments/innovation2-batch11/I02/record.json) · [方法及来源](../work/innovation-research/experiments/innovation2-batch11/I02/README.md)。符号 Method, Method.__init__, Method.pre。参考 https://arxiv.org/pdf/2002.06715。训练步数 24。


#### Batch11-I03 · 反向配对的隐变量

第三层以三个向量及对应反向量构成六种生成全程共享的隐变量。原文参考条件自回归思想，反向配对由本地设计。层内扰动和为零不代表概率不变

SCREEN_STOP / 初筛停止。开发块 0（含作废）。初筛未通过，详见双带记录

[实现](../work/innovation-research/experiments/innovation2-batch11/I03/algorithm.py) · [配置](../work/innovation-research/experiments/innovation2-batch11/I03/config.json) · [启动](../work/innovation-research/experiments/innovation2-batch11/I03/run.py) · [测试](../work/innovation-research/experiments/innovation2-batch11/I03/test.py) · [实测记录](../work/innovation-research/experiments/innovation2-batch11/I03/record.json) · [方法及来源](../work/innovation-research/experiments/innovation2-batch11/I03/README.md)。符号 Method, Method.__init__, Method.post。参考 https://arxiv.org/pdf/1606.05328。训练步数 24。


#### Batch11-I04 · 软路由与生成分支绑定

在第 4 层计算六维路由分布，每路只拿对应的分量控制同一个值函数。不是前批浅层四选二专家，分工依赖预定成员身份，未稀疏化计算

DEV_STOP / 开发停止。开发块 4（含作废），六候选 → 该方法 76 → 76，速度差 -0.244%。未通过 quantity,rate,paired

[实现](../work/innovation-research/experiments/innovation2-batch11/I04/algorithm.py) · [配置](../work/innovation-research/experiments/innovation2-batch11/I04/config.json) · [启动](../work/innovation-research/experiments/innovation2-batch11/I04/run.py) · [测试](../work/innovation-research/experiments/innovation2-batch11/I04/test.py) · [实测记录](../work/innovation-research/experiments/innovation2-batch11/I04/record.json) · [方法及来源](../work/innovation-research/experiments/innovation2-batch11/I04/README.md)。符号 Method, Method.__init__, Method.post。参考 https://arxiv.org/pdf/1701.06538。训练步数 24。


#### Batch11-I05 · 按成员重接注意力头

第四层以成员号循环重接各头输出，按头学习重接路径与原输出的插值。参考头的可替代性，未删头。与通用投影不同，候选使用不同通路

SCREEN_STOP / 初筛停止。开发块 0（含作废）。初筛未通过，详见双带记录

[实现](../work/innovation-research/experiments/innovation2-batch11/I05/algorithm.py) · [配置](../work/innovation-research/experiments/innovation2-batch11/I05/config.json) · [启动](../work/innovation-research/experiments/innovation2-batch11/I05/run.py) · [测试](../work/innovation-research/experiments/innovation2-batch11/I05/test.py) · [实测记录](../work/innovation-research/experiments/innovation2-batch11/I05/record.json) · [方法及来源](../work/innovation-research/experiments/innovation2-batch11/I05/README.md)。符号 Method, Method.__init__, Method.mid。参考 https://arxiv.org/pdf/1905.10650。训练步数 24。


#### Batch11-I06 · 瓶颈高斯扰动与尺度先验

固定六组标准噪声，第四层预测隐向量叠加可学习尺度噪声，训练约束尺度偏离单位高斯的代价。借鉴变分噪声思想，未估计完整权重后验。固定噪声避免每步重抽

SCREEN_STOP / 初筛停止。开发块 0（含作废）。初筛未通过，详见双带记录

[实现](../work/innovation-research/experiments/innovation2-batch11/I06/algorithm.py) · [配置](../work/innovation-research/experiments/innovation2-batch11/I06/config.json) · [启动](../work/innovation-research/experiments/innovation2-batch11/I06/run.py) · [测试](../work/innovation-research/experiments/innovation2-batch11/I06/test.py) · [实测记录](../work/innovation-research/experiments/innovation2-batch11/I06/record.json) · [方法及来源](../work/innovation-research/experiments/innovation2-batch11/I06/README.md)。符号 Method, Method.__init__, Method.post, Method.objective。参考 https://arxiv.org/pdf/1505.05424。训练步数 24。


#### Batch11-I07 · 通路间距保持目标

对同一条件向量的六种潜码干预，鼓励瓶颈回写距离与码间距成比例。在中层条件位置估计响应，无对抗网络，无额外生成。分支差异可能被后层抵消

SCREEN_STOP / 初筛停止。开发块 0（含作废）。初筛未通过，详见双带记录

[实现](../work/innovation-research/experiments/innovation2-batch11/I07/algorithm.py) · [配置](../work/innovation-research/experiments/innovation2-batch11/I07/config.json) · [启动](../work/innovation-research/experiments/innovation2-batch11/I07/run.py) · [测试](../work/innovation-research/experiments/innovation2-batch11/I07/test.py) · [实测记录](../work/innovation-research/experiments/innovation2-batch11/I07/record.json) · [方法及来源](../work/innovation-research/experiments/innovation2-batch11/I07/README.md)。符号 Method, Method.__init__, Method.post, Method.objective。参考 https://arxiv.org/pdf/1903.05628。训练步数 24。


#### Batch11-I08 · 深层恢复早期分支身份

第四层注入学习向量，第六层用池化状态恢复通路编号，部署移去预测头。候选号独立于真值，和真实结构模式条件化不同，可能只记住身份

NOT_SELECTED / 未入选开发。开发块 0（含作废）。合格但未进入方向名额

[实现](../work/innovation-research/experiments/innovation2-batch11/I08/algorithm.py) · [配置](../work/innovation-research/experiments/innovation2-batch11/I08/config.json) · [启动](../work/innovation-research/experiments/innovation2-batch11/I08/run.py) · [测试](../work/innovation-research/experiments/innovation2-batch11/I08/test.py) · [实测记录](../work/innovation-research/experiments/innovation2-batch11/I08/record.json) · [方法及来源](../work/innovation-research/experiments/innovation2-batch11/I08/README.md)。符号 Method, Method.__init__, Method.post, Method.objective。参考 https://arxiv.org/pdf/1606.03657。训练步数 24。


#### Batch11-I09 · 分支更新体积正则

通过中心化通道尺度经共同投影后得到六个向量，在训练中最大化正则化 Gram 行列式。只借用行列式度量，无候选事后筛选，无增加槽。矩阵满秩也不保证 3D 唯一

SCREEN_STOP / 初筛停止。开发块 0（含作废）。初筛未通过，详见双带记录

[实现](../work/innovation-research/experiments/innovation2-batch11/I09/algorithm.py) · [配置](../work/innovation-research/experiments/innovation2-batch11/I09/config.json) · [启动](../work/innovation-research/experiments/innovation2-batch11/I09/run.py) · [测试](../work/innovation-research/experiments/innovation2-batch11/I09/test.py) · [实测记录](../work/innovation-research/experiments/innovation2-batch11/I09/record.json) · [方法及来源](../work/innovation-research/experiments/innovation2-batch11/I09/README.md)。符号 Method, Method.__init__, Method.post, Method.objective。参考 https://arxiv.org/pdf/1207.6083。训练步数 24。


#### Batch11-I10 · 反事实平均表示约束

同一激活下计算六个偏置分支平均响应，使其接近停止梯度的无偏置表示。只在单层内计算平均，避免六次完整生成。该局部一致性为自拟约束，可能压制探索

DEV_STOP / 开发停止。开发块 4（含作废），六候选 → 该方法 76 → 75，速度差 -1.811%。未通过 quantity,quality,rate,paired

[实现](../work/innovation-research/experiments/innovation2-batch11/I10/algorithm.py) · [配置](../work/innovation-research/experiments/innovation2-batch11/I10/config.json) · [启动](../work/innovation-research/experiments/innovation2-batch11/I10/run.py) · [测试](../work/innovation-research/experiments/innovation2-batch11/I10/test.py) · [实测记录](../work/innovation-research/experiments/innovation2-batch11/I10/record.json) · [方法及来源](../work/innovation-research/experiments/innovation2-batch11/I10/README.md)。符号 Method, Method.__init__, Method.post, Method.objective。参考 https://arxiv.org/pdf/1506.02142。训练步数 24。


#### Batch11-I11 · 按候选分派不同层直连

第七层按候选索引从前六层中各接入一个指定来源，经共享瓶颈回写。与拼接所有深度不同，每路拥有唯一来源深度，仍执行所有块

SCREEN_STOP / 初筛停止。开发块 0（含作废）。初筛未通过，详见双带记录

[实现](../work/innovation-research/experiments/innovation2-batch11/I11/algorithm.py) · [配置](../work/innovation-research/experiments/innovation2-batch11/I11/config.json) · [启动](../work/innovation-research/experiments/innovation2-batch11/I11/run.py) · [测试](../work/innovation-research/experiments/innovation2-batch11/I11/test.py) · [实测记录](../work/innovation-research/experiments/innovation2-batch11/I11/record.json) · [方法及来源](../work/innovation-research/experiments/innovation2-batch11/I11/README.md)。符号 Method, Method.__init__, Method.post。参考 https://arxiv.org/pdf/1608.06993。训练步数 24。


#### Batch11-I12 · 非线性路径曲率残差

比较第一层和末段投影的激活插值与插值后激活，六条路径在不同内插点取差。借用残差捷径观点，曲率项为自拟。首尾通路差值为零，作为抑制过度修改的锚点

SCREEN_STOP / 初筛停止。开发块 0（含作废）。初筛未通过，详见双带记录

[实现](../work/innovation-research/experiments/innovation2-batch11/I12/algorithm.py) · [配置](../work/innovation-research/experiments/innovation2-batch11/I12/config.json) · [启动](../work/innovation-research/experiments/innovation2-batch11/I12/run.py) · [测试](../work/innovation-research/experiments/innovation2-batch11/I12/test.py) · [实测记录](../work/innovation-research/experiments/innovation2-batch11/I12/record.json) · [方法及来源](../work/innovation-research/experiments/innovation2-batch11/I12/README.md)。符号 Method, Method.__init__, Method.post。参考 https://arxiv.org/pdf/1603.05027。训练步数 24。


#### Batch11-I13 · 分支限定的跨塔读写

第六层读取本塔或另一塔的第二层，前后三条分支拥有不同连接图。改变来源而非只改变系数，未读取另一候选的未来信息，只有两类连接布局

DIAGNOSTIC_ONLY / 仅诊断。开发块 4（含作废），六候选 → 该方法 76 → 75，速度差 -1.497%。仅诊断，不允许晋级

[实现](../work/innovation-research/experiments/innovation2-batch11/I13/algorithm.py) · [配置](../work/innovation-research/experiments/innovation2-batch11/I13/config.json) · [启动](../work/innovation-research/experiments/innovation2-batch11/I13/run.py) · [测试](../work/innovation-research/experiments/innovation2-batch11/I13/test.py) · [实测记录](../work/innovation-research/experiments/innovation2-batch11/I13/record.json) · [方法及来源](../work/innovation-research/experiments/innovation2-batch11/I13/README.md)。符号 Method, Method.__init__, Method.post。参考 https://arxiv.org/pdf/1702.01992。训练步数 24。


#### Batch11-I14 · 深度正弦基分工

第五个历史层之前的状态在低维投影后按六个固定深度频率读出。原文提供正弦基动机，未改词位置编码。第六频率与低频方向可能相关

SCREEN_STOP / 初筛停止。开发块 0（含作废）。初筛未通过，详见双带记录

[实现](../work/innovation-research/experiments/innovation2-batch11/I14/algorithm.py) · [配置](../work/innovation-research/experiments/innovation2-batch11/I14/config.json) · [启动](../work/innovation-research/experiments/innovation2-batch11/I14/run.py) · [测试](../work/innovation-research/experiments/innovation2-batch11/I14/test.py) · [实测记录](../work/innovation-research/experiments/innovation2-batch11/I14/record.json) · [方法及来源](../work/innovation-research/experiments/innovation2-batch11/I14/README.md)。符号 Method, Method.__init__, Method.post。参考 https://arxiv.org/pdf/1706.03762。训练步数 24。


#### Batch11-I15 · 方向相似度分位读取

以当前状态和前六层残差增量夹角生成权重，让部分通路关注相近增量、部分关注相反增量。比较增量方向而非原始状态打分，各通路采用同一集合上的不同方向投影

SCREEN_STOP / 初筛停止。开发块 0（含作废）。初筛未通过，详见双带记录

[实现](../work/innovation-research/experiments/innovation2-batch11/I15/algorithm.py) · [配置](../work/innovation-research/experiments/innovation2-batch11/I15/config.json) · [启动](../work/innovation-research/experiments/innovation2-batch11/I15/run.py) · [测试](../work/innovation-research/experiments/innovation2-batch11/I15/test.py) · [实测记录](../work/innovation-research/experiments/innovation2-batch11/I15/record.json) · [方法及来源](../work/innovation-research/experiments/innovation2-batch11/I15/README.md)。符号 Method, Method.__init__, Method.post。参考 https://arxiv.org/pdf/2603.15031。训练步数 24。


#### Batch11-I16 · 边相位轮转状态

每完成一条边推进一次状态机，每条通路有不同初始相位，使用共享状态表写入。参考分组时标，不训练新的局部模型，不进行未来边数分类

SCREEN_STOP / 初筛停止。开发块 0（含作废）。初筛未通过，详见双带记录

[实现](../work/innovation-research/experiments/innovation2-batch11/I16/algorithm.py) · [配置](../work/innovation-research/experiments/innovation2-batch11/I16/config.json) · [启动](../work/innovation-research/experiments/innovation2-batch11/I16/run.py) · [测试](../work/innovation-research/experiments/innovation2-batch11/I16/test.py) · [实测记录](../work/innovation-research/experiments/innovation2-batch11/I16/record.json) · [方法及来源](../work/innovation-research/experiments/innovation2-batch11/I16/README.md)。符号 Method, Method.__init__, Method.post。参考 https://arxiv.org/pdf/2305.07185。训练步数 24。


#### Batch11-I17 · 有向平移轴各路专属观测

按正负与三个方向统计历史平移，中心化后每路只读取其对应方向的偏离量。使用不同部分观测，不改动候选间的词权重，缺少端点信息

SCREEN_STOP / 初筛停止。开发块 0（含作废）。初筛未通过，详见双带记录

[实现](../work/innovation-research/experiments/innovation2-batch11/I17/algorithm.py) · [配置](../work/innovation-research/experiments/innovation2-batch11/I17/config.json) · [启动](../work/innovation-research/experiments/innovation2-batch11/I17/run.py) · [测试](../work/innovation-research/experiments/innovation2-batch11/I17/test.py) · [实测记录](../work/innovation-research/experiments/innovation2-batch11/I17/record.json) · [方法及来源](../work/innovation-research/experiments/innovation2-batch11/I17/README.md)。符号 Method, Method.__init__, Method.post。参考 https://arxiv.org/pdf/1703.06114。训练步数 24。


#### Batch11-I18 · 多时间跨度的角色回读

六路分别读取不同时间间隔的历史值，用当前词角色逐通道调制该值。与固定一步移位和同时求和不同，长跨度起初无历史可用

DIAGNOSTIC_ONLY / 仅诊断。开发块 4（含作废），六候选 → 该方法 76 → 75，速度差 -4.908%。仅诊断，不允许晋级

[实现](../work/innovation-research/experiments/innovation2-batch11/I18/algorithm.py) · [配置](../work/innovation-research/experiments/innovation2-batch11/I18/config.json) · [启动](../work/innovation-research/experiments/innovation2-batch11/I18/run.py) · [测试](../work/innovation-research/experiments/innovation2-batch11/I18/test.py) · [实测记录](../work/innovation-research/experiments/innovation2-batch11/I18/record.json) · [方法及来源](../work/innovation-research/experiments/innovation2-batch11/I18/README.md)。符号 Method, Method.__init__, Method.post。参考 https://arxiv.org/pdf/1609.03499。训练步数 24。


#### Batch11-I19 · 按分支绑定原子锚点

通过元素词表取出有序节点，六路按各自编号循环选定源原子，在深层读其浅层值。不改变声明次序，区别于按当前端点回读。节点少时部分候选共用锚点

SCREEN_STOP / 初筛停止。开发块 0（含作废）。初筛未通过，详见双带记录

[实现](../work/innovation-research/experiments/innovation2-batch11/I19/algorithm.py) · [配置](../work/innovation-research/experiments/innovation2-batch11/I19/config.json) · [启动](../work/innovation-research/experiments/innovation2-batch11/I19/run.py) · [测试](../work/innovation-research/experiments/innovation2-batch11/I19/test.py) · [实测记录](../work/innovation-research/experiments/innovation2-batch11/I19/record.json) · [方法及来源](../work/innovation-research/experiments/innovation2-batch11/I19/README.md)。符号 Method, Method.__init__, Method.post。参考 https://arxiv.org/pdf/1704.01212。训练步数 24。


#### Batch11-I20 · 六个坐标系下的前缀表示

对平移向量作累积，每路使用一种轴置换并减去三轴均值，共用线性映射。只变换内部观测，不变换输入图或最终结构。高对称前缀可能没有差异

SCREEN_STOP / 初筛停止。开发块 0（含作废）。初筛未通过，详见双带记录

[实现](../work/innovation-research/experiments/innovation2-batch11/I20/algorithm.py) · [配置](../work/innovation-research/experiments/innovation2-batch11/I20/config.json) · [启动](../work/innovation-research/experiments/innovation2-batch11/I20/run.py) · [测试](../work/innovation-research/experiments/innovation2-batch11/I20/test.py) · [实测记录](../work/innovation-research/experiments/innovation2-batch11/I20/record.json) · [方法及来源](../work/innovation-research/experiments/innovation2-batch11/I20/README.md)。符号 Method, Method.__init__, Method.post。参考 https://arxiv.org/pdf/1703.06114。训练步数 24。
