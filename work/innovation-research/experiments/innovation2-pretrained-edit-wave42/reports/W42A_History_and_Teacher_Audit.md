# W42-A 历史与冻结教师审计

索引读入 P 系列、Q 系列及 W01–W41 的 2,384 份历史报告，176 个目录出现修复、重采样、后缀、缓存或编辑相关证据。保留实际命中、报告哈希和关键原文。索引命中包括研究计划和未证假设，各项运行状态仍按原报告。Q02–Q06 是 Q01 的门控暂停阶段，未发现各自独立的已执行结果。[历史索引](../raw/history-index.json)

| 对照 | 曾经验证的机制 | 与 W42 的差别 |
|---|---|---|
| P39 | 固定父前缀、共享 prefill、分支生成新后缀，计入发现父前缀和计算预算 | W42 从完整候选的现有原位 KV 回到一个内部边，只生成三个动作，整段原后缀文本保留。[P39 协议](../../../archive/project/experiments/P39_eos_boundary_branching/config/prereg.md) |
| P61-C | 冻结 MDLM 的可写槽扩散补全与局部约束修复，锁定节点、EOS 和固定位置。最终 STOP | W42 使用冻结的因果 MatterGPT 完整边三步预测，缓存来自原四条候选，在 C2 和 native 后评估主动生成的图差异。[P61-C 判定](../../../archive/project/experiments/P61C_structure_constrained_joint_denoising/reports/P61C_decision.md) |
| P268–P290 / P398 | 原生拒绝或自然失败的末部周期标签修复与完整重抽。原方法保留后缀并对少量标签作枚举或随机改动，P398 等预算对强修复对照结果 INCONCLUSIVE | W42 对 EOS 完整候选主动编辑一个内侧整边，同时预测端点与平移。退化时保留同一槽的原候选，全程不重抽，采用在原有 lane 上的零拷贝因果缓存视图。[原生修复协议](../../../archive/project/experiments/P268_P290_constrained_generation_second_contribution/manifests/native_repair_addendum.md) · [P398 判定](../../../archive/project/experiments/P396_P400_final_second_contribution_validation/P398_counterexample_recovery_confirmation/P398_GO_STOP_Decision.md) |
| Q01 / Q07 | 固定候选池 Oracle、冻结评估及无训练采样对照，历史 STOP | Q01 的 161→165 仅适用于其事后已完整评分的池。W42 不合并两批机会，也不提高正式槽数。[Q01 报告目录](../../innovation2-q01-oracle/reports) |
| W01 | 从已选重复候选中交换两条周期边的平移，同一槽内替换。正式 3/6 组通过，STOP | W42 使用冻结模型预测端点和平移，A4 比较同一教师候选池的一槽有限干预，编辑仍须经 native 与图键判据。[W01 正式判定](../../innovation2-cross-wave1/reports/Formal_Decision.md) |
| W37 / W40 | 对活跃分支从 donor 移植四条边，重算改后前缀 KV，再允许后缀续写。W40 STOP | W42 在完成独立四候选后对完备图编辑，不使用 donor，不调用改后前缀 prefill，不生成新后缀。CPU 直接核验零拷贝正向等价。[W37 复现](../../innovation2-cross-wave37/reports/Reproduction.md) · [W40 判定](../../innovation2-cross-wave40/reports/W40D_GO_STOP_Decision.md) |
| W41 | 外置双向编辑器做端到端四加二。冻结 MatterGPT 教师只用于恢复和 850 条真实图的事后验证，尚未用教师跑开发 B3 对照 | W42 做真实四加二因果教师对照与在相同池上隔离 A4，保留原 W41 checkpoint 作为 A2。[W41 训练与对照](../../innovation2-graph-edit-wave41/reports/W41E_Training_Report.md) |

## W41 的 54.98% 怎样得到

- 用 9301 checkpoint。输入是人工掩码位置之前的真实源 SLICES、形成能和晶系。论文训练数据版本关系仍以 Q09 为准，冻结 MatterGPT 对这些 CIF 的预训练曝光尚未完全认证。
- 选择原图的边位置，并只给该位置前的完整序列。真实端点、平移和后缀未输入。三次 dense 前向在当前 C2 合法词元中贪心生成，排除 EOS。合成测试允许恢复原边，563/1,024 是恢复标签命中数。
- W41 对 850 条已生成的真实候选另用新颖边规则。这个旧基准在所选端点的排除集合为空时允许回退到原合法平移，实测原生合法 848、图键变化 846，未启动 B3。离线 dense 计时和这两个图级数字都不能代表 W42 结构交付。
- W42 持续硬排除原边的两个取向和已出现边，在无候选时直接走一次失败回退。CPU 可验证实质增量为原 lane 的因果前缀读写隔离、无复制再预填、保留原后缀，以及独立阶段测量 A3/A4。已检索相邻实验中未找到同时具备这些机制且执行同预算端到端教师对照的记录。该结论的范围限于本地索引。[W41 教师源码](../../innovation2-graph-edit-wave41/src/benchmark.py)
