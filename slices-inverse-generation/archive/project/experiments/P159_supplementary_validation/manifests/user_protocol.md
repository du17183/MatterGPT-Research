# P159-S：PEAR-Transformer 补充实验与第二创新点最终放行

## Equal-Compute BPE、Compression-Matched BPE、Periodic Event Factorization Ablation & H20 End-to-End Validation

---

# 一、总体研究目标

当前硕士论文：

《基于深度学习的材料逆向生成研究》

学科：计算机科学与技术。

项目根目录：

@PROJECT_ROOT@/

第一创新点：

**A1/C2：基于动态周期拓扑状态的 SLICES 自回归约束解码算法。**

第二创新点候选：

**PEAR-Transformer：Periodic Event-based Autoregressive Transformer，基于周期结构事件编码的高效自回归 Transformer。**

当前完整系统：

MLE + C2 + D4。

D4 保持冻结，作为质量约束多样性选择模块。

## 1.1 P159 已完成的实验事实

P159 已经完成：

- 24,324 条序列无损恢复。
- 350 万次原始 Token 转移验证。
- C2 兼容性验证。
- 256 个组成的独立质量复验。
- 8,192 条生成请求。
- 同一解码器 CPU 重放。
- 完整 CPU 重建流水线初步计时。

关键结果：

| 指标 | BPE | N07 |
|---|---:|---:|
| 4,096 条请求模型解码时间 | 218.67 s | 58.59 s |
| 模型解码时间变化 | — | −73.21% |
| 端到端合格唯一 CIF 吞吐 | 18.48/min | 21.71/min |

端到端吞吐相对提高 17.48%，但只有一轮测量，且两臂静态批包装版本略有差异。

质量结果：

| 指标 | N07 相对 BPE | 同时 95% CI |
|---|---:|---:|
| RAW 合理 CIF 率 | −1.46pp | [−4.90,+2.02]pp |
| D4 双属性代理命中率 | −1.30pp | [−5.47,+2.99]pp |
| D4 同组成结构距离 | +5.37% | [−11.28%,+25.35%] |

目前不能确认质量非劣，也没有证实超过预设门槛的质量退化。

实际 H20 GPU 性能尚未验证。

实际训练预算公平性尚未验证。

近等压缩率 BPE 尚未建立。

事件内部三个字段的独立训练消融尚未完成。

因此 P159 的裁决保持 INCONCLUSIVE。

## 1.2 本阶段唯一目标

通过四项补充实验，判断：

1. N07 的计算收益是否来自周期结构语义编码，而非普通 Token 压缩。
2. N07 是否能够在等实际训练预算下保持生成质量。
3. 三字段依次条件预测是否具有独立算法增量。
4. N07 是否在 H20 上具有可复现的模型侧加速。
5. N07 是否具有可复现的完整端到端系统收益。
6. 是否具备进入 P160 三 Seed 正式确认的资格。

不新增其他算法。

不重新开展 N07-H 混合粒度路由。

不重新开展 N08 推测解码。

不修改 C2、D4。

不解封旧 Final 确认目标。

---

# 二、历史实验与文件审计

首先读取：

@PROJECT_ROOT@/experiments/P159_periodic_event_transformer_confirmation/

重点文件：

- P159_README.md
- P159_Quality_Noninferiority_Report.md
- P159_GO_STOP_Decision.md
- P159_CPU_Reconstruction_Bottleneck.md
- P159E_model_inference_efficiency/P159E_Full_Panel_Replay_Report.md
- P159_Compute_Cost_Summary.md
- P159_Algorithm_Complexity_Derivation.md
- P159 原始 BPE 源码。
- P159 原始 N07 源码。
- Tokenizer 配置。
- 训练配置。
- 模型权重。
- 生成结果。
- 计时原始日志。
- CPU 重建记录。
- SHA256SUMS。

同时核查：

P153：

@PROJECT_ROOT@/experiments/P147_P153_next_generation_algorithm_discovery/

P158：

@PROJECT_ROOT@/experiments/P154_P158_high_potential_refinement/

P115–P116：

历史最终系统与独立泛化实验。

不得覆盖历史实验。

新实验必须建立独立目录。

---

# 三、P159-S0：统一实验身份与公平性协议

这是全部补充实验的前置阶段。

## 3.1 冻结组件

以下保持完全不变：

- 原始 C2 状态机。
- 原始动态端点引用。
- 原始合法 Token 集合。
- 原始结构闭合预算。
- 原始 EOS 控制。
- 原始 SLICES 到 CIF 重建。
- 原始结构等价判断。
- 原始 D4。
- 原始属性代理评价器。
- 原始目标属性容差。

