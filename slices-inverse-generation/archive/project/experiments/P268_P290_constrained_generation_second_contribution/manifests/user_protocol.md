# P268–P290：第二创新点专项探索
# 面向动态结构约束自回归生成的算法、AI Infra 与系统优化

## 一、项目目标

研究根目录：

@PROJECT_ROOT@/

研究主题：

高效、可靠的结构化自回归生成。

基础系统：

- MatterGPT。
- SLICES。
- Transformer。
- C2 动态周期拓扑约束解码。

本项目的目标是寻找第二项具有独立算法贡献和真实收益的计算机方法。

### 第一创新点永久冻结

**C2：基于动态周期拓扑状态的自回归约束解码算法。**

已经确定的机制：

1. 动态周期拓扑状态。
2. 合法端点引用。
3. 周期边闭合约束。
4. EOS 约束。
5. 剩余节点预算。
6. 原生 SLICES 合法性。

本轮绝对不能更换第一创新点。

不得把 GPU Kernel Fusion、Autotuning 或其他独立研究方向替换成第一创新点。

C2 的原始实现保持冻结。

允许研究围绕 C2 的生成算法、概率分布、GPU 执行、Batch 调度、搜索、验证和资源优化。

### 第二创新点的要求

必须满足：

1. 有明确的计算机算法或系统机制。
2. 解决真实存在的问题。
3. 有可以量化的实际收益。
4. 有公开方法或强基线进行对比。
5. 能够独立消融新增机制。
6. 与 C2 共同构成完整的研究主题。
7. 具有硕士论文可解释性和可复现性。

不要求第二创新点一定修改 Transformer 网络。

可以是生成算法、概率算法、GPU Kernel、Runtime、调度、搜索或形式化验证。

但不能为了满足论文结构而强行融合无关技术。

---

# 二、历史成果审计与禁止重复

在正式开始前，必须读取 P0–P260 中与 C2、MatterGPT 和结构化生成相关的真实报告、源码和失败记录。

重点：

- P115–P119：C2+D4。
- P120–P134：Transformer 与周期图探索。
- P135–P140：D4 增强探索。
- P141–P158：属性条件和周期事件。
- P159：PEAR-Transformer。
- P160–P173：图算法和系统优化。
- P174–P190：周期图扩散。
- P195–P210：条件生成与属性反馈。
- P211–P220：属性重标注与 AR-Fixed-K2。
- P225–P246：20 项计算机算法探索。
- P247–P250：PFGP。
- P251–P255：EAML 和 GCO。
- P256–P260：APCL 和 I18。

必须检查实际源码和逐目标实验结果。

不能只依赖历史对话摘要。

## 2.1 必须保留的成果

- C2：第一创新点，冻结。
- D4：质量过滤和 MaxMin，作为系统模块。
- 原始 MatterGPT。
- 原始 SLICES Tokenizer。
- 原始 CIF 重建。
- 原始结构等价判断。
- 已有独立泛化实验。

## 2.2 已经 STOP 的方向

不能通过改名重新开启：

- 普通周期图辅助预测。
- 普通前缀未来图预测。
- 普通 EAML。
- 普通 GCO。
- APCL 原始版本。
- I18 普通 Best-of-K SFT。
- AR-Fixed-K2 当前迁移方案。
- 普通周期事件编码替换。
- 已失败的普通图扩散。
- 已失败的普通属性概率重加权。
- 普通 MaxMin 变体。

如果新方向与历史失败方法存在重合，必须说明新增机制及不同的实验假设。

## 2.3 第一创新点的数据和权重冻结

不得修改 C2。

不得覆盖历史 MatterGPT 权重。

不得解封 P146 Final 的 160 个封存组成。

独立确认数据不得参与开发、超参数选择或算法调试。

---

# 三、统一实验协议

## 3.1 基础模型

所有生成算法候选：

使用相同 MatterGPT 初始化。

使用相同 Tokenizer。

使用相同 C2。

使用相同属性评价器。

使用相同 CIF 重建流程。

系统优化候选可以不重新训练模型，但必须使用相同基础模型和生成请求。

## 3.2 数据划分

建立：

- Development。
- Validation。
- Discovery Test。
- Independent Confirmation。

按照结构等价类、组成和属性目标分组。

不能将同一个周期晶体的不同 SLICES 表示当作独立结构。

不能让独立确认目标参与模型选择。

P146 Final 保持封存。

## 3.3 统一强基线

至少保留：

B0：原始 MatterGPT。

