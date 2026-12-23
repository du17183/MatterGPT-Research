# P376–P380：M01 C2-State-Driven Two-Step Marginal Supervision 训练与生成验证

# 一、项目目标

项目根目录：

@PROJECT_ROOT@/

研究主题：

Structure-aware Multi-Token Prediction for Constrained Autoregressive Crystal Generation。

中文：

面向结构化自回归晶体生成的约束状态感知多 Token 预测方法。

基础系统：

MatterGPT + SLICES + C2 + D4。

本轮核心研究：

**M01：C2 状态驱动的两步边缘监督（C2-State-Driven Two-Step Marginal Supervision）。**

研究目标：

在普通 Multi-Token Prediction（MTP）的基础上，利用 C2 动态状态和合法 Token 分支，构造未来两步 Token 的边缘概率分布，将普通硬标签多步预测改进为结构约束感知的概率监督。

本轮需要完成：

1. M01 分层概率正确性验证。
2. Teacher 分支计算成本验证。
3. MLE、K2、合法集合监督和 M01 四臂公平训练。
4. C0/C2 自由生成。
5. 实际 CIF 重建和结构评价。
6. 最终判断 M01 是否值得成为论文第二创新点。

本轮不要求完全原创。

允许在已有 MTP、知识蒸馏和约束生成方法基础上进行改进。

但必须明确：

- 已有方法解决什么问题。
- M01 增加了什么机制。
- 为什么 C2 分支边缘监督可能更有效。
- 是否有独立生成收益。
- 是否值得继续进行多 Seed 确认。

---

# 二、论文研究框架永久冻结

## 2.1 第一创新点

C2：基于动态周期拓扑状态的自回归约束解码算法。

永久保留。

不允许修改 C2。

不允许通过修改 C2 让 M01 获得虚假收益。

## 2.2 系统模块

D4：质量过滤与 MaxMin 候选选择。

保留为系统模块。

## 2.3 历史工程优化

保留：

- D01：保序根路径共享。
- 有序 FP64 批量差分。
- 其他已经通过验证的工程优化。

不能将这些已有收益重复归因于 M01。

## 2.4 本轮研究范围

只研究 M01 及其必要的公平对照。

不同时开展新的 20 项算法搜索。

不修改 MatterGPT 的 Tokenizer。

不修改原始 C2。

不解封 P146 Final 的 160 个封存组成。

---

# 三、历史 MTP 证据必须继承

首先读取：

@PROJECT_ROOT@/experiments/P371_P375_historical_mtp_reassessment/

重点文件：

- P373_MTP_Historical_Audit.md
- P373_P45_Results.csv
- P373_P86_Results.csv
- P373_P88_FixedCoverage_Analysis.md
- P373_P89_Seed_Analysis.md
- P373_MTP_Architecture_Comparison.md
- P373_MTP_Loss_Analysis.md
- P373_MTP_Gradient_Analysis.md
- P373_MTP_Token_Exposure.csv
- P373_MTP_New_Research_Opportunities.md
- P375_MTP_Final_Assessment.md
- P375_Experiment_Roadmap.md

实际路径必须经过文件系统核验。

## 3.1 K2 Parallel MTP

P46 同曝光三 Seed：

K2 相对基线的 C2 合理唯一 CIF 产出提高：

+9.67 个百分点。

95% CI：

[+4.64, +14.69]。

说明 K2 是有实际生成收益的强基线。

但 P83 等训练时间比较：

+0.33 个百分点。

95% CI：

[-28.46, +29.13]。

说明 K2 的等时间收益仍然不确定。

因此：

**K2 必须作为 M01 的核心强基线，而不是作为已经解决问题的方法。**

## 3.2 K3

历史结果：

K3 的 NLL 更好，但合理唯一 CIF 产出没有继续提高。

本轮需要关注：

- 预测距离增加是否降低辅助监督质量。
- 不同未来位置是否存在梯度冲突。
- 额外训练计算是否值得。
- 预测头是否过度学习容易的未来 Token。