BPE 和 N07 允许拥有不同 Tokenizer 与预测头，但不能修改结构合法性标准。

## 3.2 模型身份认证

对每个模型记录：

- Model ID。
- Checkpoint 路径。
- SHA256。
- Tokenizer SHA256。
- Vocabulary 大小。
- Transformer 层数。
- Hidden Size。
- Attention Head。
- FFN Dimension。
- 总参数量。
- 可训练参数量。
- Embedding 参数量。
- 输出头参数量。
- 训练 Seed。
- 数据版本。
- 初始化来源。

特别检查：

BPE 和 N07 是否使用了不同预训练初始化。

如果不同，必须明确记录。

不能将初始化差异误认为 Tokenizer 的独立收益。

## 3.3 统一计算口径

所有训练对照同时记录：

A. 原始结构样本曝光数。

B. 原始 SLICES Token 曝光数。

C. 模型实际输入 Token 数。

D. 主干前向次数。

E. 主干反向次数。

F. 实际训练 FLOPs。

G. GPU·h。

H. 优化器更新次数。

I. 验证 Checkpoint。

不能只以训练步数相同认定训练公平。

也不能只以压缩后 Token 数相同认定训练公平。

## 3.4 随机数控制

所有对照使用：

- 相同目标集合。
- 相同原始结构数据。
- 配对训练 Seed。
- 配对推理 RNG。
- 相同解码参数。
- 相同 C2。
- 相同 D4。

随机数派生不得依赖方法名称。

不同 Tokenizer 的输出序列不同是正常现象，不要求逐 Token 相同。

## 3.5 数据泄漏检查

Tokenizer 训练、BPE 词表构建和任何学习型压缩参数，只能使用训练数据。

验证集不得参与 Tokenizer 学习。

测试集不得参与：

- Vocabulary 构建。
- 合并规则选择。
- 模型训练。
- Checkpoint 选择。
- 压缩率调参。

旧 160 个 Final 组成继续封存。

P159 已使用的 256 个组成只能用于历史发现集分析，不能重新宣称为全新确认集。

---

# 四、P159-S1：等实际训练预算 BPE 对照

## 4.1 研究问题

此前 N07 与 BPE 的质量差异，是否受到实际训练计算量不同的影响？

本阶段建立：

**Equal-Compute BPE vs N07。**

核心假设：

如果两种表示在相同原始结构曝光量和相近训练 FLOPs 下进行训练，N07 能否仍然保持生成质量，同时保留解码效率优势？

## 4.2 训练对照

至少建立：

| 编号 | 方法 | 作用 |
|---|---|---|
| E0 | 原始 BPE | 历史参照 |
| E1 | 等预算继续训练 BPE | 公平训练对照 |
| E2 | N07 固定周期事件编码 | 新算法 |
| E3 | 训练预算匹配的 N07 | 复核新算法 |

如果历史模型初始化不一致，优先重新建立匹配初始化的训练对照。

禁止使用充分训练的 N07 对比未经充分训练的 BPE。

## 4.3 初始化公平性

首先确认两种 Tokenizer 是否可以使用同一个原始模型初始化。

如果原始词表不同：

不能直接复制不对应的 Embedding 行。

允许研究：

- 可认证的 Token Embedding 映射。
- 子 Token Embedding 初始化。
- 共享 Transformer 主干初始化。
- 新增事件 Embedding 初始化。

但是必须记录映射规则。

如果不存在可靠映射：

建立两组实验：

A. 可比的迁移初始化实验。

B. 相同初始化分布下的独立训练实验。

两组结果分开报告。

不得将不同初始化设置混合解释为同一个实验。

## 4.4 训练预算匹配

主要比较：

- 相同原始结构样本曝光量。
- 相同有效训练 FLOPs。

建议实际训练 FLOPs 匹配误差不超过 ±5%。

同时记录：

- 原始结构数量。
- 原始 SLICES Token 数。
- 模型输入 Token 数。
- Forward FLOPs。
- Backward FLOPs。
- Optimizer FLOPs。
- GPU 实际耗时。

FLOPs 必须通过实际模型结构或可信 profiler 估计。

不能仅通过 Token 长度平方估计全部训练成本。

如果无法同时匹配结构曝光和 FLOPs：

分别开展两个比较。

不能将两个目标混为一个公平性结论。

## 4.5 训练学习曲线

保存：