B1：MatterGPT+C2。

B2：MatterGPT+C2+D4。

B3：原始 C2 + 普通 Greedy / Sampling。

B4：原始 C2 + 普通 Beam / Best-of-K。

B5：当前最强的适用系统基线。

对于 GPU Runtime 方向，增加：

- 原始 CPU C2。
- 普通 GPU Mask。
- Dense LM Head。
- 普通 Continuous Batching。
- FIFO。
- 按请求长度调度。

对于可靠性方向，增加：

- 原始完整验证。
- 普通随机测试。
- 现有 C2 状态检查。
- 独立参考实现。

## 3.4 统一收益指标

生成质量：

- SLICES 合法率。
- C2 通过率。
- 合理 CIF 率。
- 合理唯一 CIF 率。
- 结构等价重复率。
- Novelty。
- 双属性命中率。

运行效率：

- Token/s。
- 每 Token 延迟。
- TTFT。
- P95/P99。
- GPU 前向次数。
- C2 检查耗时。
- P96 CIF 重建耗时。
- CPU/GPU 同步次数。
- 端到端合格唯一 CIF/min。

可靠性：

- False Accept。
- False Reject。
- 正确性覆盖率。
- 失败定位准确率。
- 恢复成功率。
- 验证开销。

## 3.5 收益门槛

生成算法：

相对最强公平基线：

- 合理唯一 CIF 率提高至少 3pp；或
- 双属性合格唯一 CIF 率提高至少 3pp。

并且配对置信区间支持正向收益，质量护栏通过。

系统优化：

- 端到端合格唯一 CIF 吞吐提高至少 10%；或
- 约束计算开销降低至少 30%，且质量不退化；或
- 相同性能下资源消耗显著下降。

验证与可靠性：

必须在正确性覆盖、缺陷发现率或验证成本上获得可测量的独立改善。

不能仅凭找到一个历史 Bug 就认定算法创新成立。

所有具体主要终点在 Pilot 开始前锁定。

---

# 四、第一组：约束生成算法与概率搜索（I01–I06）

## I01：有限预算未来可达性解码

研究问题：

当前 Token 虽然满足 C2 局部约束，但是否一定能够在剩余 Token 预算内完成整个周期图？

定义：

\[
\exists x_{t+1:T}:
\operatorname{Complete}(s_t,x_{t+1:T})=1
\]

研究：

- 有限深度搜索。
- 周期图闭合可达性。
- 剩余预算下界。
- 状态空间剪枝。
- 可达性缓存。

算法必须处理周期多重边、自镜像边和动态端点引用。

对照：

- 原始 C2。
- 局部合法 Token Mask。
- 普通 BFS/DFS。
- 有界 Beam Search。
- 小图精确 Oracle。
- 新的周期图可达性算法。

必须查重 P-GCD 等有限预算全局约束方法。

研究差异必须来自周期图动态状态和周期闭合机制，不能重复通用有限预算约束解码。

主要指标：

- 无法完成的合法前缀比例。
- 搜索节点数。
- 搜索时间。
- C2 通过率。
- 合理唯一 CIF 率。
- 额外 Token 计算成本。

最小 Pilot：

在可精确枚举的小型周期图上验证 Soundness 和 Completeness。

随后使用真实 MatterGPT 前缀回放。

放行条件：

必须证明局部 C2 无法识别的失败能够被有效提前识别，并且减少的失败成本超过搜索成本。

## I02：周期图完成概率引导采样

研究问题：

不同合法 Token 的未来完成概率不同。

定义：

\[
h(s_t)=P(\text{最终合法完成}\mid s_t)
\]

研究：

\[
p'(v\mid s_t)
\propto
p_\theta(v\mid s_t)h(T(s_t,v))
\]

候选方法：

- 小规模精确完成概率。
- Monte Carlo 后缀采样。
- 周期图状态完成概率估计。
- 校准后的未来可达性评分。

对照：

- C2 原始 Mask。
- Greedy。
- Top-p。
- 固定温度。
- I01 可达性。
- Monte Carlo Completion。
- 新的概率引导。

必须分析概率估计的偏差。

不能使用不准确的完成概率直接改变模型分布而不做校准。

主要指标：

- 完成率。
- 合理唯一 CIF 率。
- 属性命中率。
- 额外计算成本。
- 完成概率 Brier Score。
- 概率校准误差。

重点判断：

完成概率引导是否超过普通局部约束及固定 Beam。

## I03：约束偏差校正采样

研究问题：

