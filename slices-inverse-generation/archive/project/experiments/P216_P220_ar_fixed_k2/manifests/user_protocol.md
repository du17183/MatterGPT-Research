# P216–P220：AR-Fixed-K2
## Reference-Preserved Budget-Constrained Multi-Branch Autoregressive Generation

### 一、研究目标

项目根目录：

@PROJECT_ROOT@/

论文方向：

晶体材料逆向设计与生成模型推理增强。

已经确定的第一创新点：

**A1/C2：基于动态周期拓扑状态的 SLICES 自回归约束解码算法。**

第二创新点候选：

**AR-Fixed-K2：基于参考轨迹保留与预算约束多分支探索的自回归生成算法。**

研究目标：

将已经在 MatterGen 上验证的 Fixed-K2 推理算法思想迁移到 MatterGPT。

核心机制：

1. 保留原始生成参考轨迹 C0。
2. 在合法的 SLICES 语义边界保存共享前缀。
3. 从共享前缀展开 K=2 个候选分支。
4. 利用分支条件或提议策略探索不同的生成结果。
5. 对所有候选使用原始目标属性进行统一评价。
6. 满足质量护栏时选择更优候选。
7. 如果所有分支均不满足条件，精确回退到原始 C0。
8. 在固定计算预算下比较普通独立采样与共享前缀多分支生成。

本轮不重新训练 MatterGPT。

不修改 C2。

不修改 D4。

不重新开展大规模材料属性训练。

核心问题：

**Fixed-K2 的参考轨迹保留、多分支探索和安全回退机制，能否迁移到自回归 SLICES 生成，并且在相同计算预算下获得优于普通 Best-of-K 的属性控制与结构生成收益？**

---

# 二、历史成果与冻结要求

首先读取之前的 MatterGen Fixed-K2 实验源码、配置、权重及正式报告。

重点核查：

- Fixed-K2 原始算法定义。
- K=2 的准确含义。
- C0 参考轨迹定义。
- 两个候选分支的产生方式。
- 分支共享状态的具体位置。
- 分支评价指标。
- 质量护栏。
- 候选选择规则。
- 回退规则。
- 计算预算。
- Formal256 确认结果。
- SHA256SUMS。

已知 MatterGen 历史结果：

| 指标 | C0 | Fixed-K2 |
|---|---:|---:|
| Property MAE | 0.034796 | 0.026332 |
| 相对改善 | — | 24.32% |
| 配对 95% CI | — | [0.005817, 0.011391] |
| 新鲜配对种子 | 128 | 128 |
| 计算预算 | 1.0x | 约 2.2x |

原始方法还存在其他质量指标上的权衡，必须完整读取，不得只保留 Property MAE 的正向结果。

MatterGPT 历史成果：

- 原始 MatterGPT。
- C2 动态约束解码。
- D4 候选选择。
- MLE + C2 + D4 完整系统。
- P197 自由组成双属性扩散对照。
- P205 收益归因。
- P206–P210 下游属性反馈探索。

重点读取：

1. MatterGPT 实际模型源码。
2. 属性条件编码方式。
3. SLICES Tokenizer。
4. C2 状态机。
5. C2 缓冲与动态约束状态。
6. 终止 EOS 机制。
7. MatterGPT 原始推理接口。
8. 属性代理评价器。
9. P96 CIF 重建流程。
10. 历史生成成本。

冻结：

- MatterGPT 原始 Checkpoint。
- C2。
- D4。
- SLICES Tokenizer。
- P96 CIF 重建。
- ALIGNN 属性代理。
- 原始结构等价判断。
- P0–P215 历史成果。
- P146 封存的 160 个 Final 组成。

不得修改原始 MatterGPT 权重。

不得修改 C2 约束规则。

不得把 P114 的 K2 训练辅助头与本轮 Fixed-K2 混为一谈。

本轮 K2 指的是 MatterGen 推理阶段的固定预算多分支机制。

---

# 三、P216：MatterGen Fixed-K2 源码审计与 MatterGPT 迁移设计

本阶段以源码审计和 CPU 测试为主。

## 3.1 还原原始 Fixed-K2