- 初始 Checkpoint。
- 早期 Checkpoint。
- 中期 Checkpoint。
- 验证最优 Checkpoint。
- 预算上限 Checkpoint。

具体更新数由实际训练吞吐确定。

重点记录：

- 训练 Loss。
- 验证 Loss。
- 结构合法率。
- RAW 合理 CIF 率。
- 属性代理命中。
- 序列长度。
- 生成失败率。

不能仅根据 Teacher Forcing NLL 选择最终 Checkpoint。

不同 Tokenizer 的 per-token NLL 不直接比较。

应使用统一原始结构级指标和可比的结构序列概率指标。

## 4.6 训练预算充分性

本阶段必须确认：

BPE 是否已经达到合理收敛。

N07 是否已经达到合理收敛。

如果某一模型仍明显在学习，不允许仅因为预算达到预设步数就宣称充分训练。

如果达到预算上限仍未收敛：

标记 BUDGET_LIMITED。

不能将预算不足解释为算法无效。

## 4.7 训练 Seed

本阶段优先使用至少两个配对训练 Seed 进行筛选。

如果 16 GPU·h 内无法完成：

可以先执行一个配对 Seed 的训练公平性 Pilot。

但只有一个 Seed 的结果不能作为最终算法正式确认。

P160 仍需独立三 Seed。

## 4.8 评价

训练层：

- 训练 FLOPs。
- 实际训练耗时。
- GPU 利用率。
- 峰值显存。
- 达到相同验证质量所需计算量。

生成层：

- RAW 合理 CIF 率。
- RAW 唯一有效结构率。
- 联合属性代理命中。
- 合格唯一结构数量。
- 结构距离。

系统层：

- C2 合法性。
- D4 最终质量。
- 生成成本。

输出：

- P159S1_Equal_Compute_Training.csv
- P159S1_Training_Learning_Curves.csv
- P159S1_Initialization_Audit.md
- P159S1_Training_Fairness_Report.md
- P159S1_GO_STOP_Decision.md

---

# 五、P159-S2：近等压缩率 BPE 对照

## 5.1 研究问题

N07 相对原始 BPE 的优势，究竟来自：

A. 普通 Token 压缩。

B. 周期结构语义编码。

C. 周期边事件的因子化预测机制。

必须将这三种因素尽可能分离。

## 5.2 构建 Compression-Matched BPE

在训练集上单独训练普通 BPE。

通过调整：

- Merge 数量。
- Vocabulary 大小。
- 合并规则。

使 BPE 的序列压缩率尽可能接近 N07。

压缩率定义：

r = L_encoded / L_original。

其中：

L_encoded 为编码后的模型输入 Token 数。

L_original 为相同原始 SLICES 的 Token 数。

至少比较：

- 平均压缩率。
- P50。
- P95。
- P99。
- 不同原子数量。
- 不同周期边数量。
- 不同事件复杂度。

## 5.3 压缩匹配标准

建议：

平均压缩率差异不超过 ±2%。

P95 长度差异不超过 ±5%。

如果无法同时满足：

选择最接近的 BPE 配置。

报告实际压缩率差异。

不得为了达到压缩匹配而使用测试集调节 BPE 词表。

## 5.4 Vocabulary 与参数量

必须报告：

- BPE Vocabulary 大小。
- N07 Event Vocabulary 大小。
- Embedding 参数量。
- 输出头参数量。
- Transformer 总参数量。
- 总可训练参数量。

近等压缩率不等于参数量相同。

如果参数量存在明显差异，建立额外参数匹配对照，或者明确将参数量差异列为研究限制。

不得通过随意增加无用参数强行制造参数量相等。

## 5.5 核心对照

| 编号 | 方法 |
|---|---|
| C0 | 原始 BPE |
| C1 | 近等压缩率 BPE |
| C2 | 固定周期事件 N07 |
| C3 | 必要时增加相近参数量 BPE |

其中：

C1 vs C2 是本阶段最重要的比较。

如果 N07 只比原始 BPE 快，却没有超过近等压缩率 BPE，则不能把全部收益归因于周期结构语义。

## 5.6 质量与计算效率

同时报告：

- 序列压缩率。
- 模型主干调用次数。
- 模型解码时间。
- 生成合理率。
- 结构多样性。
- 最终 D4 输出质量。
- 训练计算成本。
- 端到端计算成本。

绘制：

压缩率—合理率曲线。

压缩率—模型解码耗时曲线。

压缩率—合格唯一结构吞吐曲线。

判断 N07 是否位于合理的质量—效率 Pareto 前沿。