局部合法 Token Mask 重新归一化可能改变原始 MatterGPT 的合法序列概率分布。

研究周期图动态约束下的概率校正：

- Proposal 分布。
- 重要性权重。
- 有界后缀概率估计。
- Sequential Monte Carlo。
- 周期图约束下的概率质量校正。

必须查重 P-GCD 和相关全局约束采样研究。

对照：

- 原始 MatterGPT。
- C2 Mask + Renormalization。
- 通用 SMC。
- 重要性采样。
- 小图精确概率 Oracle。
- 周期图专用新方法。

主要指标：

- 合法结构生成率。
- 目标条件响应。
- 结构分布偏差。
- Effective Sample Size。
- 计算成本。
- 合理唯一 CIF 率。

如果新方法只是普通 SMC 的周期图适配，没有独立收益，停止。

## I04：反例驱动的自回归回溯修复

研究问题：

CIF 终端重建失败时，能否定位导致失败的最小生成决策，并仅重新生成必要后缀？

研究：

- Token 事件日志。
- C2 状态快照。
- 失败结构定位。
- 最小回退范围。
- 后缀重新采样。
- 已验证前缀保留。

对照：

- 全序列重采样。
- 随机位置回退。
- 固定长度回退。
- Beam Backtracking。
- 新的反例定位回退。

主要指标：

- 每次成功 CIF 的平均生成 Token 数。
- CIF 重建次数。
- 回退成功率。
- 合理唯一 CIF 产出。
- 端到端成本。

必须验证失败定位是否准确。

不能通过大量随机重试制造成功率提升。

## I05：草稿引导的周期图约束生成

研究问题：

能否先建立结构草稿，再由 MatterGPT+C2 生成满足草稿意图的 SLICES？

研究：

- 周期图草稿。
- 结构事件表示。
- 草稿与 SLICES 映射。
- 结构一致性检查。
- 约束后缀生成。

对照：

- 原始 C2。
- 自由生成后过滤。
- 普通 Best-of-K。
- 普通 Draft-then-Constrain。
- 新的周期图草稿机制。

必须查重 DCCD。

如果只是普通草稿条件约束生成，直接 STOP。

真正的研究贡献必须来自周期图草稿表示和可靠的图到 SLICES 映射。

主要指标：

- 草稿遵循率。
- 结构合法率。
- 属性命中率。
- 结构多样性。
- 生成成本。

## I06：约束状态感知的自适应解码策略

研究问题：

不同 C2 状态下，Greedy、Top-p、Beam 的最优策略可能不同。

状态特征：

- 模型熵。
- 合法 Token 数量。
- 剩余闭合预算。
- 当前周期边数量。
- 端点引用复杂度。
- 剩余生成长度。

研究：

\[
a_t=f(H_t,|A(s_t)|,b_t)
\]

动态选择：

- Greedy。
- Top-p。
- Temperature。
- Beam。
- 有限候选扩展。

对照：

- 固定 Greedy。
- 固定 Top-p。
- 固定 Beam。
- 普通策略路由。
- 新的约束状态策略。

必须查重 TreeCoder、普通自适应解码和历史 N01/N03。

主要指标：

- 固定预算下的合理唯一 CIF。
- 属性命中率。
- 每请求计算量。
- 策略切换开销。
- 端到端吞吐。

不能仅仅根据合法 Token 数量设定一个人工阈值就宣称新算法。

---

# 五、第二组：GPU 与 AI Infra（I07–I12）

## I07：合法 Token 稀疏输出投影

研究问题：

MatterGPT 每一步通常计算完整词表 Logits，再使用 C2 Mask。

当合法 Token 集合较小时，完整 LM Head 可能存在冗余计算。

完整输出：

\[
z=Wh,\quad W\in\mathbb R^{V\times d}
\]

合法 Token 输出：

\[
z_A=W_Ah
\]

研究：

- 动态合法权重行选择。
- Sparse GEMV/GEMM。
- 合法 Token Block 分组。
- 权重行访问优化。
- Batch 内不同合法集合处理。
- 输出层动态 Kernel。

必须保证得到的合法 Token 相对概率与原始 Dense LM Head + Mask 完全一致，数值误差仅允许来自浮点运算。

对照：

- Dense LM Head + C2 Mask。
- Dense GEMM。
- Sparse Gather + GEMM。
- Token Block Sparse。
- Triton 实现。
- 新的合法 Token 输出 Kernel。

必须首先统计真实合法 Token 比例。