必须从原始 MatterGen 代码中恢复真实执行流程。

明确：

- 原始 C0 是如何生成的。
- 什么时候创建分支。
- K=2 表示两个分支还是两个额外候选。
- 分支是否共享前向状态。
- 是否共享随机噪声。
- 分支如何改变条件。
- 如何评价分支结果。
- 如何选择最终结果。
- 如何触发回退。
- 每个分支的实际计算成本。

不得仅根据论文描述自行猜测实现。

生成原始 Fixed-K2 的伪代码与状态图。

如果原方法存在多个版本，优先采用具有正式确认实验的版本。

## 3.2 MatterGPT 自回归状态审计

读取实际 MatterGPT 源码。

核查：

1. 属性目标如何输入 Transformer。
2. 目标属性是否使用独立 Embedding。
3. 属性条件是否通过特殊 Token 注入。
4. 属性条件是否在每层 Transformer 中参与计算。
5. KV Cache 的构造与更新方式。
6. 是否支持共享前缀分支。
7. C2 是否维护独立状态。
8. SLICES 的语义事件边界。
9. EOS 与闭合预算约束。
10. 分支失败后的回退机制。

重点判断：

**不同属性条件下，是否可以正确共享原始生成前缀？**

如果属性条件发生变化，原始条件下的 KV Cache 不能直接视为新条件下的有效 Cache。

必须根据真实架构选择：

A. 保持相同条件，直接复制 KV Cache。

B. 保持相同 Token 前缀，但针对新属性条件重新 Prefill。

C. 如果属性条件使用 Token 注入，重新构造对应的条件前缀及其 KV Cache。

D. 如果无法正确支持条件切换，则采用同条件分支策略。

不得为了节省计算而复用条件不一致的缓存。

## 3.3 C2 状态克隆

分支必须具有独立 C2 状态。

在分支起点：

- 复制节点身份。
- 复制已确定周期边。
- 复制端点引用状态。
- 复制合法 Token 集合。
- 复制 EOS 状态。
- 复制节点上限。
- 复制闭合预算。
- 复制当前生成位置。
- 复制其他动态状态。

分支 A、B 后续独立更新。

不能让两个分支共享可变 C2 状态对象。

如果某个分支失败，不得污染 C0。

必须实现：

C2 状态复制正确性测试。

分支相互隔离测试。

C0 原始轨迹完整性测试。

## 3.4 自回归分支起点

MatterGen 的扩散时间步不能直接映射为 MatterGPT 的 Token 位置。

应根据 SLICES 语法与生成阶段确定分支边界。

候选：

- 组成与节点声明完成后。
- 周期图主体生成的中间阶段。
- 周期图接近闭合时。

分支必须发生在完整语义事件边界。

禁止在一个尚未完成的 SLICES 语义事件内部任意分支。

首先在 Validation 上比较：

早期分支。

中期分支。

晚期分支。

选择一个表现稳定、预算合理的分支位置。

不允许根据独立测试集反复调整分支位置。

## 3.5 两种分支生成机制

必须先核查原始 Fixed-K2 的真实分支策略。

如果原策略可以直接迁移，优先保持原始思想。

如果原始扩散机制无法直接映射到自回归生成，则研究以下两种适配。

### 机制 A：属性条件偏移分支

保持原始目标：

y=(E_target,B_target)。

生成参考轨迹：

C0 ~ pθ(x|y)。

两个分支采用：

yA = y + ΔA。

yB = y + ΔB。

ΔA、ΔB 必须：

- 通过 Validation 确定。
- 位于训练数据支持范围。
- 不超过预先定义的安全偏移范围。
- 不改变最终评价目标。
- 不使用测试集结果调参。

所有分支最终仍然使用原始目标 y 评价。

这是一种候选提议策略，不意味着最终任务目标已经改变。

如果 MatterGPT 的属性条件在前缀生成后无法正确切换，则必须重新计算对应前缀的 KV Cache。

### 机制 B：同目标提议分支

保持 y 不变。

在共享前缀后，通过经过验证的不同 Token 提议策略产生两个候选。