## 5.7 裁决

如果 N07 与近等压缩率 BPE：

- 质量相当。
- 解码成本相当。
- 生成步骤相当。

则周期语义编码的独立收益尚未证实。

如果 N07 在相近压缩率下具有更少主干调用、更好的结构质量或更低实际成本，才有独立机制增量证据。

输出：

- P159S2_Compression_Matching.csv
- P159S2_Vocabulary_Comparison.csv
- P159S2_Compression_Quality_Pareto.csv
- P159S2_BPE_vs_Event_Results.md
- P159S2_GO_STOP_Decision.md

---

# 六、P159-S3：三个事件字段的条件预测机制消融

## 6.1 研究问题

N07 的实际算法特点之一是：

**固定周期边事件内部三个字段依次条件预测。**

必须验证这种依次条件预测是否具有独立贡献。

不能仅因为事件表示减少了序列长度，就直接将其作为完整算法创新。

## 6.2 首先审计实际三个字段

从 N07 源码读取三个字段的真实定义。

禁止预先假定字段含义。

记录：

- 字段名称。
- 数据类型。
- Vocabulary。
- 合法取值。
- 预测头。
- 条件输入。
- C2 对应状态。
- 真实生成顺序。
- 字段依赖关系。

例如，如果真实实现包含端点、端点和周期平移字段，则按实际代码记录。

如果实际字段定义不同，使用真实定义。

## 6.3 联合概率分解

设三个字段为：

f1、f2、f3。

N07 完整模型：

p(e|h) =
p(f1|h)
p(f2|h,f1)
p(f3|h,f1,f2)。

其中 h 为当前 Transformer Hidden State。

需要检查每个字段的条件依赖是否真实存在。

不能只在源码中看到字段顺序，就默认模型一定学会了条件关系。

## 6.4 消融模型

至少比较：

A0：完整依次条件预测。

A1：三个字段独立预测。

p(e|h)=p(f1|h)p(f2|h)p(f3|h)。

A2：第二字段不使用第一字段作为条件。

A3：第三字段不使用前两个字段作为条件。

A4：三个字段顺序调整，作为顺序敏感性对照。

A5：尽可能保留相同预测头参数量，但去除字段间实际条件信息。

A5 的具体实现必须根据源码设计。

不能通过删除整个预测头造成参数量和计算量大幅变化，再将结果归因于条件依赖。

## 6.5 训练要求

所有消融必须重新训练。

不能只在完整模型推理时屏蔽字段条件，然后将其当作公平训练消融。

训练条件：

- 相同初始化方式。
- 相同原始结构数据。
- 相同结构曝光次数。
- 相同优化器。
- 相同训练 FLOPs。
- 相同 Checkpoint 选择规则。
- 相同 C2。
- 相同评价流程。

优先使用两个配对训练 Seed。

如果 GPU 预算不足：

先运行完整模型与最重要的独立字段消融。

其余标记 NOT_RUN。

## 6.6 字段级评价

分别报告：

- f1 准确率。
- f2 准确率。
- f3 准确率。
- 联合事件准确率。
- 事件联合合法率。
- 字段条件似然。
- Teacher Forcing 误差。
- 自由生成错误率。

重点比较：

A0 vs A1。

A0 vs A2。

A0 vs A3。

如果移除条件依赖后，联合事件合法性和自由生成质量没有明显变化，说明三个字段的依次条件预测可能没有提供独立增量。

## 6.7 生成级评价

每个模型都执行：

- RAW 合理 CIF 率。
- C2 合法性。
- 唯一有效结构率。
- 属性代理命中。
- 最终 D4 输出。
- 结构多样性。

所有模型保持固定候选预算。

不能仅以字段预测准确率改善作为算法成功。

## 6.8 计算效率评价

测量：

- 事件头前向次数。
- 字段条件计算成本。
- 事件生成延迟。
- 主干调用次数。
- 总生成 Token 数。
- 事件内部计算 FLOPs。

检查条件预测是否带来额外推理开销。

## 6.9 裁决

只有完整条件预测机制相对独立字段预测具有：

1. 可复现的联合事件预测增量。
2. 实际自由生成质量增量，或者在相同质量下的计算优势。

才将其列为 PEAR-Transformer 的独立算法组成。

如果仅字段准确率提高，但生成质量和计算效率没有收益：

不将该字段依赖机制作为独立创新。

输出：

- P159S3_Event_Field_Specification.md
- P159S3_Field_Prediction_Results.csv
- P159S3_Field_Ablation_Results.csv
- P159S3_Free_Generation_Comparison.csv
- P159S3_Field_Contribution_Report.md
- P159S3_GO_STOP_Decision.md