如果合法 Token 数量太大，或者动态权重读取成本过高，及时停止。

主要指标：

- LM Head Latency。
- 每 Token Decode Latency。
- GPU Memory Traffic。
- Token/s。
- 端到端生成吞吐。
- Dense 与 Sparse 的交叉点。

## I08：GPU 批量周期图状态转移

研究问题：

C2 的周期图状态更新可能包含 CPU 解析、端点检查、闭合预算和 Mask 计算。

研究 GPU-native 周期图状态转移 Kernel。

输入：

- 当前周期图状态。
- 候选 Token。
- 节点引用。
- 周期平移标签。

输出：

- 更新后状态。
- 合法性结果。
- EOS 许可。
- 剩余预算。

对照：

- 原始 CPU C2。
- GPU Dense Mask。
- 普通 GPU Grammar Kernel。
- 新的周期图状态 Kernel。

必须查重 Gram2Token。

新增机制必须涉及周期多重边、动态端点引用和周期闭合状态。

主要指标：

- 状态更新 Latency。
- Batch 吞吐。
- CPU/GPU 同步次数。
- 显存传输。
- 正确性一致率。
- 端到端合格 CIF/min。

## I09：C2 合法 Token Mask 分层压缩

研究问题：

合法 Token Mask 是否存在可利用的稀疏性和状态间重复结构？

研究：

- Bitset。
- Block-sparse Mask。
- Token 类别分组。
- 动态 Mask 编码。
- GPU Mask 解压与更新。

对照：

- Dense Boolean Mask。
- Bitset。
- 普通 Token Trie。
- 通用 Grammar Mask Compression。
- 新的周期图状态 Mask。

必须查重 CFGzip、Gram2Token。

主要指标：

- Mask Memory。
- Mask 构建时间。
- Mask 更新时间。
- GPU 传输量。
- Token Decode Latency。

如果压缩与解压开销超过收益，停止。

## I10：约束计算与模型前向异步重叠

研究问题：

C2 状态更新和下一 Token 合法集合计算可能造成 GPU 等待。

研究：

- 候选 Token 状态预计算。
- Async Stream。
- GPU 约束状态缓存。
- 下一步 Mask 提前准备。
- CPU/GPU 同步消除。

由于下一状态依赖真实选中的 Token，必须保证预测候选状态与最终选中状态严格对应。

对照：

- 同步 C2。
- GPU C2。
- 普通 Async Stream。
- Top-k 状态预计算。
- 新的约束计算重叠方案。

主要指标：

- 每 Token 延迟。
- GPU Idle Time。
- CPU 同步时间。
- 错误状态比例。
- 端到端吞吐。

## I11：CPU/GPU 自适应约束执行

研究问题：

小型约束状态在 CPU 执行可能更快，大批量复杂状态在 GPU 执行可能更快。

研究动态执行位置选择：

\[
d^*=f(n_{\mathrm{edge}},n_{\mathrm{node}},|A(s)|,B,\text{queue})
\]

其中 d 表示 CPU 或 GPU。

对照：

- 全 CPU。
- 全 GPU。
- 固定阈值切换。
- 普通成本预测。
- 新的自适应执行选择。

必须计入：

- H2D。
- D2H。
- Kernel Launch。
- CPU 调度。
- 状态同步。

主要指标：

- 约束计算总耗时。
- 每 Token 延迟。
- 端到端吞吐。
- P95。
- 资源利用率。

## I12：C2-aware Continuous Batching

研究问题：

普通 Continuous Batching 主要考虑 Token 数量和 KV Cache，但不同请求的 C2 状态复杂度也可能不同。

研究联合 Batch 组成：

\[
B^*=
\arg\min_B
\left(
T_{\mathrm{model}}(B)
+
T_{\mathrm{constraint}}(B)
+
T_{\mathrm{imbalance}}(B)
\right)
\]

特征：

- 剩余 Token 数。
- 合法 Token 数量。
- C2 状态复杂度。
- 端点引用复杂度。
- 闭合预算。
- KV Cache 使用。

对照：

- FIFO。
- 普通 Continuous Batching。
- 剩余长度排序。
- Token 数量分桶。
- C2 状态复杂度排序。
- 新的 C2-aware Batch Scheduler。

主要指标：

- Goodput。
- P95/P99。
- TTFT。
- TPOT。
- GPU 利用率。
- Batch 利用率。
- 合理唯一 CIF/min。

必须使用真实请求轨迹。

不能仅用模拟结果宣称实机收益。