可以研究：

- 不同采样 Seed。
- 不同温度。
- 合理范围内的 Top-p。
- 原始概率与受控概率之间的提议差异。

这些策略只是分支提议方式，不自动具有创新性。

必须与普通独立 Best-of-K 进行严格比较。

## 3.6 不要同时引入过多分支机制

首先选择：

- 一个参考轨迹 C0。
- 两个分支 A、B。
- 一套固定的候选选择器。
- 一个固定分支位置。

如果条件偏移和同条件采样都存在合理实现，可以在 Validation 上选择一种作为主要方法，另一种作为消融。

不能在独立测试集上反复选择最优组合。

## 3.7 P216 输出

- P216_Fixed_K2_Source_Audit.md
- P216_MatterGPT_Condition_Architecture.md
- P216_KV_Cache_Correctness.md
- P216_C2_State_Cloning_Tests.csv
- P216_SLICES_Branch_Boundary_Analysis.md
- P216_AR_Branch_Algorithm.md
- P216_GO_STOP_Decision.md

---

# 四、P217：AR-Fixed-K2 算法实现

本阶段不训练模型。

实现完整推理算法。

## 4.1 参考轨迹 C0

对每个输入目标：

y=(E_target,B_target)。

执行原始 MatterGPT+C2 生成。

保存：

- 完整 SLICES。
- Token 序列。
- Token 概率。
- EOS。
- C2 完整状态。
- KV Cache 或可重建的前缀信息。
- 原始随机数状态。
- 生成成本。
- CIF 重建结果。
- 属性代理评价。

C0 必须完整保留。

无论分支结果如何，不能修改 C0 的原始生成结果。

## 4.2 分支展开

在选定的合法语义边界：

复制 C0 当前前缀。

复制 C2 状态。

创建：

Branch A。

Branch B。

两个分支独立完成剩余 SLICES 生成。

如果分支条件不同，正确重新计算其条件相关前缀状态。

如果分支使用同一个条件，则允许在正确性验证后共享 KV Cache。

每个分支必须有独立的：

- Token 采样状态。
- EOS 状态。
- C2 状态。
- 约束缓冲。
- 随机数流。

## 4.3 参考轨迹保留

完整候选集合：

C={C0,A,B}。

如果原始 Fixed-K2 的 K 定义不同，必须遵循原始语义并统一本轮命名。

不得为了提高候选数量而无限增加分支。

## 4.4 候选评价

所有候选必须使用原始目标 y 评价。

评价顺序：

1. SLICES Token 与语法检查。
2. 原生周期图检查。
3. C2 兼容检查。
4. CIF 重建。
5. 几何合理性。
6. 形成能 ALIGNN 预测。
7. 带隙 ALIGNN 预测。
8. 双属性联合命中。
9. 结构等价判断。
10. 候选选择。

质量评价优先沿用 MatterGen Fixed-K2 原始选择逻辑的思想。

但具体评分、阈值和属性归一化必须根据 MatterGPT 的评价协议重新在 Validation 上确定。

不得直接照搬 MatterGen 的数值阈值。

不得在最终测试集调整。

## 4.5 安全回退

候选选择规则：

- 如果 C0 合理且满足质量条件，保留 C0 为可回退结果。
- 如果 A 或 B 通过质量护栏且相对 C0 有明确改善，允许选择分支。
- 如果分支不满足质量条件，保留 C0。
- 如果 C0 本身不合理，不能将其称为成功回退。

必须分别记录：

C0 原始结果。

A 分支结果。

B 分支结果。

最终选择结果。

回退原因。

不能将失败分支从请求分母中删除。

## 4.6 D4 的处理

第一轮不把 D4 合并进 AR-Fixed-K2 核心选择器。

先验证：

C0、A、B 三者的属性质量和结构质量。

随后单独开展：

AR-Fixed-K2 + D4。

用于判断 D4 是否仍具有额外收益。

不能将 D4 已有收益归因给 Fixed-K2。

## 4.7 计算预算

记录：