不得重新重复 K3 原始实验。

## 3.3 EA1

历史事件交换方法表现较弱。

必须保留失败结论，不能把简单事件交换改名为 M01。

M01 的新增机制应是：

**沿 C2 合法状态转移对多个第一步分支进行概率边缘化，再构造第二步监督分布。**

## 3.4 AdaMTP 和 FixedCoverage

历史优势没有跨 Seed 稳定维持。

本轮不能直接重复普通预测距离调度或曝光均衡。

如果需要引入自适应分支数，必须明确其与历史方法的区别。

## 3.5 SATFormer 和 MegaEMA

历史增量尚未获得充分支持。

本轮不重新研究它们。

## 3.6 P375 的 M01 初始机制结果

16 个真实前缀：

- Top-4 分支保留概率质量平均达到 99.07%。
- 最大 TV 误差为 0.00435。
- 当前所有样本都处于第二端点引用相位。

这是初步机制证据。

不能将其解释为 M01 已经通过完整 C2 状态空间验证。

---

# 四、M01 的数学定义

本阶段必须先恢复 P375 的真实实现，再冻结正式算法定义。

## 4.1 C2 状态与第一步合法分支

给定当前状态：

s_t。

C2 当前合法 Token 集合：

A(s_t)。

冻结的 Teacher MatterGPT 在 C2 条件下的第一步概率分布：

p_T(v | s_t)。

满足：

v ∈ A(s_t)。

对于每个合法第一步 Token v，执行原生 C2 状态转移：

s_{t+1}^{(v)} = T(s_t,v)。

在新状态中计算第二步合法 Token 分布：

p_T(u | s_{t+1}^{(v)})。

## 4.2 两步边缘分布

定义：

q_2(u | s_t)
=
Σ_{v∈A(s_t)}
p_T(v | s_t)
p_T(u | T(s_t,v))。

其中：

- v：第一步合法 Token。
- u：第二步 Token。
- T：原生 C2 状态转移。
- p_T：冻结 Teacher 的合法条件概率分布。

注意：

不同第一步分支可能对应不同的第二步合法集合。

因此 q_2 的支持集是各分支第二步合法集合的并集。

定义：

A_2(s_t)
=
∪_{v∈A(s_t)} A(T(s_t,v))。

最终 q_2 必须是归一化概率分布。

不得把不同分支的第二步概率直接相加而忽略第一步分支概率权重。

## 4.3 Top-K 分支近似

当完整枚举成本较高时，允许使用 Top-K 第一分支近似。

设保留分支集合：

V_K(s_t)。

保留概率质量：

M_K(s_t)
=
Σ_{v∈V_K(s_t)}p_T(v|s_t)。

对于截断分布，必须明确是否进行重新归一化。

不得静默丢弃未覆盖概率质量。

必须报告：

- 保留概率质量。
- 遗漏概率质量。
- 近似分布 TV。
- KL。
- Top-1 一致率。
- Top-K 一致率。

对于精确枚举可行的状态，使用完整枚举作为参考。

对于高分支数状态，研究自适应 K。

建议预注册：

目标遗漏概率质量不超过 1%。

最大分支数上限根据真实计算预算确定。

如果达到最大 K 后仍不能满足误差要求，标记该状态为高成本或近似失败。

不能通过改变阈值隐藏失败。

## 4.4 M01 Student 监督

保留原始 MatterGPT Backbone。

按照历史 K2 的真实预测头实现，增加或复用第二步预测头。

Student 在时刻 t 输出：

p_S^{(2)}(u | h_t)。

M01 的核心损失：

L_M01
=
L_MLE
+
λ KL(q_2 || p_S^{(2)})。

其中：

- L_MLE：正常下一 Token 监督。
- q_2：Teacher 的 C2 两步边缘分布。
- p_S^{(2)}：Student 第二步预测分布。
- λ：辅助损失权重。

学生第二步输出使用 A_2(s_t) 作为监督支持集。