---

# 六、第三组：运行时、缓存和资源调度（I13–I16）

## I13：C2 状态复杂度预测与请求调度

研究问题：

请求进入系统之前，能否预测其后续 C2 约束计算成本？

建立：

\[
\hat C=f(n_{\mathrm{node}},n_{\mathrm{edge}},b_{\mathrm{closure}},|A(s)|)
\]

研究：

- 请求成本预测。
- 约束状态复杂度估计。
- 预测不确定性。
- 在线误差校正。
- 成本感知请求队列。

与 I12 的区别：

I12 研究如何组成 Batch。

I13 研究请求如何进入、离开和调整队列顺序。

对照：

- FIFO。
- SJF。
- 剩余长度排序。
- 普通成本估计。
- 新的约束成本感知调度。

主要指标：

- 成本预测误差。
- P95/P99。
- Goodput。
- 请求公平性。
- SLO 满足率。

## I14：跨请求 C2 状态转移复用

研究问题：

多个请求是否会重复计算相同或等价的 C2 状态转移？

研究：

- 状态规范化。
- 状态指纹。
- 状态等价判断。
- 合法 Token Mask 缓存。
- 转移结果缓存。
- 缓存淘汰。

对照：

- 无缓存。
- 精确状态缓存。
- LRU。
- LFU。
- 新的状态转移复用策略。

必须先对真实生成轨迹统计命中率。

如果真实命中率太低，不启动复杂缓存系统。

主要指标：

- 状态重复率。
- Cache Hit Rate。
- 缓存构建时间。
- 查询延迟。
- 内存开销。
- 端到端节省时间。

## I15：约束计算成本感知的请求准入控制

研究问题：

在 GPU 显存和 C2 计算资源有限时，是否需要根据请求的预期成本决定是否准入？

研究：

- KV Cache 需求估计。
- C2 状态成本估计。
- 预计剩余 Token。
- 请求优先级。
- SLO。
- 动态准入。

对照：

- 固定最大 Batch。
- 固定显存阈值。
- FIFO。
- 普通 SLO Admission Control。
- 新的约束成本感知准入。

主要指标：

- OOM。
- P95/P99。
- 请求拒绝率。
- Goodput。
- GPU 利用率。
- 资源浪费。

不能为了降低延迟而简单拒绝困难请求。

必须同时报告完成请求比例和公平性。

## I16：约束生成动态计算预算分配

研究问题：

不同请求的额外采样和回溯是否具有不同的边际收益？

研究在固定总 GPU 预算下，决定：

- 哪个请求继续生成。
- 哪个请求增加候选。
- 哪个请求进行后缀重采样。
- 哪个请求提前终止。
- 哪个请求进入完整 CIF 重建。

定义：

\[
\Delta U_i=
\frac{\mathbb E[\Delta N_{\mathrm{valid,unique}}]}
{\Delta C_i}
\]

研究基于在线反馈的预算分配。

对照：

- 固定候选数。
- 固定 Token 预算。
- 随机预算。
- 普通 UCB。
- 简单边际收益排序。
- 新的约束生成预算策略。

必须读取历史 N01 和 P218 的失败记录。

不能重复普通 UCB 或普通 Best-of-N。

主要指标：

- 固定总预算下的合格唯一 CIF。
- GPU 成本。
- 失败请求比例。
- 请求公平性。
- 边际收益预测误差。

---

# 七、第四组：形式化验证与结构化生成可靠性（I17–I20）

## I17：周期图约束解码形式化验证

研究问题：

能否对 C2 的周期图状态转移给出机器检查的正确性证明？

目标：

Soundness：

不会放行违反周期图约束的 Token。

Completeness：

不会错误拒绝满足规则的合法 Token。

State Consistency：

增量状态与完整序列解析结果保持一致。

研究：

- 状态机形式化。
- 周期多重边。
- 自镜像边。
- 反向边。
- Gauge 规约。
- EOS。
- 剩余闭合预算。

工具：

Lean 4、Coq 或 Isabelle。

必须查重已有 Machine-Checked Grammar-Constrained Decoding。

不能只重复 CFG 的通用证明。

主要收益：

- 正确性证明覆盖。
- 自动发现边界错误。
- 状态转移可靠性。
- 验证开销。

如果仅仅完成证明，没有独立实际收益或新的验证机制，定位为第一创新点的理论支撑，不自动列为第二创新点。

## I18：周期约束 Differential Fuzzing

研究问题：