- C0 Token 数。
- 分支 Token 数。
- 分支共享前缀长度。
- 前缀重新 Prefill 次数。
- Transformer 前向次数。
- KV Cache 内存。
- C2 检查次数。
- CIF 重建次数。
- ALIGNN 评价次数。
- 端到端时间。

如果改变条件后需要重新计算完整前缀：

必须计入额外 Prefill 成本。

不能只统计分支后缀 Token。

## 4.8 P217 输出

- P217_AR_Fixed_K2_Source.py
- P217_Branch_Implementation.md
- P217_KV_Cache_Tests.csv
- P217_C2_Independent_State_Tests.csv
- P217_Reference_Fallback_Tests.csv
- P217_Compute_Accounting.csv
- P217_GO_STOP_Decision.md

---

# 五、P218：小规模真实生成 Pilot

本阶段开始使用 GPU 推理。

不训练模型。

优先复用 MatterGPT+C2 冻结权重。

## 5.1 数据

使用未参与模型训练的开发目标。

建议：

16 个目标进行分支策略和参数选择。

另外 32 个新目标进行 Pilot 发现性验证。

P146 Final 继续封存。

不使用 P197、P205、P210 的旧测试目标作为新独立确认结果。

如果目标属性不在训练支持范围内，单独标记。

## 5.2 实验方法

建立：

| 编号 | 方法 |
|---|---|
| M0 | 单路径 MatterGPT+C2 |
| M1 | 普通独立 Best-of-2 |
| M2 | 普通独立 Best-of-3 |
| M3 | 共享前缀、同条件双分支 |
| M4 | 共享前缀、条件偏移双分支 |
| M5 | 原始 C0 保留 + AR-Fixed-K2 |
| M6 | AR-Fixed-K2 + D4 |
| M7 | 随机分支条件负控 |

其中：

M5 为主要候选方法。

如果 M4 与 M5 实际属于同一个实现，可合并。

如果某种分支机制无法通过正确性审计，标记 NOT_RUN。

## 5.3 公平候选预算

比较两种口径。

### A：相同候选数量

比较：

单路径。

Best-of-2。

Best-of-3。

C0+A+B。

### B：相同实际计算预算

将 AR-Fixed-K2 的全部成本计入：

- C0。
- 分支 Prefill。
- 分支后缀生成。
- C2 检查。
- CIF 重建。
- 属性评价。

普通独立采样也必须使用相同总计算预算。

不能将共享前缀带来的节省提前假定为已实现。

## 5.4 Pilot 评价

RAW：

- SLICES 合法率。
- C2 通过率。
- CIF 重建成功率。
- 合理 CIF 率。
- 合理唯一 CIF 率。
- 形成能 MAE。
- 带隙 MAE。
- 联合属性命中率。
- 结构多样性。

系统：

- 每请求完整计算成本。
- 合格唯一 CIF 吞吐。
- 分支失败率。
- 回退率。
- 分支候选重复率。
- KV Cache 内存。
- C2 状态维护成本。

## 5.5 重点观察

必须回答：

1. 两个分支是否产生不同周期图？
2. 两个分支是否产生不同属性结果？
3. 条件偏移是否真正改变生成分布？
4. 共享前缀是否减少实际计算？
5. 分支候选是否比普通独立采样更有价值？
6. C0 是否有效保护了原始生成质量？
7. 是否有大量分支失败或重复？
8. 分支选择是否过拟合 ALIGNN 代理？

P218 输出：

- P218_Pilot_Results.csv
- P218_Branch_Diversity.csv
- P218_Property_Comparison.csv
- P218_Fallback_Analysis.csv
- P218_Equal_Budget_Results.csv
- P218_Compute_Cost.md
- P218_GO_STOP_Decision.md

---

# 六、P219：独立确认与算法消融

只有 P218 发现明确的正向机制和实际收益空间，才进入本阶段。

## 6.1 独立目标

使用新的属性目标。

建议根据 P218 的目标级配对方差进行功效分析。

正式确认建议覆盖 64–128 个独立目标，具体数量根据实际预算与统计功效确定。

P218 的目标只用于开发和机制选择。

不得继续用于调整条件偏移量和分支位置。

P146 Final 继续封存。