---

# 七、P159-S4：H20 GPU 真实推理性能复验

这是本阶段必须争取完成的实验。

P159 之前的模型解码加速主要来自 CPU 解码器重放。

不能将 CPU 加速直接解释为 H20 GPU 加速。

## 7.1 GPU 资源检查

检查：

- compute-1。
- compute-2。
- 其他可用 H20 节点。

只使用真正空闲的 GPU。

不得抢占其他正式训练任务。

如果没有符合要求的空闲 H20：

先完成 CPU 准备、性能测试脚本和数据校验。

标记：

H20_GPU_NOT_AVAILABLE。

不得将其他硬件结果冒充 H20 结果。

## 7.2 性能测试模型

至少比较：

- 等预算 BPE。
- 近等压缩率 BPE。
- 固定周期事件 N07。

如果部分模型尚未通过公平训练审计，先标记为描述性性能对照。

正式算法比较优先使用训练充分且可比的 Checkpoint。

## 7.3 统一硬件与软件

所有模型必须使用：

- 同一 H20 GPU。
- 同一 CUDA 环境。
- 同一 PyTorch 版本。
- 同一推理框架。
- 同一数据精度。
- 同一 KV Cache 设置。
- 同一 Batch 包装器。
- 同一 C2。
- 同一 CPU worker 数。
- 同一模型加载方式。

必须解决 P159 首次分臂测试中两个静态批包装版本略有不同的问题。

本轮统一使用同一套静态批和动态批实现。

不得让 N07 使用更优化的批处理包装器，而 BPE 使用旧版本。

## 7.4 预热和测量

每个模型：

- 完成模型加载。
- 完成必要 Warmup。
- 完成预热生成。
- 完成显存稳定检查。
- 再进入正式测量。

至少进行五轮配对测量。

执行顺序交替或随机化。

分别报告：

- 冷启动。
- 热启动。
- 单请求。
- 批量请求。
- 稳定运行。

每轮测量必须使用相同请求集。

## 7.5 GPU 推理分段计时

记录：

1. Model Prefill。
2. Transformer Backbone。
3. Output Head。
4. Event Head。
5. 事件内部解码。
6. C2 状态更新。
7. KV Cache。
8. GPU 同步。
9. CPU/GPU 数据传输。
10. Batch 调度。

使用正确的 CUDA 同步或 CUDA Event 计时。

GPU 异步 Kernel 的调用返回时间不能作为实际执行时间。

Profiler 模式与正常性能模式分别记录。

## 7.6 主要 GPU 指标

- 每条结构 GPU 解码耗时。
- P50/P95 解码延迟。
- 每分钟完成结构数。
- 主干前向次数。
- 每个原始 SLICES Token 的计算成本。
- 每个完整结构的 GPU 计算量。
- 峰值显存。
- KV Cache 占用。
- GPU 利用率。
- GPU 空闲等待。

不同 Tokenizer 的 Token/s 不直接比较。

统一使用原始结构或展开后原始 SLICES 单位。

## 7.7 GPU 加速判定

分别判断：

A. 主干调用减少。

B. 单结构模型解码耗时减少。

C. 批量生成吞吐提高。

D. 合格结构吞吐提高。

不能以 A 直接替代 D。

输出：

- P159S4_H20_Timing_Raw.csv
- P159S4_H20_Batch_Comparison.csv
- P159S4_GPU_Memory.csv
- P159S4_GPU_Profiler.md
- P159S4_H20_Performance_Decision.md

---

# 八、P159-S5：完整 H20 端到端流水线复验

## 8.1 研究问题

P159 发现 P96 CPU CIF 重建占主要耗时。

因此必须测量完整流水线，不能仅报告模型解码速度。

## 8.2 统一流水线

目标条件输入

→ Transformer

→ C2

→ SLICES 展开

→ CPU CIF 重建

→ 几何合法性检查

→ 结构去重

→ 属性代理评价

→ D4 选择。

## 8.3 完整分段计时

每个模型分别记录：

| 阶段 | BPE | N07 |
|---|---:|---:|
| GPU Prefill | 实测 | 实测 |
| GPU 模型续写 | 实测 | 实测 |
| 事件字段解码 | 不适用/实测 | 实测 |
| C2 状态计算 | 实测 | 实测 |
| SLICES 展开 | 实测 | 实测 |
| CPU CIF 重建 | 实测 | 实测 |
| 几何合法性 | 实测 | 实测 |
| 结构等价判断 | 实测 | 实测 |
| 属性评价 | 实测 | 实测 |
| D4 选择 | 实测 | 实测 |
| 端到端 | 实测 | 实测 |