如何自动生成高价值的 C2 边界状态，发现状态更新、节点切换和周期边处理中的错误？

研究：

- Property-based Testing。
- Metamorphic Testing。
- 随机周期图生成。
- 状态边界采样。
- 差分解析。
- Counterexample Minimization。

对照：

- 普通 Random Fuzzing。
- 固定模板测试。
- 手工边界测试。
- 新的周期图结构感知 Fuzzing。

主要指标：

- 有效测试状态数量。
- 独立边界覆盖。
- False Accept 发现数。
- False Reject 发现数。
- 最小反例长度。
- 每千次测试发现率。
- 运行时间。

不能仅用测试样本数量证明方法有效。

## I19：Proof-Carrying Constrained Decoding

研究问题：

每次关键 C2 状态转移能否附带一个可独立检查的正确性证书？

状态转移：

\[
s_t\xrightarrow{x_t}s_{t+1}
\]

输出：

- 新状态。
- 转移证书。
- 端点合法性依据。
- 周期边更新依据。
- 闭合预算更新依据。

研究：

- 证书生成。
- 证书压缩。
- 独立验证。
- 增量证书。
- 验证缓存。

对照：

- 普通 C2。
- 完整状态重新验证。
- 增量状态验证。
- 新的证书携带解码。

主要指标：

- 证书大小。
- 生成时间。
- 验证时间。
- 错误发现率。
- 总体执行成本。

如果证书开销超过验证收益，停止。

## I20：多层级约束验证与风险控制早停

研究问题：

是否需要所有候选都执行完整 P96 CIF 重建？

研究三级验证：

L1：SLICES 语法和局部约束。

L2：完整周期图和拓扑一致性。

L3：CIF 重建与几何验证。

研究根据前两级结果，决定哪些候选值得进入 L3。

算法必须控制：

- False Reject。
- False Accept。
- 误差风险。
- 早停收益。
- 资源预算。

对照：

- 所有候选完整验证。
- 固定阈值早停。
- 随机早停。
- 普通风险预测。
- 新的风险控制早停。

主要指标：

- P96 调用减少比例。
- 总体 CPU 时间。
- 合格 CIF 召回率。
- 错误接受率。
- 合理唯一 CIF/min。
- 风险控制置信区间。

不能为了减少重建而漏掉大量真实合格候选。

---

# 八、P268：统一数据、源码和性能基线审计

开始前必须建立独立实验目录。

目录：

@PROJECT_ROOT@/experiments/P268_P290_constrained_generation_second_contribution/

如果已经存在，使用新的唯一目录。

本阶段读取：

- C2 源码。
- MatterGPT 推理代码。
- Tokenizer。
- C2 状态转移逻辑。
- CIF 重建器。
- 历史生成请求。
- CPU/GPU 分工。
- D4。
- P96 成本统计。
- 历史失败案例。

必须输出：

1. P268_System_Architecture.md
2. P268_C2_State_Definition.md
3. P268_GPU_CPU_Execution_Profile.md
4. P268_Generation_Cost_Baseline.csv
5. P268_C2_State_Statistics.csv
6. P268_Request_Trace_Manifest.csv
7. P268_Data_Integrity.md
8. P268_Resource_Availability.md

尤其必须测量：

- 模型 Decode 时间占比。
- C2 状态更新时间占比。
- CPU/GPU 同步时间。
- P96 CIF 重建时间。
- 属性代理评价时间。
- D4 时间。

这将决定 GPU 方向是否真的有端到端优化空间。

---

# 九、P269–P288：20 项独立实验

按顺序为 20 个方向分别建立目录：

P269_I01_future_reachability/

P270_I02_completion_probability/

P271_I03_bias_corrected_sampling/

P272_I04_counterexample_backtracking/

P273_I05_draft_conditioned_generation/

P274_I06_adaptive_decoding/

P275_I07_sparse_lm_head/

P276_I08_gpu_state_transition/

P277_I09_mask_compression/

P278_I10_async_constraint_overlap/

P279_I11_cpu_gpu_adaptive_execution/

P280_I12_constraint_aware_batching/

P281_I13_constraint_cost_scheduler/

P282_I14_state_transition_cache/

P283_I15_admission_control/

P284_I16_dynamic_budget/

P285_I17_formal_verification/

P286_I18_differential_fuzzing/

P287_I19_proof_carrying_decoding/

P288_I20_hierarchical_validation/

每个方向必须完成：

