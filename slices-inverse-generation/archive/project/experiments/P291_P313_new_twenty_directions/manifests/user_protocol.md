# P291–P313：第二创新点第二批 20 项独立算法探索

## 项目目标

研究主题：

Efficient and Reliable Constrained Autoregressive Generation。

基础系统：

MatterGPT + SLICES + Transformer + C2。

目标：

在保持第一创新点不变的条件下，寻找第二项真正有计算机算法贡献和实际收益的方法。

本轮研究 20 个全新方向。

不重复 P268–P290 的 20 个方向。

不将已经 STOP 的方向换名称重新研究。

不强行组合不相关技术。

最终必须形成完整研究报告。

---

# 一、固定研究框架

## 1.1 第一创新点永久冻结

**C2：基于动态周期拓扑状态的自回归约束解码算法。**

其核心机制：

- 动态周期拓扑状态。
- 合法端点引用。
- 周期边闭合约束。
- EOS 约束。
- 剩余节点预算。
- 原生 SLICES 合法性。

第一创新点不能替换。

本轮所有方向均作为第二创新点候选。

## 1.2 基础系统

使用：

- MatterGPT。
- 原始 SLICES Tokenizer。
- 原始 C2。
- P96 CIF 重建。
- ALIGNN 属性评价。
- D4 候选选择作为系统模块。

不要求所有第二创新点都修改 Transformer。

允许研究：

- 推理算法。
- GPU Kernel。
- KV Cache。
- AI Infra。
- CPU/GPU 执行。
- 编译器。
- 结构重建。
- 运行时调度。
- 系统可靠性。

但每个方向必须与约束自回归生成系统具有直接联系。

## 1.3 禁止重复

完整读取：

P268–P290。

特别是 P290：

- I07 合法 Token 稀疏输出头。
- I12 C2-aware Continuous Batching。
- I14 跨请求约束状态复用。
- I04 反例驱动回退。
- I16 动态 Token 预算。
- I18 周期图边界测试。

不得把这些方向简单改名后再次实验。

P290 中等待 GPU 实测的六项必须单独保留状态，不能错误标记为 STOP。

其中 I07 仍是待实测候选。

如果获得独占 GPU，优先完成不超过 0.5 GPU·h 的 I07 验证。

该补测属于历史项目收尾，不计入本轮 20 个新方向。

---

# 二、P291：历史待测项目与系统基线审计

首先读取：

@PROJECT_ROOT@/experiments/P268_P290_constrained_generation_second_contribution/P290_final_report/

核查：

1. P290 的完整 20 项登记表。
2. 六个待 GPU 实测方向。
3. I07 的完整源码和 CPU/GPU 设计。
4. P290 的失败和未完成记录。
5. 当前 MatterGPT 推理系统。
6. 当前 C2 执行成本。
7. KV Cache 实际占用。
8. Decode 每 Token 耗时。
9. LM Head 耗时。
10. CPU C2 耗时。
11. P96 重建耗时。
12. ALIGNN 耗时。
13. D4 耗时。

生成系统 Profile：

| 阶段 | 时间 | 占比 |
|---|---:|---:|
| Transformer Decode | 实测 | 实测 |
| LM Head | 实测 | 实测 |
| C2 | 实测 | 实测 |
| Sampling | 实测 | 实测 |
| P96 | 实测 | 实测 |
| ALIGNN | 实测 | 实测 |
| D4 | 实测 | 实测 |

没有实测的数据不得填入推测值冒充实测。

输出：

- P291_Historical_Backlog.md
- P291_System_Profile.md
- P291_GPU_Availability.md
- P291_Baseline_Results.csv
- P291_GO_STOP_Decision.md

---

# 三、P292：20 个新方向的统一文献与实现审计

对 J01–J20 分别进行：

1. 原始论文查新。
2. 开源代码查找。
3. 相关系统对照。
4. 与 P0–P290 历史方法的重合检查。
5. 新算法数学定义。
6. 预期收益分析。
7. 实现成本分析。
8. 最小 Pilot 方案。
9. 失败风险分析。

每项至少检查三项直接相关工作。

不能只依据摘要判断创新性。

特别检查：

- 是否已有完全相同的算法。
- 是否只是工程适配。
- 是否存在明确的新增决策机制。
- 是否有可测量收益。
- 是否适合单机 H20。
- 是否必须依赖多 GPU。
- 是否需要重新训练 MatterGPT。