## 6.2 正式强对照

至少比较：

- 原始 MatterGPT+C2。
- 普通独立 Best-of-3。
- 共享前缀同条件双分支。
- 共享前缀条件偏移双分支。
- AR-Fixed-K2。
- AR-Fixed-K2 + D4。

如果某个方法在前置阶段已经 STOP，不重复开展昂贵确认。

## 6.3 算法消融

分别关闭：

A. C0 参考轨迹保留。

B. 共享前缀。

C. 条件偏移。

D. 分支质量选择。

E. 安全回退。

每个消融必须对应实际实现差异。

不能只关闭 UI 或日志功能冒充算法消融。

## 6.4 主要收益指标

建议锁定：

**固定端到端计算预算下的合格唯一 CIF 产出。**

或者：

**相同质量下每个合格唯一 CIF 的实际获取成本。**

如果以属性控制为主目标，则在正式实验前明确锁定 Property MAE 和联合属性命中率中的主要指标。

不能事后挑选最有利指标。

建议实际收益门槛：

- Property MAE 至少改善 10%，并有支持正向改善的配对置信区间；或
- 固定预算下合格唯一 CIF 率提高至少 3pp；或
- 在质量非劣条件下，端到端合格唯一 CIF 吞吐提高至少 10%。

具体主要终点只选择一个，其他作为辅助指标。

## 6.5 质量护栏

- 合理 CIF 率下降不超过 2pp。
- 合理唯一 CIF 率下降不超过 2pp。
- Novelty 不出现明显退化。
- 非目标属性命中不出现明显退化。
- C2 通过率不得下降。
- C0 回退机制正确。

所有失败计入原始请求分母。

## 6.6 代理过拟合

如果候选选择使用 ALIGNN：

尽可能使用独立属性代理对部分候选复评。

检查：

- ALIGNN 选择偏差。
- 结构质量。
- 形成能误差。
- 带隙误差。
- 分支与 C0 的实际差异。

没有 DFT 验证时，不宣称真实物理性质改善。

## 6.7 统计

以独立目标为主要配对单位。

报告：

- 配对差异。
- 95% CI。
- 多重比较校正。
- Win/Tie/Loss。
- 每目标结果。
- 训练模型身份。
- 推理随机 Seed。
- 计算成本。

本轮不进行训练，因此不同推理 Seed 不能冒充独立训练 Seed。

P219 输出：

- P219_Independent_Results.csv
- P219_Paired_Effects.csv
- P219_Algorithm_Ablation.csv
- P219_Quality_Guardrails.csv
- P219_Proxy_Bias_Analysis.md
- P219_Compute_Comparison.csv
- P219_GO_STOP_Decision.md

---

# 七、P220：原创性及最终裁决

## 7.1 相关工作审查

重点核查：

- MatterGen Fixed-K2 原始实现。
- Best-of-N Generation。
- Branch-and-Bound Autoregressive Generation。
- Lookahead Decoding。
- FUDGE。
- Classifier-Guided Decoding。
- Diverse Beam Search。
- Self-Consistency Sampling。
- Tree Search for Autoregressive Models。
- Prefix Sharing and KV Cache Branching。
- Constrained Autoregressive Generation。
- Speculative Decoding。

必须判断：

1. Fixed-K2 的核心机制是否已经有自回归生成领域的直接先例？
2. C0 参考轨迹保留是否具有独立作用？
3. 共享前缀多分支是否只是普通 Best-of-N？
4. 条件偏移是否只是普通属性引导？
5. C2 状态独立克隆是否产生算法收益？
6. 安全回退是否具有可量化的质量保障？
7. AR-Fixed-K2 是否超越相同计算预算的普通候选搜索？

不得把普通共享 KV Cache、普通 Beam Search 或普通 Best-of-N 宣称为原创。

## 7.2 最终 GO / STOP

### PILOT_GO

算法正确，Pilot 存在明确正向收益，允许独立确认。

### CONDITIONAL_GO

存在正向收益，但缺少足够独立目标或统计确认。

### STOP

未超过同候选数量或同计算预算的普通采样。

### IMPLEMENTATION_BLOCKED