如果历史 MTP 结构采用不同的预测头或损失定义，必须沿用真实 K2 架构，只修改监督目标，不得为了让 M01 获得优势而额外增加不公平的模型容量。

## 4.5 Teacher 冻结

第一轮使用冻结的 MatterGPT Teacher。

Teacher：

- 不反向传播。
- 不更新权重。
- 使用固定 Checkpoint。
- 使用原始 C2。
- 使用固定采样与概率计算协议。

所有实验臂使用同一初始 MatterGPT Checkpoint。

Teacher 标签必须记录：

- Checkpoint Hash。
- C2 版本。
- Tokenizer Hash。
- 分支枚举协议。
- Top-K。
- 温度。
- 数值精度。

不能让不同实验臂使用不同 Teacher。

---

# 五、P376：M01 分层概率正确性验证

本阶段以 CPU 为主，不启动模型训练。

## 5.1 数据来源

从已认证的训练结构和合法 C2 生成轨迹中提取真实前缀。

必须确认：

- 结构身份。
- 原始序列。
- 当前 Token。
- C2 状态。
- 合法 Token 集合。
- 剩余节点预算。
- 当前生成位置。

不能将同一个结构的多个等价 SLICES 表示当成独立结构。

不能使用 P146 Final 的封存组成。

## 5.2 分层状态覆盖

原先 16 个前缀全部处于第二端点引用相位。

本轮必须扩大覆盖。

根据真实 C2 状态定义实际语义阶段：

1. 节点声明。
2. 第一端点引用。
3. 第二端点引用。
4. 周期平移标签。
5. 周期边闭合。
6. EOS 允许或禁止状态。
7. 其他实际存在的语义状态。

不能人为增加原始 C2 不存在的阶段。

每种状态还要按以下维度分层：

- 合法 Token 数量。
- 第一分支概率熵。
- 第二步分支数量。
- 剩余节点预算。
- 已有周期边数量。
- 周期秩。
- 多重边。
- 自镜像边。
- 结构复杂度。

建议目标：

至少 512 个真实前缀。

尽量覆盖至少 100 个不同结构等价类。

每个语义阶段尽可能至少包含 50 个前缀。

如果实际数据不足，使用全部可用数据，并明确报告覆盖缺口。

## 5.3 精确概率参考

对于可行状态，完整枚举所有第一步合法分支和第二步合法分布。

计算：

q_2^{exact}。

然后比较：

- Top-1。
- Top-2。
- Top-4。
- Top-8。
- Adaptive Top-K。

主要指标：

1. First-Branch Retained Mass。
2. Second-Step TV。
3. KL Divergence。
4. Top-1 Agreement。
5. Top-K Agreement。
6. Gold Second-Token Mass。
7. 分支数。
8. 每个前缀计算时间。

必须报告不同语义阶段的结果，不能只报告总体平均值。

## 5.4 重点检查

A. Top-4 是否在所有语义阶段均保持较高质量？

B. 高熵状态是否需要更多分支？

C. 不同结构复杂度是否需要不同 K？

D. 第一分支的概率质量是否足以代表第二步分布？

E. M01 边缘分布是否会显著降低真实 Gold Token 的概率？

F. M01 是否引入与真实数据序列分布不一致的监督？

特别是 F：

必须统计：

- q_2 对真实第二 Token 的概率质量。
- q_2 的熵。
- 与 Gold Path 条件分布的差异。
- 不同分支对边缘分布的贡献。

不能只证明概率近似准确，而忽略监督目标是否适合训练。

## 5.5 P376 放行条件

至少满足：

- 精确参考可复现。
- 状态转移无错误。
- 概率分布正确归一化。
- 近似误差在预注册范围内。
- 高分支状态具有明确的成本处理方案。
- Gold Token 概率质量没有不可接受的退化。
- 不存在严重的状态类别偏差。

如果 Top-K 近似只在第二端点相位有效，不允许直接进入全量训练。

必须先解决覆盖问题。

## 5.6 P376 输出

