# 第二创新点 103–152 文献与历史近邻

## Transformer 动作打分

- **103–116** 使用完成当前边时的候选动作特征。固定 Transformer 正常前向和原 C2 可行域，在同一合法集合内加学习残差。Graphormer 的结构编码、FiLM 的条件变换、LoRA 的低秩适配和 Pointer Networks 的动态候选集都先于本项目。可主张的增量缩到动作增量的构造、它与冻结隐藏态的因果耦合，以及与原生采样的结合。轻量线性模型的增量还需要常系数对照。 [Graphormer](https://arxiv.org/abs/2106.05234) · [FiLM](https://arxiv.org/abs/1709.07871) · [LoRA](https://arxiv.org/abs/2106.09685) · [Pointer Networks](https://arxiv.org/abs/1506.03134)
- **103、106、108、112、114** 历史 P57 通过前缀写入节点记忆并在读出端做门控，冻结 C2 下的新增收益未过。P247 用已生成前缀预测剩余完整图的性质。P370 有周期图补边和连通修复。当前原型用候选动作引起的状态变化直接修正下一个词元的打分。图结构方程也可定义在一般有符号图上。 [P57 页面](../../../archive/project/experiments/P57_grammar_addressed_ssm_memory/P57B/README.md) · [P247–250 判定](../../../archive/project/experiments/P247_P250_prefix_future_graph_prediction/P250_independent_confirmation/P250_GO_STOP_Decision.md)
- **140–144** Gated DeltaNet、MLA 和差分 Transformer 已提供门控状态更新、KV 低秩和差分注意力。P57 和第二轮的 local-recurrent 与 diff 已测近邻。双条件流间交换和事件层的增量需把重训练、两条件保持和推理代价同时纳入。 [Gated DeltaNet](https://arxiv.org/abs/2412.06464) · [DeepSeek-V2/MLA](https://arxiv.org/abs/2405.04434) · [Differential Transformer](https://arxiv.org/abs/2410.05258)

## AI 推理框架

- **117–124** 融合 QKV、分组矩阵乘法和动态请求执行均已有成熟实现。本批的设计保留双流独立权重和同一物理 KV 排布，比较分流、全流融合、动态切换与一次紧缩。合并投影的工程实现可复用，独创性取决于形状和存活率驱动的切换规则相对恒定快速算子的有效增量。 [CUTLASS Grouped GEMM](https://docs.nvidia.com/cutlass/latest/media/docs/operators/tutorials/010_moe_grouped_gemm.html) · [FlashInfer](https://arxiv.org/abs/2501.01005) · [PagedAttention](https://arxiv.org/abs/2309.06180)
- **125–130** 动态 CUDA Graph 已有本地 I19、P313 J09 对照。Gram2Token 将语法转成 GPU 词元状态转移并对等价类别归组，XGrammar 已按上下文相关性优化掩码。P282 已压缩覆盖和第二端点的状态键，P313 J06 已做掩码和 Top-K/Top-P 的算子实验。当前用严格 C2 支持集统计复查稀疏头机会、冗余 Top-K 和覆盖商，多数可作为加速部件。 [Gram2Token](https://proceedings.mlr.press/v306/hua26b.html) · [XGrammar](https://arxiv.org/abs/2411.15100) · [P282 判定](../../../archive/project/experiments/P268_P290_constrained_generation_second_contribution/P282_I14_state_transition_cache/README.md)
- **131–136** Sequoia 和 EAGLE-2 已做树形验证和上下文感知预算，TensorRT-LLM 有在线后缀自动机草稿。本地 P33–P50 有标准投机、多词元头、并行边事件和剩余预算的近邻，P313 J05/J08 有合法性核验和请求随机数。当前 n-gram 审计只读取因果前缀并估算可提议比例。 [Sequoia](https://arxiv.org/abs/2402.12374) · [EAGLE-2](https://arxiv.org/abs/2406.16858) · [TensorRT-LLM 解码方法](https://nvidia.github.io/TensorRT-LLM/features/speculative-decoding.html)
- **137–139** 位宽和前缀保留已有 KIVI、H2O，以及本地 P313 J02–J04。共享条件流的低秩缓存还要超过第一轮 I07 已知的精确共享，并说明近似造成的采样差异。 [KIVI](https://arxiv.org/abs/2402.02750) · [H2O](https://arxiv.org/abs/2306.14048) · [MLA](https://arxiv.org/abs/2405.04434)

## 学习目标与生成算法

- **145–149** ASAP 和 ICML 2026 的可处理 proposal 均讨论局部语法约束改变模型分布。典型采样使用信息量和熵，已有直接论文；第二轮响应蒸馏以及 P225 的约束归一化是实质近邻。要支持该路线，需要单独形成「合法动作对最终交付有因果影响」的配对数据，以及固定 C2 下的新结果。 [Grammar-Aligned Decoding](https://arxiv.org/abs/2405.21047) · [Mitigating Bias in Locally Constrained Decoding](https://starai.cs.ucla.edu/papers/DangICML26.pdf) · [Locally Typical Sampling](https://aclanthology.org/2023.tacl-1.7/)
- **150–152** 本地 P174–205 先行探索周期图离散扩散，P247 比较后继图目标，P103–105 比较合法的节点重标号、边重排与等价类边际化。公开 PARD 对图排序依赖进行了块级等变建模，Loula 等人已有 SMC 约束组合生成。 [PARD](https://arxiv.org/abs/2402.03687) · [SMC Steering](https://www.cs.jhu.edu/~jason/papers/loula%2Bal.iclr25.pdf) · [P103 判定](../../../archive/project/experiments/P103_equivalence_rollout_transformer/reports/P103_final_decision.md)
