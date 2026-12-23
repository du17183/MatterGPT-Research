# P247 冻结 I16 重演

I16 在 P246 已经执行前缀条件预测。真实实现先由完整目标图的边数选择一个位置，n_atoms + 3⌊E_raw/2⌋，再用 MatterGPT 的 ln_f 隐状态预测六维完整图统计。用到 log1p 原始边数、有限商图分量数、最大分量 winding 秩、最大端点多重边重数的 log1p、平均度、度≥6 的比例。它没有显式剩余量标签、在线阶段抽取或者多阶段损失，完整目标图只用于监督和决定读出位置。等参数负控在长度桶内置乱六维标签。

旧代码在钩子的条件槽仍存在时直接用 pos 取索引，因此读到的是少消费一个 SLICES Token 的真实状态。由完整边数选位还会泄露读出时点的选择信息。例如当节点块已知时，位置给出原始边数的两值区间。旧结果保留并逐位复现。新探针用在线事件选点，按 [BOS＋已消费 Token] 的最后一个元素取模型输出，计入额外条件槽。第一次新探针索引对齐失败已留痕，修复后未改 3e-5 数值门。

主头与辅助线性头共享可训练骨干。辅助头独有 96×6+6=582 个参数。训练损失为 L_AR+0.1·标准化 MSE，各分量用训练样本均值和方差，标准差下限 .05。P246 两臂用同 128 更新、每臂 136,362 有效 Token。推理只加载骨干和 AR 头，辅助头在生成之前卸除。按一次乘加为 2 FLOP，辅助头每样本读出前向约 1,152 FLOP，另有标准化目标构造和反传，未做系统 FLOP profiler。

| 旧产物 | 新旧 SHA 完全一致 | 张量或 CSV 逐位一致 |
| --- | --- | --- |
| I16.pt | True | True |
| I16_aux.pt | True | True |
| I16_learning.csv | True | True |
| I16_null.pt | True | True |
| I16_null_aux.pt | True | True |
| I16_null_learning.csv | True | True |

I16 端点 93/96，置乱 88/96，合理唯一差 +5.21 pp，配对 95% CI [0.00,+10.42] pp。对同 Token 普通 MLE 为 93/96 对 92/96，+1.04 pp，区间 [0.00,+3.13] pp。只重演两臂梯度训练和历史逐目标统计。本次没有重生成旧端点。历史 768 条包含主比较的 576 条和 I16 补测的 192 条，重建、属性及失败证据按两批保留。

[I16 源码](../../P225_P246_twenty_algorithm_discovery/src/invariant_pilot.py) · [P246 端点报告](../../P225_P246_twenty_algorithm_discovery/P246_final_decision/P246_GO_STOP_Decision.md) · [身份清单](../P247_i16_reproduction_and_prefix_audit/i16_replay_receipt.json) · [时序修复失败日志](../logs/prefix_audit.log)