- P376_Prefix_Manifest.csv
- P376_C2_State_Coverage.csv
- P376_Exact_Marginal_Reference.csv
- P376_TopK_Retained_Mass.csv
- P376_TV_KL_Results.csv
- P376_Gold_Token_Mass.csv
- P376_Adaptive_K_Analysis.md
- P376_Probability_Cost_Analysis.md
- P376_GO_STOP_Decision.md

---

# 六、P377：Teacher 计算成本与标签生成效率

本阶段判断 M01 是否值得训练。

这是非常重要的成本门。

## 6.1 计算成本来源

M01 Teacher 标签生成涉及：

1. 当前前缀的第一步前向。
2. 第一分支概率计算。
3. C2 状态转移。
4. 每个保留分支的第二步前向。
5. 第二步合法 Mask。
6. 分布边缘化。
7. Top-K 截断。
8. 标签存储。

必须分别计时。

## 6.2 对照方案

T0：普通 K2 硬标签，不生成额外 Teacher 标签。

T1：完整两步分支枚举。

T2：固定 Top-4。

T3：固定 Top-8。

T4：Adaptive Top-K。

T5：Batch Branch Evaluation。

T6：离线 Teacher Label Cache。

## 6.3 必须测量

- Teacher Forward 次数。
- C2 状态转移次数。
- 每个前缀的分支数。
- Teacher 标签生成时间。
- CPU 时间。
- GPU 时间。
- 显存峰值。
- 标签存储大小。
- 标签读取时间。
- 缓存命中率。

## 6.4 离线与在线成本

必须区分：

A. 在线计算 Teacher 标签。

B. 离线预计算 Teacher 标签。

C. 离线预计算并缓存。

离线方法必须计入整个数据集的 Teacher 标签生成成本。

不能只报告 Student 训练速度。

## 6.5 训练成本摊销

如果 Teacher 标签可以跨多个训练 Epoch 重复使用，分别报告：

- 单 Epoch 成本。
- 完整训练成本。
- Teacher 标签预计算成本。
- 标签存储成本。
- 多 Epoch 摊销成本。

不能把预计算成本忽略。

## 6.6 Teacher 标签复用

只有当前缀、模型 Checkpoint、C2 状态和概率参数完全一致时才允许精确复用。

不能使用不准确的近似 Hash 进行缓存命中。

## 6.7 P377 放行条件

至少明确：

1. Teacher 标签成本可接受。
2. 标签生成能够批量化或离线化。
3. 内存和存储可承受。
4. 相对 K2 有合理的训练成本预期。
5. 不需要对每个训练 Epoch 重新进行昂贵枚举。

如果 M01 的 Teacher 成本过高：

先研究更合理的分支近似或标签预计算方案。

不要直接启动大规模训练。

## 6.8 P377 输出

- P377_Teacher_Compute_Profile.csv
- P377_Branch_Forward_Count.csv
- P377_TopK_Comparison.csv
- P377_Batch_Evaluation_Results.csv
- P377_Teacher_Cache_Results.csv
- P377_Label_Storage.csv
- P377_Amortized_Training_Cost.md
- P377_GO_STOP_Decision.md

---

# 七、P378：M01 单 Seed 公平训练对照

只有 P376 和 P377 通过后才进入本阶段。

如果任何一个前置门没有通过，标记 CONDITIONAL_GO 或 STOP，并保留证据。

不得强行训练。

## 7.1 四个核心实验臂

B0：普通 MLE。

B1：硬标签 K2 Parallel MTP。

B2：仅合法集合监督。

B3：M01 两步边缘监督。

### B0：普通 MLE

使用原始 MatterGPT MLE 训练目标。

保持原始 Backbone。

如果需要为公平比较保留未使用的 MTP 头，必须明确记录。

### B1：硬标签 K2

沿用 P46 最有效的 K2 实现。

必须读取真实历史源码。

不能自行实现一个不同版本后称为原始 K2。

### B2：仅合法集合监督

作为机制对照。

沿真实 Gold Path：

1. 执行真实第一 Token。
2. 得到真实下一步 C2 状态。
3. 使用该状态下的合法第二 Token 集合。
4. 对真实第二 Token 进行硬标签监督。