如果流水线有并行重叠，不得将分段服务时间简单相加。

需要分别记录：

- 各阶段服务时间。
- 队列等待。
- CPU worker 累计时间。
- GPU 活跃时间。
- 端到端墙钟时间。
- 关键路径。

## 8.4 CPU 资源公平

保持：

- 相同 CPU 核数。
- 相同 worker 数。
- 相同线程数。
- 相同 CIF 重建程序。
- 相同重建参数。
- 相同缓存策略。
- 相同文件系统。
- 相同结构评价流程。

如果要测试多 worker 扩展：

BPE 和 N07 使用完全相同的 worker 数。

不能通过增加 N07 的 CPU worker 获得额外优势。

## 8.5 缓存

分别测试：

- 冷缓存。
- 热缓存。
- 无重复候选缓存的真实生成。
- 合理的部署缓存。

不得让一个模型复用另一个模型已经生成的 CIF 或属性评价结果。

## 8.6 固定候选预算

继续：

K=8。

R=3。

所有方法：

- 生成 8 个候选。
- D4 选 3 个。
- 失败候选保留。
- 空槽位计入。
- 不免费补采样。

主要指标：

**每分钟合格唯一 CIF 数量。**

辅助指标：

- 每分钟合理 CIF 数量。
- 每分钟唯一有效 CIF 数量。
- 每分钟最终 D4 输出数。
- 每目标总成本。

## 8.7 重复测试

至少五轮完整端到端配对测量。

如果资源允许，增加独立目标批次。

每轮随机化 BPE/N07 执行顺序。

分别报告：

- 平均值。
- 中位数。
- 标准差。
- P95。
- 配对加速比。
- 95% CI。

不能再使用单轮 +17.48% 作为已确认的系统加速。

## 8.8 系统收益门槛

建议：

相对公平优化后的 BPE：

完整端到端合格唯一 CIF 吞吐提高至少 10%。

同时：

- 全部质量护栏通过。
- 计时差异可复现。
- 不存在额外生成预算。
- 不存在额外 CPU 资源。
- 不存在隐藏评价成本。

如果只有 GPU 模型解码加速，而完整流水线没有加速：

标记 MODEL_EFFICIENCY_CONFIRMED。

不得宣称完整系统已经加速。

输出：

- P159S5_End_to_End_Timing.csv
- P159S5_Stage_Timing.csv
- P159S5_CPU_Worker_Analysis.md
- P159S5_Qualified_Unique_Throughput.csv
- P159S5_Critical_Path_Analysis.md
- P159S5_System_Performance_Decision.md

---

# 九、P159-S6：质量非劣效统计补证

## 9.1 历史结果

P159 已经评价 256 个组成、8,192 条请求。

该数据只能用于：

- 估计目标级方差。
- 估计配对效应。
- 估计统计功效。
- 分析失败模式。

不能重复宣称为新的独立确认。

## 9.2 原有七项护栏

读取：

P159_Quality_Noninferiority_Report.md。

提取原始预注册的七项质量指标及各自非劣效边界。

必须沿用历史定义。

不得：

- 删除不利指标。
- 改变指标定义。
- 改变非劣效边界。
- 将未通过的指标改为次要指标。
- 只选择点估计有利的指标。

## 9.3 样本量计算

使用 P159 的目标级配对方差进行功效分析。

考虑：

- 七项同时非劣效检验。
- 组成组内相关性。
- 配对 Bootstrap。
- 实际目标难度分层。
- 预设非劣效边界。
- 预设统计功效。

根据计算结果确定新的独立目标数量。

如果需要增加新的组成队列：

必须保证未参与 P159 模型选择。

不得使用 P146 封存的 160 个 Final 组成。

如果新增样本量过大，超出资源能力：

明确标记 INCONCLUSIVE。

不得缩小样本量后宣称已经通过质量非劣。

## 9.4 主要对照

必须至少比较：

- 公平训练 BPE。
- 近等压缩率 BPE。
- 固定周期事件 N07。

保持：

- 同一目标。
- 同一生成预算。
- 同一 C2。
- 同一 D4。
- 同一属性评价器。
- 同一结构等价判断。

## 9.5 统计方法

以独立组成组为主要统计单位。

报告：