输出：

- P292_Literature_Audit.md
- P292_Related_Work_Comparison.csv
- P292_Algorithm_Novelty.csv
- P292_Data_Availability.csv
- P292_Experiment_Feasibility.csv
- P292_GO_STOP_Decision.md

---

# 四、P293–P297：Transformer 推理与 KV Cache

## P293：J01 合法排名稳定性 Early Exit

研究：

- 不同 Transformer 层的合法 Token 排名。
- Top-1 稳定性。
- Top-K 稳定性。
- Logit Margin。
- 退出置信度校准。
- 完整模型回退。

对照：

- Full-depth。
- CALM。
- LayerSkip。
- 固定层数 Early Exit。
- 新的合法排名稳定性 Early Exit。

主要指标：

- 平均执行层数。
- Token 延迟。
- 退出准确率。
- 合理唯一 CIF。
- 双属性命中率。

必须证明合法 Token 排名比普通全词表置信度更适合判断是否可以提前退出。

## P294：J02 合法 Logit 排序保持混合精度

研究：

- FP16。
- BF16。
- FP8。
- INT8。
- 动态精度。
- Logit Margin 误差界。

对照：

- FP16 Full Precision。
- 静态 BF16。
- 静态 FP8。
- 普通量化。
- 合法 Token 排序保持混合精度。

主要指标：

- Logit 排名保持率。
- Top-1 一致率。
- Top-K 一致率。
- Decode 延迟。
- 显存。
- 端到端生成质量。

## P295：J03 约束敏感 KV Cache 量化

研究：

根据 KV 量化对 C2 合法 Token 概率分布的影响，决定不同 Layer、Token 和 KV Block 的精度。

对照：

- FP16 KV。
- INT8 KV。
- KIVI。
- KVTuner。
- KVmix。
- 新的约束敏感精度分配。

主要指标：

- KV Cache 显存。
- KV 量化误差。
- 合法 Token 分布 KL。
- Token 延迟。
- 最大并发。
- 合理唯一 CIF。

首先检查 MatterGPT 实际上下文长度和 KV Cache 是否构成瓶颈。

如果 KV Cache 占用很低，停止扩大。

## P296：J04 约束敏感 KV 保留与淘汰

研究：

历史 KV Block 对未来合法 Token 分布的影响。

根据：

- 未来注意力影响。
- 合法 Token 排名变化。
- 约束状态。
- 重新计算成本。

决定保留、下沉或淘汰。

对照：

- Full KV。
- LRU。
- Attention Score。
- Ada-KV。
- AsymCache。
- 新的约束敏感策略。

主要指标：

- KV Memory。
- Attention 延迟。
- 目标 Token 分布变化。
- Token/s。
- 端到端生成质量。

## P297：J05 C2 验证的 Jacobi 并行生成

研究：

- Causal Multi-token Predictor。
- Jacobi 迭代。
- Token Block 提议。
- C2 顺序验证。
- 合法前缀保留。
- 失败位置回退。

对照：

- 普通 AR。
- 普通 Speculative Decoding。
- Jacobi Forcing。
- 新的 C2 一致性 Block 解码。

必须研究周期图约束下的并行 Block 可验证性。

如果无法超过 Jacobi Forcing 的强基线，停止。

---

# 五、P298–P302：GPU Kernel 与 CUDA Runtime

## P298：J06 融合式 C2 Mask–TopK–Sampling Kernel

研究：

在保持完整 Dense LM Head 的前提下，融合：

- C2 Mask。
- Temperature。
- Softmax。
- Top-K。
- Top-P。
- Sampling。

对照：

- PyTorch 分步执行。
- Triton 分步执行。
- 普通融合 Kernel。
- 新的 C2-aware Sampling Kernel。

必须逐 Token 验证概率和采样正确性。

主要指标：

- Kernel Latency。
- Kernel Launch 数。
- 显存访问。
- Token/s。
- 端到端吞吐。

## P299：J07 带误差证书的合法 Token Top-K

研究：

- 分块候选选择。
- 上界估计。
- 候选组筛选。
- 精确 Top-K 认证。
- 动态合法集合。

对照：

- torch.topk。
- Radix Select。
- 完整排序。
- GPU Block Top-K。
- 新算法。

必须输出精确结果，不能只报告近似 Top-K。

## P300：J08 GPU 常驻确定性约束采样

研究：