不对其他第一步分支进行边缘化。

该对照用于隔离：

仅仅引入 C2 合法集合信息的收益。

与 M01 对多个第一步合法分支进行概率边缘化的收益。

如果历史已有完全相同的实现，沿用历史实现并记录。

### B3：M01

采用 P376/P377 最终确定的分支近似和两步边缘监督。

核心 Loss：

L = L_MLE + λ L_Marginal。

其中：

L_Marginal = KL(q_2 || p_S^{(2)})。

必须报告 λ 的具体值。

## 7.2 训练初始化

四个实验臂使用：

- 同一 MatterGPT 初始化 Checkpoint。
- 相同 Tokenizer。
- 相同训练数据。
- 相同数据顺序（允许确定性复现）。
- 相同优化器类型。
- 相同基础学习率策略。
- 相同 Batch Size。
- 相同训练数据过滤。
- 相同训练验证划分。

M01 的 Teacher 固定。

所有训练数据必须来自允许使用的训练划分。

不能使用独立测试目标生成 Teacher 标签后再用于训练。

## 7.3 损失权重选择

λ 只能在验证集上选择。

建议预注册少量候选：

0.1、0.25、0.5、1.0。

不能根据独立生成测试结果调整 λ。

必须记录不同 λ 的：

- MTP Loss。
- MLE Loss。
- 梯度范数。
- Backbone 梯度贡献。
- 训练稳定性。
- 验证表现。

## 7.4 公平训练协议

必须分别进行两种比较。

### 协议 A：等 Token 曝光

所有实验臂使用相同：

- 训练样本。
- Token 数量。
- 有效训练位置。
- 数据顺序。
- 训练 Epoch。

报告：

- 实际 GPU 时间。
- FLOPs 估算。
- Optimizer Updates。
- Token Exposure。

### 协议 B：等计算预算

设置相同总训练预算。

至少比较：

- MLE。
- K2。
- M01。

允许不同实验臂处理的 Token 数量不同。

报告：

- GPU Wall Clock。
- 实际训练步数。
- Token Exposure。
- 估算 FLOPs。
- 最终验证结果。

不能只用等训练步数声称公平。

P46 与 P83 的历史结果已经说明，等 Token 曝光和等训练时间可能得到不同结论。

## 7.5 训练诊断

记录：

- MLE Loss。
- MTP Loss。
- Marginal Loss。
- 验证 NLL。
- Gradient Norm。
- 梯度夹角。
- 梯度冲突。
- 每个预测头的梯度贡献。
- 训练吞吐。
- GPU 时间。
- 显存峰值。

特别研究：

M01 是否改善共享 Backbone 的表示学习？

M01 是否只是提高第二预测头的 Loss 表现？

M01 是否导致第一步预测质量下降？

## 7.6 Checkpoint 保存

每个实验臂保存：

- 最佳验证 Checkpoint。
- 最终 Checkpoint。
- 训练日志。
- 优化器状态。
- Scheduler 状态。
- Seed。
- 配置。
- SHA256。

不得只保留验证集最好的结果而删除最终权重。

## 7.7 P378 输出

- P378_Training_Protocol.md
- P378_Training_Results.csv
- P378_Validation_Results.csv
- P378_Loss_Curves.csv
- P378_Gradient_Analysis.csv
- P378_Compute_Cost.csv
- P378_Checkpoint_Registry.csv
- P378_GO_STOP_Decision.md

---

# 八、P379：C0/C2 自由生成与 CIF 评价

这是本轮最重要的实际收益验证。

不能只根据训练 Loss 决定 M01 是否有效。

## 8.1 实验模型

使用 P378 的四个实验臂：

- MLE。
- K2。
- 合法集合监督。
- M01。

每个模型使用预先选定的最佳验证 Checkpoint。

不能根据测试生成结果重新选择 Checkpoint。

## 8.2 生成条件

每个实验臂：

C0：原始无约束解码。

C2：动态周期拓扑约束解码。