1. 独立研究问题。
2. 相关论文查新。
3. 最接近工作。
4. 现有源码分析。
5. 算法数学定义。
6. 数据可行性。
7. 最小实现。
8. CPU 或 GPU Pilot。
9. 强基线。
10. 实际收益评价。
11. 失败案例。
12. GO/STOP 裁决。

不得只完成文献分析就把方向标记为已经探索完成。

## 9.1 每个方向的最低实测要求

生成算法：

必须至少完成真实 MatterGPT+C2 请求回放或生成。

GPU 方向：

必须至少完成真实 Kernel 微基准和正确性验证。

Runtime 方向：

必须至少完成真实请求轨迹回放，并在资源允许时完成在线执行。

形式化方向：

必须完成实际证明、差分测试或证书验证原型。

如果由于硬件不可用不能完成实机测试，标记 BUDGET_LIMITED 或 HARDWARE_BLOCKED。

不得将未执行实验标记 STOP。

## 9.2 候选之间的重复检查

某些方向有自然关联：

- I01 与 I02：精确可达性和概率完成估计。
- I07 与 I08：输出层计算和约束状态计算。
- I09 与 I14：Mask 压缩和状态缓存。
- I10 与 I11：异步执行和 CPU/GPU 选择。
- I12 与 I13：Batch 组成和请求排队。
- I17 与 I19：正确性证明和可验证证书。
- I04 与 I20：失败恢复和昂贵验证早停。

这些方向必须分别定义独立假设。

如果实际发现两个方向只是同一机制的不同实现：

保留一个主要候选。

另一个完成最小区分实验后 STOP 或 MERGE。

不能为了完成数量重复实现相同算法。

---

# 十、P289：最强候选公平对照

P269–P288 完成后，筛选最多 5 个候选进入深入实验。

选择依据：

- 实际收益。
- 算法原创性。
- 强基线差距。
- 端到端收益。
- 实现稳定性。
- 资源成本。
- 论文适配性。

P289 必须完成：

1. 最强基线重测。
2. 等预算比较。
3. 独立 Shape、独立目标或独立请求测试。
4. 关键消融。
5. 资源成本。
6. 失败案例分析。

对于生成算法，主要评价：

RAW 合理唯一 CIF 率。

对于系统算法，主要评价：

端到端合格唯一 CIF/min 或 P95/P99。

对于可靠性算法，主要评价：

正确性覆盖、错误发现率或风险控制。

不同类型的算法不允许用不相关指标强行排名。

如果某候选需要三个 Seed 确认，必须完成三个独立训练 Seed；不能用三个推理 Seed 代替。

如果候选只是系统算法，不要求重新训练模型，但必须使用多个独立请求轨迹或不同工作负载复验。

输出：

- P289_Top5_Comparison.csv
- P289_Paired_Effects.csv
- P289_Quality_Guardrails.csv
- P289_Resource_Cost.csv
- P289_Ablation_Results.csv
- P289_Independent_Test.csv
- P289_GO_STOP_Decision.md

---

# 十一、P290：20 项最终报告与第二创新点决策

本阶段必须完成完整报告。

## 11.1 20 项结果总表

必须逐项给出：

| 编号 | 方法 | 核心算法 | 强基线 | 实际收益 | 95% CI | 计算成本 | 原创性 | 最终裁决 |
|---|---|---|---|---|---|---|---|---|

不能只报告前五名。

不能只展示正向结果。

不能省略失败结果。

## 11.2 最终排名

给出：

第一名：最适合成为第二创新点的方法。

第二名：独立备选。

第三名：下一批探索时最值得继续的方向。

所有排名必须由真实证据支持。

## 11.3 第二创新点资格

必须回答：

1. 是否真正存在独立算法机制？
2. 是否超过最强已有方法？
3. 是否具有实际收益？
4. 是否与 C2 形成统一研究主题？
5. 是否能通过独立消融？
6. 是否有足够原创性？
7. 是否适合硕士论文？
8. 是否还需要补充实验？

## 11.4 论文题目

如果有候选通过：

保留 C2 为创新点一。

根据第二项方法选择合适的题目。

如果第二项属于生成算法：

题目围绕结构化自回归生成。

如果第二项属于 AI Infra：

题目围绕高效结构化生成系统。

如果第二项属于验证方法：

题目围绕可靠约束生成。

不能让题目与实际研究贡献脱节。

## 11.5 如果 20 项都失败

最终裁决：

SECOND_CONTRIBUTION_NOT_FOUND。

明确给出：