- 配对均值差。
- 95% CI。
- 同时置信区间。
- 非劣效检验。
- 多重比较处理。
- 每组实际请求数。

不能将同一目标的多个候选作为完全独立样本。

## 9.6 质量裁决

只有七项护栏全部满足原始预注册规则，才可以宣布：

QUALITY_NONINFERIORITY_CONFIRMED。

如果某些护栏仍然未通过：

不能宣称整体质量非劣。

如果置信区间没有证明退化超过边界，也不能直接说质量显著退化。

必须区分：

- 已确认非劣。
- 已确认退化。
- INCONCLUSIVE。

输出：

- P159S6_Power_Analysis.md
- P159S6_Independent_Target_Manifest.csv
- P159S6_Quality_Metrics.csv
- P159S6_Simultaneous_CI.csv
- P159S6_Noninferiority_Decision.md

---

# 十、统一资源与训练预算

本轮初始总预算：

**16 GPU·h。**

建议：

| 任务 | GPU 上限 |
|---|---:|
| S1 等实际训练预算 BPE | 5 GPU·h |
| S2 近等压缩率 BPE | 3 GPU·h |
| S3 三字段训练消融 | 4 GPU·h |
| S4 H20 推理性能 | 1 GPU·h |
| S5 完整流水线 | 1 GPU·h |
| S6 必要的训练补充 | 2 GPU·h |
| 合计 | 16 GPU·h |

该预算是初始上限，不要求用完。

CPU 计时和数据处理另行记录。

优先使用 compute-1、compute-2 的真实空闲设备。

不得抢占其他正式项目。

如果没有符合要求的空闲 H20：

- 继续完成 CPU 数据准备。
- 完成模型和性能脚本审计。
- 记录 H20 不可用。
- 不使用其他设备冒充 H20 结果。
- 不伪造 GPU 加速结果。

如果训练尚未充分收敛而预算耗尽：

标记 BUDGET_LIMITED。

不得将预算不足解释为算法失败。

如果模型已经达到验证收敛且没有进一步收益：

允许提前停止。

---

# 十一、统一训练 Seed 和正式确认边界

本阶段定位为 P159 补充发现和独立验证。

建议：

- 训练公平性筛选至少两个配对 Seed，若预算允许。
- 字段消融优先完成完整模型和最重要独立消融。
- 性能测试至少五轮配对重复。

不能将五轮性能测量称为五个训练 Seed。

不能将同一训练 Seed 的大量推理请求称为跨 Seed 复现。

P160 只有在本轮全部放行条件通过后才能启动。

P160 正式使用三个独立训练 Seed。

不允许本阶段提前解封旧 Final 确认目标。

---

# 十二、P159-S 最终放行门

## Gate 0：正确性

- 支持域内无损恢复率 100%。
- C2 兼容性通过。
- 事件字段联合概率实现正确。
- BPE 与 N07 代码身份明确。
- 数据无泄漏。
- 模型权重完整。

## Gate 1：公平训练

- 原始结构曝光量可比。
- 实际训练 FLOPs 可比。
- 初始化差异已处理。
- Checkpoint 选择规则一致。
- 训练充分性有学习曲线支持。

## Gate 2：独立算法机制

N07 必须相对近等压缩率 BPE 具有独立的周期语义编码收益。

三个字段的依次条件预测必须通过字段消融，证明其具有实际生成或计算贡献。

不能仅凭模型名称和编码形式认定原创。

## Gate 3：质量非劣

原有七项质量护栏全部通过。

不得放宽。

## Gate 4：效率收益

至少确认：

- H20 模型解码效率有稳定收益。
- 主干调用减少。
- 端到端流水线性能真实测量。

完整系统收益建议达到至少 10%。

如果只有模型级加速，则明确限定结论。

## 最终状态

PILOT_GO：

Gate 0–4 全部通过，允许进入 P160。

MODEL_EFFICIENCY_CONFIRMED：

模型级效率和质量通过，但端到端收益没有确认。

CONDITIONAL_GO：

存在明确算法增量，但某一项质量或计算证据仍不足。

INCONCLUSIVE：

统计功效、训练预算或硬件条件不足。

STOP：

公平对照后 N07 不具有独立收益，或质量护栏明确失败。

BUDGET_LIMITED：

预算不足以完成充分训练。

H20_GPU_NOT_AVAILABLE：

H20 端到端性能未实际验证。

不同状态必须保留，不能统一写成 STOP。

---

# 十三、实验目录

新建独立目录：

@PROJECT_ROOT@/experiments/P159_supplementary_validation/

子目录：