- GPU RNG。
- Counter-based Random Number Generation。
- 每请求随机数流。
- C2 Mask。
- Sampling。
- GPU 状态更新。

对照：

- CPU Sampling。
- 普通 GPU Sampling。
- GPU 融合 Sampling。
- 新的确定性采样器。

必须验证 Batch 变化时的可复现性。

## P301：J09 动态 CUDA Graph Plan Buffer

研究：

- 最大 Shape Graph。
- Device-side Plan Buffer。
- Active Row。
- 动态 C2 Mask。
- KV Page 映射。
- Graph Replay。
- 安全回退。

对照：

- Eager。
- 固定 Shape CUDA Graph。
- 多 Graph Variant。
- Hybrid JIT-CUDA Graph。
- 新的 Plan Buffer。

必须查重 PolyGraph。

## P302：J10 Ragged Attention

研究：

- 变长序列 Packing。
- Ragged KV Layout。
- 动态 Offset。
- Page 映射。
- Padding 消除。
- C2 状态 Sidecar。

对照：

- Padding Batch。
- PagedAttention。
- FlashInfer。
- Ragged Attention。
- 新布局。

主要指标：

- Attention Latency。
- KV 显存。
- Padding Waste。
- Token/s。
- P95。

---

# 六、P303–P307：运行时与可靠性

## P303：J11 Copy-on-Write Branch KV

研究：

- 公共前缀 KV 共享。
- 分支 Copy-on-Write。
- C2 状态快照。
- 分支独立更新。
- KV Page 回收。

对照：

- 独立 Beam KV。
- Trie-Based Beam Search。
- 普通 Paged KV。
- 新方法。

必须明确与 EMNLP 2025 Trie-Based Beam Search 的算法差异。

## P304：J12 精确中断与恢复

研究：

- KV Cache Checkpoint。
- C2 State Snapshot。
- RNG Snapshot。
- Token Prefix。
- 请求恢复。
- 跨 GPU 迁移（仅在硬件允许时）。

对照：

- 从头重生成。
- 全量保存。
- 普通 KV Offload。
- 新的精确恢复机制。

主要指标：

- 恢复时间。
- 重新计算 Token。
- Checkpoint 大小。
- 恢复正确率。
- 恢复成本。

## P305：J13 确定性 Replay

研究：

- 逐步 Token 日志。
- C2 状态摘要。
- RNG 计数器。
- Mask 校验。
- CPU/GPU 差异定位。

对照：

- 普通日志。
- 完整状态保存。
- 普通 Fuzzing。
- 新的确定性 Replay。

主要指标：

- 重放正确率。
- 首个差异定位准确率。
- 日志开销。
- 故障诊断时间。

## P306：J14 SIMD CPU Parser

研究：

- Token 向量化分类。
- Branchless 解析。
- Endpoint 验证。
- Bitset。
- 批量状态更新。

对照：

- 原始 Scalar C2。
- 优化 C++。
- SIMD。
- GPU C2。

主要指标：

- 每请求 CPU 时间。
- 状态更新吞吐。
- 多请求 Batch 时间。
- CPU 利用率。

## P307：J15 周期图状态 JIT 特化

研究：

- 常见周期边事件特化。
- 端点引用路径。
- 周期闭合热路径。
- 运行时状态特化。
- 通用 C2 回退。

对照：

- 原始 C2。
- 手工优化 C++。
- Gram2Token。
- 新 JIT 特化。

必须证明不是普通 Grammar JIT 的工程移植。

---

# 七、P308–P312：CIF 重建与系统流水线

## P308：J16 增量 SLICES-to-CIF 重建

研究：

- 增量 Token 解析。
- 部分周期图维护。
- 重建中间状态。
- 几何变量依赖。
- 后缀追加。
- 失效与回退。

对照：

- 原始 P96 全量重建。
- 增量 Parser。
- 新增量重建。

必须保证最终 CIF 与原始全量重建结果一致。

## P309：J17 Work-Stealing CIF 重建

研究：

- 任务队列。
- Worker 负载。
- 动态任务拆分。
- Work Stealing。
- NUMA 亲和性。

对照：

- Serial。
- Static Process Pool。
- FIFO。
- 普通 Dynamic Queue。
- Work Stealing。

主要指标：

- CIF/min。
- P95 重建时间。
- CPU 利用率。
- Worker 空闲时间。

## P310：J18 GPU 周期几何验证