C0 和 C2 使用完全相同的模型权重。

保持：

- 采样温度。
- Top-p。
- 最大 Token 预算。
- EOS 规则。
- 请求条件。
- 目标组成或条件。
- 随机数种子。

C0 使用原始无约束生成协议。

C2 使用冻结的原始 C2。

不能为 M01 单独调整温度或采样参数。

## 8.3 生成请求规模

建议：

每个实验臂在 C0 和 C2 下分别至少 96 条请求。

四个实验臂：

4 × 2 × 96 = 768 条请求。

尽可能使用至少 96 个独立目标。

如果目标数量不足，按真实可用目标分层，并明确统计单位。

每个实验臂使用完全相同的配对请求。

请求级采样 Seed 必须成对匹配。

如果每个目标产生多个候选，统计时必须考虑目标内相关性。

## 8.4 生成质量评价

主要指标：

1. RAW 合理 CIF 率。
2. RAW 合理唯一 CIF 率。
3. SLICES 合法率。
4. C2 合法率。
5. CIF 重建成功率。
6. 结构重复率。
7. Novelty。

辅助指标：

- 形成能代理命中率。
- 带隙代理命中率。
- 双属性代理命中率。
- 结构多样性。
- Token 数量。
- 平均生成长度。
- Token/s。
- 每个成功 CIF 的平均成本。

所有失败请求必须计入分母。

不能只统计成功重建的 CIF。

ALIGNN 等评价器只能称为代理评价。

不得将代理命中描述为 DFT 物理验证。

## 8.5 D4 次级评价

主要结果不使用 D4 筛选。

额外建立相同候选池：

所有模型生成相同数量的候选。

统一执行 D4。

比较：

- D4 后合理唯一 CIF。
- D4 后结构距离。
- D4 后属性命中。
- D4 计算成本。

D4 只能作为次级系统结果。

不能用 D4 的候选筛选掩盖 M01 原始生成质量的差异。

## 8.6 配对统计

对每个模型与基线：

计算：

- M01 vs MLE。
- M01 vs K2。
- M01 vs 合法集合监督。

分别报告 C0 和 C2。

使用目标级配对 Bootstrap 计算 95% CI。

不能把多个 Token 或同一目标下多个结构当成完全独立的样本。

## 8.7 P379 输出

- P379_Generation_Manifest.csv
- P379_C0_Generation_Results.csv
- P379_C2_Generation_Results.csv
- P379_RAW_Quality.csv
- P379_Unique_Structure_Results.csv
- P379_Property_Proxy_Results.csv
- P379_D4_Secondary_Results.csv
- P379_Paired_Effects.csv
- P379_Generation_Cost.csv
- P379_GO_STOP_Decision.md

---

# 九、P380：M01 最终裁决

本阶段综合 P376–P379。

## 9.1 三道核心门槛

### 第一关：分布机制

必须确认：

- M01 两步边缘分布定义正确。
- C2 分支状态转移正确。
- Top-K 近似可靠。
- 训练标签没有明显偏离真实序列分布。
- 不同 C2 语义阶段均有足够覆盖。

### 第二关：训练成本

必须确认：

- Teacher 标签成本可接受。
- M01 训练成本可解释。
- 与 K2 的等 Token 和等计算预算比较完整。
- 训练稳定。
- 不依赖异常增加的计算资源制造收益。

### 第三关：生成收益

主要判断：

M01 是否在 C2 条件下超过：

- 普通 MLE。
- K2 Parallel MTP。
- 仅合法集合监督。

建议主要终点：

C2 下 RAW 合理唯一 CIF 率。

建议正向门槛：

相对 K2 至少提高 3 个百分点，且配对 95% CI 支持正向收益。

同时质量护栏通过。

如果实际样本量不足以验证 3pp，标记 INCONCLUSIVE，不得直接 STOP。

## 9.2 结果分类

GO：

机制、成本和生成收益均通过。

CONDITIONAL_GO：

机制通过，存在正向生成信号，但需要多 Seed 确认。