- 20 项各自失败原因。
- 哪些方向已经充分探索。
- 哪些因为硬件或数据未完成。
- 哪些还存在合理研究空间。
- 下一批 20 项应避开哪些重复方向。
- 下一批 20 项应优先寻找哪些新的计算机领域问题。

本轮失败不意味着停止研究。

后续允许开启新的 20 项候选研究，但必须先使用 P290 建立失败和重复方向清单。

---

# 十二、资源预算

建议总 GPU 预算上限：

24 GPU·h。

预算为上限，不要求用完。

建议分配：

| 阶段 | GPU·h |
|---|---:|
| P268 基线审计 | 0 |
| I01–I06 生成算法 | 3 |
| I07–I12 GPU / AI Infra | 9 |
| I13–I16 Runtime | 4 |
| I17–I20 可靠性 | 1 |
| P289 强基线确认 | 7 |
| 合计 | 24 |

CPU 实验单独记录。

H20 资源不可用时：

先完成 CPU 审计和原型。

不能抢占其他任务。

不能杀死共享进程。

正式性能测试尽量在 GPU 独占条件下进行。

如果 24 GPU·h 不足：

明确标记 BUDGET_LIMITED。

不能将未完成的候选伪装成 STOP。

需要额外资源时，先输出所需资源及预期实验，不自动超预算。

---

# 十三、最终交付

目录：

@PROJECT_ROOT@/experiments/P268_P290_constrained_generation_second_contribution/

最终生成：

1. P290_README.md
2. P290_System_Baseline.md
3. P290_20_Directions_Comparison.csv
4. P290_20_Directions_Results.md
5. P290_Literature_Novelty_Audit.md
6. P290_Algorithm_Definitions.md
7. P290_GPU_Runtime_Results.csv
8. P290_Generation_Results.csv
9. P290_Reliability_Results.csv
10. P290_Paired_Effects.csv
11. P290_Compute_Cost_Summary.md
12. P290_Top5_Comparison.csv
13. P290_Independent_Confirmation.csv
14. P290_Claim_Evidence_Matrix.md
15. P290_Second_Contribution_Ranking.md
16. P290_Thesis_Recommendation.md
17. P290_GO_STOP_Decision.md
18. P290_Next_20_Directions_Registry.csv
19. SHA256SUMS

每个方向还必须保留：

- 源码。
- 配置。
- 原始数据。
- Benchmark。
- 生成 CIF。
- 失败案例。
- 统计脚本。
- 编译日志。
- GPU Profiling。
- CPU Profiling。
- 训练和推理记录。

所有 SHA256 必须校验。

不得伪造数据、结果和文件路径。

不得覆盖 P0–P267 的任何历史文件。

---

# 十四、执行纪律

1. C2 永远作为第一创新点，不得替换。
2. D4 保持系统模块定位。
3. 20 项全部完成初步研究。
4. 不允许只做五项就结束整个项目。
5. 每项必须有实际 Pilot 或明确的阻断证据。
6. 不把文献调研当成实验完成。
7. 不把编译通过当成性能收益。
8. 不把单个 Benchmark 的加速当成系统收益。
9. 不把 CPU 模拟结果当成 GPU 实测。
10. 不把训练 Loss 改善当成生成质量改善。
11. 不把形式化证明覆盖当成完整系统收益。
12. 不重复历史 STOP 方向。
13. 不强行融合不相关技术。
14. 不为了找到第二创新点而降低门槛。
15. 允许一个方向失败后继续其他方向。
16. 允许 20 项全部失败，之后再寻找下一批 20 项。

---

# 十五、立即开始执行

第一步：完成 P268，审计 C2 的实际运行成本、请求轨迹和系统瓶颈。

第二步：P269–P288 逐项开展 20 个方向的文献、源码、算法和数据审计。

第三步：每个方向完成最小实现和真实 Pilot。

第四步：对具有正向信号的方向开展强基线比较。

第五步：筛选最多五项进入 P289 深入实验。

第六步：对最强候选开展独立验证。

第七步：完成 P290 完整研究报告。

不需要每完成一个方向就等待人工确认。

某方向 STOP 后继续下一项。

但不得在资源不足时伪造结果。

**本轮最终目标：保持 C2 为第一创新点，从 20 个与动态结构约束自回归生成具有真实联系的计算机方向中，找到第二项有独立算法机制、能够超过强基线、具有实际收益并适合硕士论文的研究贡献。**

如果本轮 20 项全部失败，P290 必须完整记录结果，为下一批 20 个全新方向提供依据。