研究：

- 周期邻居搜索。
- 晶胞坐标转换。
- 原子最小距离。
- 周期镜像检查。
- 批量候选验证。

对照：

- P96 CPU。
- 现有科学计算库。
- 普通 GPU Pairwise Distance。
- 新 GPU Kernel。

必须与独立高精度参考结果比较。

## P311：J19 残差证书混合精度几何求解

研究：

- FP32 快速求解。
- Residual 计算。
- 误差界。
- FP64 精化。
- 自适应精度选择。

对照：

- FP64。
- FP32。
- TF32。
- 固定混合精度。
- 新的残差证书方法。

主要指标：

- 求解时间。
- 误差。
- 失败率。
- 高精度回退比例。
- 端到端 CIF 重建成本。

## P312：J20 跨阶段 Backpressure 调度

研究：

- GPU 生成队列。
- CPU CIF 队列。
- ALIGNN 属性评价队列。
- D4 候选选择队列。
- 内存占用。
- 动态 Worker。
- 生产者消费者速率。

对照：

- 静态流水线。
- FIFO。
- 固定 Worker。
- 普通异步队列。
- 新的 Backpressure Scheduler。

主要指标：

- 端到端合格唯一 CIF/min。
- GPU Idle Time。
- CPU Queue Length。
- P95/P99。
- 内存峰值。
- 请求完成率。

不能简单拒绝复杂请求来改善延迟。

---

# 八、统一实验要求

## 8.1 20 项全部完成最低探索

每个方向必须至少完成：

- 文献查新。
- 算法定义。
- 源码审计。
- 数据审计。
- 最小实现。
- CPU 或 GPU Pilot。
- 强基线。
- 失败记录。
- GO/STOP 裁决。

不能只做 Top 5 就停止其他 15 项的基本探索。

如果方向必须依赖 GPU，而 GPU 不可用：

先完成 CPU 原型、编译和正确性检查。

标记 BUDGET_LIMITED 或 HARDWARE_BLOCKED。

不得把未运行标记为 STOP。

## 8.2 强基线要求

生成方向：

- MatterGPT。
- MatterGPT+C2。
- MatterGPT+C2+D4。

推理方向：

- 原始 Dense 推理。
- 现有 C2 执行。
- 适用的公开强基线。

GPU 方向：

- PyTorch。
- Triton。
- CUDA。
- CUTLASS。
- 适用的官方优化实现。

重建方向：

- 原始 P96。
- 普通 CPU 并行。
- 现有科学计算库。

必须按实际方向选择基线，不要求不相关的基线参与比较。

## 8.3 正确性

所有新 GPU Kernel：

- 逐输入对照。
- 多 Shape。
- 多 Dtype。
- 边界情况。
- 数值误差。
- 并发测试。

所有新 C2 实现：

- Token 级状态一致性。
- 合法集合一致性。
- EOS 一致性。
- 周期边一致性。
- 自镜像边。
- 多重边。
- 反向边。
- Gauge 规约。

所有新 CIF 重建方法：

与 P96 原始参考实现比较。

不能以性能换取错误结构。

## 8.4 统计

生成算法：

以独立组成和属性目标为主要统计单位。

系统算法：

使用多组独立请求轨迹和工作负载。

GPU Kernel：

使用独立 Shape 和重复测量。

报告：

- 平均值。
- 中位数。
- P95。
- 95% CI。
- 配对差异。
- 多重比较校正（适用时）。

不能把同一请求下的多个 Token 当成独立统计样本。

---

# 九、P313：最终综合报告

P313 必须对 20 个新方向逐项裁决。

## 9.1 最终总表

| 编号 | 方法 | 核心算法 | 强基线 | 实测收益 | 95% CI | 计算成本 | 原创性 | 裁决 |
|---|---|---|---|---|---|---|---|---|

## 9.2 最终排名

选出：

第一名：最适合第二创新点。

第二名：独立备选。

第三名：下一批最值得继续研究。

如果 20 项全部失败，明确报告。

不能为了满足数量要求强行选一个。

## 9.3 论文建议

第一创新点：

C2 动态周期拓扑约束解码。

第二创新点：

只有经过实际验证的方向才能填写。

D4：

继续作为系统模块。

必须回答：