KV Cache、条件切换、C2 状态或回退存在实现错误。

### BUDGET_LIMITED

实际计算预算不足以完成公平比较。

### INCONCLUSIVE

证据不足。

只有同时满足：

- 独立算法机制。
- 实际生成收益。
- 相同预算强基线。
- 质量护栏。
- 原创性审查。

才能将 AR-Fixed-K2 作为论文第二创新点候选。

---

# 八、资源预算

建议初始预算上限：

**4 GPU·h。**

本轮不训练 MatterGPT。

| 阶段 | GPU 预算 |
|---|---:|
| P216 源码审计 | 0 |
| P217 实现与 CPU 测试 | 0 |
| P218 Pilot | 2 |
| P219 独立确认 | 2 |
| P220 汇总 | 0 |

P219 仅在 P218 正向后放行。

优先使用 compute-1、compute-2 的实际空闲 GPU。

不抢占其他项目。

如果 P218 显示候选分支没有明显独立价值，立即 STOP，不强行耗尽预算。

P96 重建和 ALIGNN 评价成本单独登记。

完整计算预算必须计入：

- C0 生成。
- 分支 Prefill。
- KV Cache。
- 分支生成。
- C2 验证。
- CIF 重建。
- 属性评价。
- D4。

---

# 九、实验目录与交付

建立：

@PROJECT_ROOT@/experiments/P216_P220_ar_fixed_k2/

子目录：

P216_source_and_architecture_audit/

P217_autoregressive_branch_implementation/

P218_pilot_generation/

P219_independent_confirmation/

P220_final_decision/

最终交付：

1. P220_README.md
2. P220_Fixed_K2_Source_Audit.md
3. P220_MatterGPT_Architecture_Audit.md
4. P220_Branch_Algorithm.md
5. P220_KV_Cache_Correctness.csv
6. P220_C2_State_Cloning_Tests.csv
7. P220_Pilot_Results.csv
8. P220_Independent_Results.csv
9. P220_Paired_Effects.csv
10. P220_Algorithm_Ablation.csv
11. P220_Equal_Budget_Comparison.csv
12. P220_Property_Response.md
13. P220_Quality_Guardrails.csv
14. P220_Compute_Cost_Summary.md
15. P220_Literature_Novelty_Audit.md
16. P220_Claim_Evidence_Matrix.md
17. P220_GO_STOP_Decision.md
18. SHA256SUMS

所有新增源码、生成序列、C0 轨迹、分支轨迹、C2 状态快照、KV Cache 测试、CIF、属性结果和失败记录必须归档。

未实际运行的实验标记 NOT_RUN。

不得伪造数据。

---

# 十、立即执行

第一步：

读取 MatterGen Fixed-K2 的原始实现，明确 K=2、C0、分支、选择和回退的准确语义。

第二步：

读取 MatterGPT 的条件编码、KV Cache 和 C2 状态实现。

第三步：

确定可正确迁移的自回归分支策略。

优先测试共享前缀、独立 C2 状态和参考轨迹保留。

第四步：

实现 AR-Fixed-K2，不修改 MatterGPT 权重。

第五步：

完成 KV Cache、条件切换、分支状态隔离及 C0 回退正确性测试。

第六步：

在开发目标上确定分支位置和分支条件。

第七步：

在新目标上与普通 Best-of-2、Best-of-3 和同预算独立采样比较。

第八步：

若 Pilot 正向，开展 P219 独立确认。

第九步：

完成 P220 原创性审查和最终 GO/STOP 裁决。

不需要逐阶段等待人工确认。

某种条件分支机制无法正确实现时，允许改用同目标分支，但必须标记算法适配变化。

不得为了保留 Fixed-K2 名称而强行采用不正确的 KV Cache 复用。

不得修改 C2 和 D4。

不得解封 P146 Final。

**本轮最终目标：验证 MatterGen Fixed-K2 的参考轨迹保留与预算约束多分支思想能否在 MatterGPT 自回归 SLICES 生成中成立，并证明其相比普通 Best-of-K 具有独立的属性控制或质量—计算预算收益。**