S0_historical_and_fairness_audit/

S1_equal_compute_bpe/

S2_compression_matched_bpe/

S3_event_field_ablation/

S4_h20_inference/

S5_end_to_end_pipeline/

S6_quality_noninferiority/

S7_final_decision/

不覆盖 P159 原始目录。

每个方向保存：

- Historical_Audit.md
- Experiment_Protocol.md
- Model_Identity.csv
- Training_Configuration.json
- Data_Manifest.csv
- Training_Curves.csv
- Timing_Raw.csv
- Generation_Results.csv
- Quality_Comparison.csv
- Ablation_Results.md
- Compute_Cost.md
- GO_STOP_Decision.md
- SHA256SUMS

保留全部：

- 源码。
- 权重。
- Tokenizer。
- BPE 合并规则。
- 原始 Token。
- 事件编码。
- C2 日志。
- CIF。
- 失败结构。
- CPU/GPU 计时。
- Profiler。
- 统计脚本。
- 运行日志。

---

# 十四、最终交付

生成：

1. P159S_README.md

2. P159S_Fair_Training_Comparison.md

3. P159S_Equal_Compute_BPE_Results.csv

4. P159S_Compression_Matched_BPE_Results.csv

5. P159S_Vocabulary_And_Parameter_Comparison.csv

6. P159S_Event_Field_Ablation.csv

7. P159S_Event_Conditional_Contribution.md

8. P159S_H20_Inference_Results.csv

9. P159S_H20_Performance_Analysis.md

10. P159S_End_to_End_Timing.csv

11. P159S_Qualified_Unique_Throughput.csv

12. P159S_CPU_GPU_Critical_Path.md

13. P159S_Quality_Power_Analysis.md

14. P159S_Quality_Noninferiority_Results.csv

15. P159S_Literature_Novelty_Audit.md

16. P159S_Algorithm_Contribution_Boundary.md

17. P159S_Compute_Cost_Summary.md

18. P159S_GO_STOP_Decision.md

19. P159S_Optional_P160_Protocol.md

20. SHA256SUMS

---

# 十五、最终必须回答的问题

1. BPE 与 N07 的实际训练预算是否真正匹配？

2. 相同原始结构曝光量下，哪个模型表现更好？

3. 相同实际训练 FLOPs 下，哪个模型表现更好？

4. 近等压缩率 BPE 是否能够达到 N07 的计算效率？

5. N07 是否具有超越普通 Token 压缩的独立收益？

6. 三个事件字段依次条件预测是否具有独立贡献？

7. 移除字段间条件关系后，联合事件预测质量变化多少？

8. N07 是否通过原有七项质量非劣效护栏？

9. H20 上是否能够复现模型解码加速？

10. H20 GPU 解码加速是否传递到端到端流水线？

11. CPU CIF 重建占完整计算时间多少？

12. 每分钟合格唯一 CIF 实际提高多少？

13. 训练 FLOPs 减少是否能够转化为实际训练速度提升？

14. N07 与 BPE 的质量—效率 Pareto 关系如何？

15. 固定周期事件编码是否具有足够原创性？

16. 是否可以启动 P160 三 Seed 正式确认？

17. 如果不通过，论文能够保留哪些已证实贡献？

---

# 十六、立即执行

现在开始 P159-S。

第一步：

核验 P159 原始源码、Tokenizer、Checkpoint 和 SHA256。

第二步：

建立统一模型身份和训练公平性清单。

第三步：

开始等实际训练预算 BPE 对照。

第四步：

构建近等压缩率 BPE，并进行等预算比较。

第五步：

开展三个事件字段的重新训练消融。

第六步：

检查 H20 空闲状态，在实际可用时进行 GPU 推理复验。

第七步：

统一批处理包装器，进行五轮配对端到端测试。

第八步：

根据 P159 历史方差进行样本量和质量非劣效分析。

第九步：

完成原创性审查和最终裁决。

不需要逐阶段等待人工确认。

某项因数据或硬件条件受阻时，继续其他独立任务。

只有以下情况暂停：

- 冻结权重不一致。
- 数据泄漏。
- C2 兼容性错误。
- 服务器资源冲突。
- 需要超过 16 GPU·h。
- 需要解封旧 Final。
- 需要修改冻结 C2 或 D4。

**最终目标：证明固定周期事件编码相对普通 BPE 具有独立算法贡献，并且在公平训练、生成质量和实际计算效率方面取得可复现收益。只有这些证据全部充分，才允许将 PEAR-Transformer 确定为论文第二创新点并启动 P160。**