1. 第二项贡献是否具有独立算法机制？
2. 是否超过最强强基线？
3. 是否具有实际收益？
4. 是否与 C2 构成统一研究主题？
5. 是否具备硕士论文适配性？
6. 是否需要独立确认？
7. 如果全部失败，下一批 20 项应避开什么？

## 9.4 最终交付文件

项目目录：

@PROJECT_ROOT@/experiments/P291_P313_new_twenty_directions/

最终生成：

1. P313_README.md
2. P313_P290_Backlog_Status.md
3. P313_System_Profile.md
4. P313_Literature_Audit.md
5. P313_20_Directions_Comparison.csv
6. P313_20_Directions_Results.md
7. P313_Model_Inference_Results.csv
8. P313_GPU_Kernel_Results.csv
9. P313_Runtime_Results.csv
10. P313_CIF_Reconstruction_Results.csv
11. P313_Quality_Guardrails.csv
12. P313_Paired_Effects.csv
13. P313_Compute_Cost_Summary.md
14. P313_Top5_Comparison.csv
15. P313_Independent_Confirmation.csv
16. P313_Algorithm_Novelty_Audit.md
17. P313_Claim_Evidence_Matrix.md
18. P313_Second_Contribution_Ranking.md
19. P313_Thesis_Recommendation.md
20. P313_GO_STOP_Decision.md
21. P313_Next_20_Directions_Registry.csv
22. SHA256SUMS

每个方向保留：

- 源码。
- 配置。
- 论文链接。
- 训练或运行日志。
- 原始数据。
- Benchmark。
- GPU Profile。
- CPU Profile。
- 失败记录。
- 统计脚本。
- 最终报告。

不得覆盖 P0–P290。

不得伪造结果或路径。

---

# 十、资源预算

本轮建议 GPU 总预算上限：

**12 GPU·h。**

历史 P290 的 I07 补测单独计算，最多 0.5 GPU·h。

新一批预算：

| 阶段 | GPU·h |
|---|---:|
| J01–J05 | 3 |
| J06–J10 | 3 |
| J11–J15 | 1 |
| J16–J20 | 2 |
| Top 5 公平对照与补测 | 3 |
| 合计 | 12 |

预算为上限，不要求全部使用。

优先使用实际空闲的独占 H20。

启动前检查：

- GPU 使用率。
- 显存。
- 当前进程。
- 其他共享任务。
- CUDA 环境。

不得杀死其他进程。

如果没有独占 GPU：

继续 CPU 实验、源码审计、正确性测试和离线编译。

正式 GPU 性能数据必须在可控负载下采集。

不能将 CPU 模拟结果当成 GPU 实测。

如果资源不足，标记 BUDGET_LIMITED，不得误判为 STOP。

---

# 十一、执行纪律

1. C2 始终作为第一创新点。
2. 不得将其他独立研究主题替换 C2。
3. 20 个方向全部完成初步探索。
4. 不允许只做 Top 5。
5. 不重复 P268–P290 的已完成方向。
6. P290 待 GPU 项目保持独立状态。
7. 不强行融合不相关算法。
8. 不把已有论文方法简单改名。
9. 不把编译通过当作性能收益。
10. 不把单 Kernel 加速当作端到端收益。
11. 不把 CPU 原型当作 GPU 验证。
12. 不把正确性测试通过当作算法创新。
13. 不因 GPU 资源不足而伪造实验结果。
14. 每项失败后继续下一项。
15. 允许本轮 20 项全部失败，之后继续寻找下一批 20 项。

---

# 十二、立即开始执行

第一步：完成 P291，整理 P290 的六项待 GPU 测试及系统性能瓶颈。

第二步：完成 P292，进行 20 项新方向的查新和实现可行性审计。

第三步：P293–P312 逐项开展 J01–J20 的独立实验。

第四步：每项至少完成一个真实 Pilot 或明确阻断证据。

第五步：选出 Top 5 进行公平强基线对照。

第六步：对具有正向收益的候选开展独立验证。

第七步：完成 P313 最终研究报告。

不需要逐项等待人工确认。

某个方向 STOP 后继续下一项。

不得在 GPU 不可用时强行启动需要实机的实验。

**最终目标：保持 C2 为第一创新点，从第二批 20 个全新方向中找到一个具有独立算法机制、可量化实际收益、超过强基线、并且能够与结构化自回归生成形成完整硕士论文的第二创新点。**

如果本轮 20 项全部失败，必须生成下一批 20 项的去重登记表，不能重复前两批的研究内容。