INCONCLUSIVE：

样本量不足、区间较宽或结果不确定。

ENGINEERING_ONLY：

方法有效，但只是教师标签计算或训练工程优化，没有独立算法增量。

STOP：

M01 相对强基线没有收益，且没有合理改进空间。

DATA_BLOCKED：

缺少足够的合法训练前缀或独立目标。

BUDGET_LIMITED：

资源不足，不能完成实验。

## 9.3 三 Seed 正式确认

只有满足以下条件才启动：

1. P376 通过。
2. P377 通过。
3. P378 有稳定训练表现。
4. P379 出现明确正向生成收益。
5. Teacher 成本可接受。

正式三 Seed 使用独立随机初始化或规定的训练 Seed。

不能将同一个训练模型的三个推理 Seed 视为三个训练 Seed。

三 Seed 训练必须有独立训练记录。

如果本轮 GPU 预算不足，先完成协议和资源估算，不得自动超预算。

## 9.4 P380 论文建议

第一创新点：

C2 动态周期拓扑约束解码。

第二创新点：

只有通过验证的 M01 才能正式写入。

D4：

候选选择系统模块。

D01：

工程优化。

有序 FP64 批量差分：

工程优化。

如果 M01 失败：

重新从 P372 历史重开清单中选择下一条研究线。

不需要重新开始寻找完全陌生的技术。

---

# 十、资源预算

建议本轮 GPU 预算上限：

8 GPU·h。

| 阶段 | GPU·h |
|---|---:|
| P376 分布验证 | 0 |
| P377 Teacher 成本 | 1 |
| P378 单 Seed 训练 | 5 |
| P379 自由生成 | 1 |
| P380 统计与裁决 | 0 |
| 预留 | 1 |
| 合计 | 8 |

预算是上限，不要求使用完。

正式启动 P378 前必须估算训练成本。

如果四臂单 Seed 训练无法在预算内完成：

先缩小开发训练规模，保留完整对照结构。

不得擅自取消 K2 强基线。

不得将少量训练步数的结果描述为正式确认。

如果 8 GPU·h 不足，标记 BUDGET_LIMITED，并提交后续所需资源。

不得抢占共享 GPU。

不得杀死其他进程。

正式 GPU 性能测试尽量在独占卡上执行。

P376/P377 优先 CPU 和离线计算。

---

# 十一、数据、模型和文件管理

## 11.1 独立数据划分

训练、验证、开发生成和独立确认必须分开。

按照：

- 结构等价类。
- 组成。
- 周期图。
- 原始 SLICES。
- 属性目标。

进行分组。

同一个晶体的不同 SLICES 等价表示不能跨训练与测试集合。

P146 Final 的 160 个组成永久封存。

## 11.2 Checkpoint 管理

所有模型记录：

- 初始 Checkpoint Hash。
- Teacher Hash。
- Student Checkpoint Hash。
- Tokenizer Hash。
- C2 版本。
- 训练配置。
- Seed。
- Optimizer。
- Scheduler。
- Token Exposure。
- FLOPs。
- GPU Time。

## 11.3 不允许

- 修改 C2。
- 修改原始 Tokenizer。
- 修改 P96。
- 使用独立测试目标生成训练标签。
- 根据测试结果选择 λ。
- 根据测试结果修改 Top-K。
- 只报告成功 CIF。
- 隐藏失败请求。
- 用代理指标替代物理验证。
- 伪造训练结果。
- 覆盖历史文件。

---

# 十二、实验目录与最终交付

项目目录：

@PROJECT_ROOT@/experiments/P376_P380_m01_two_step_marginal_supervision/

如果已经存在，使用新的唯一目录，不覆盖历史文件。

子目录：

P376_stratified_probability_validation/

P377_teacher_computation_cost/

P378_single_seed_training/

P379_free_generation_evaluation/

P380_final_decision/

最终交付：

1. P380_README.md
2. P380_M01_Algorithm_Definition.md
3. P380_C2_State_Coverage.csv
4. P380_Teacher_Distribution_Results.csv
5. P380_TopK_Retention_Results.csv
6. P380_TV_KL_Results.csv
7. P380_Gold_Token_Mass.csv
8. P380_Teacher_Compute_Cost.csv
9. P380_Teacher_Cache_Analysis.md
10. P380_Training_Protocol.md
11. P380_Training_Results.csv
12. P380_Validation_Results.csv
13. P380_Gradient_Analysis.csv
14. P380_Checkpoint_Registry.csv
15. P380_C0_Generation_Results.csv
16. P380_C2_Generation_Results.csv
17. P380_RAW_Quality_Results.csv
18. P380_Unique_Structure_Results.csv
19. P380_Property_Proxy_Results.csv
20. P380_D4_Secondary_Results.csv
21. P380_Paired_Effects.csv
22. P380_Compute_Cost_Summary.md
23. P380_Literature_Novelty_Audit.md
24. P380_Claim_Evidence_Matrix.md
25. P380_Second_Contribution_Recommendation.md
26. P380_GO_STOP_Decision.md
27. P380_Next_Research_Directions.csv
28. SHA256SUMS

必须保留：

- Teacher 标签。
- 分支枚举日志。
- C2 状态记录。
- 原始前缀。
- 训练源码。
- 训练配置。
- Checkpoint。
- 生成请求。
- 原始 Token 序列。
- CIF。
- 失败记录。
- 统计脚本。
- 资源台账。

所有 SHA256 必须校验。

---

# 十三、执行纪律

1. C2 永远作为第一创新点。
2. D4 继续作为系统模块。
3. M01 是待验证候选，不得预先认定成功。
4. K2 必须作为强基线。
5. 必须区分 K2 Parallel MTP 和 Fixed-K2。
6. 不重复 P45、P86、P88、P89 的原始实验。
7. 不将普通软标签蒸馏直接包装为原创。
8. 不将普通 MTP 改名为 M01。
9. 不把 Teacher 分支计算成本隐藏在训练之外。
10. 不把训练 Loss 改善等同于生成质量改善。
11. 不把等 Token 曝光等同于等计算预算。
12. 不把 C0 和 C2 结果混合报告。
13. 不使用 D4 掩盖 RAW 生成差异。
14. 不把 ALIGNN 代理命中描述成 DFT 结果。
15. 不把单 Seed 结果描述为稳定收益。
16. 不使用封存测试数据调参。
17. 不修改 C2。
18. 不允许预算超支。
19. 未运行的实验标记 NOT_RUN。
20. 数据不足标记 DATA_BLOCKED。
21. 资源不足标记 BUDGET_LIMITED。
22. 一个阶段失败后，仍然完成其余可以独立完成的阶段。
23. 不为了满足论文要求强行认定第二创新点。

---

# 十四、立即开始执行

第一步：

读取 P373 的 MTP 原始源码、训练日志和 K2 Checkpoint。

第二步：

读取 P375 的 M01 CPU 原型，确认真实数学实现。

第三步：

完成 P376，扩展不同 C2 语义阶段的真实前缀，验证两步边缘分布和 Top-K 近似。

第四步：

完成 P377，测量 Teacher 分支前向、标签生成、批量计算和缓存成本。

第五步：

只有前两关通过，才执行 P378 四臂单 Seed 训练。

第六步：

完成 P379，进行 C0/C2 配对自由生成和真实 CIF 重建。

第七步：

完成 P380，明确 M01 是否具有独立生成收益。

第八步：

如果 M01 通过 Pilot，制定三 Seed 正式确认方案。

如果 M01 失败，从 P372 的历史重开方向中选择下一条路线。

不需要每个小实验结束后等待人工确认。

但不得越过前置质量门和资源预算。

**最终目标：将普通 K2 Parallel MTP 深化为利用 C2 动态合法分支的两步概率边缘监督算法，证明它是否能够在相同训练计算预算下改善 MatterGPT 的结构化自由生成质量，并形成有明确新增贡献和实际收益的论文第二创新点。**