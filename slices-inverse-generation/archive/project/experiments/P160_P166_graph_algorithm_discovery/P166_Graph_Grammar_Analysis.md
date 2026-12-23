# N15 周期图文法自动归纳

## 适用问题与历史边界

从训练图自动学带整数绕行约束、可复用接口端口的周期产生式，测量相对固定事件 N07 和通用频率文法的增量。

N07/P159 已固定每条边事件化并完成 BPE 评估。N15 的候选是在此上学习多边组合规则，不能把固定事件编码再算一遍。 [GO_STOP_Decision.md](../P147_P153_next_generation_algorithm_discovery/N07_hierarchical_periodic_tokenizer/GO_STOP_Decision.md)

## 数学模型

三角规则保留类型化接口 (u,v,w)、两条有向平移与绕行量 g=t_uv+t_vw−t_uw。由 t_uw=t_uv+t_vw−g 恢复第三条边。g 抵消节点规约，基变换下按 U 协变。

## 算法与正确性

固定 128 条周期频率或 MDL 式规则，从 Train 构造。比较固定单边事件、同容量非周期频次基线和 BPE。每次匹配记录类型、端口、边和输出字段，按固定顺序避免边重用。

合法语域内整数逆运算恢复周期边多重集。每次展开后检查 frozen C2 合法性。压缩允许改变边序。对所有 GL(3,ℤ) 基变换共享同一个规则字典尚未验证。

## 协议

Train 19,508 条，Validation 512 条，分别比较词元、事件与描述字段。预注册最少节省 10% 的事件单元。

## CPU 与历史结果

| 字典 | 覆盖/512 | 新事件 | 固定事件 | BPE Token | 事件节省 | 字段节省 | 字典字段 |
|---|---|---|---|---|---|---|---|
| nonperiodic_root_freq | 121 | 30243 | 31197 | 43597 | 3.06% | 1.31% | 896 |
| periodic_freq | 78 | 30483 | 31197 | 43597 | 2.29% | 1.48% | 896 |
| periodic_mdl | 92 | 30559 | 31197 | 43597 | 2.05% | 1.32% | 896 |

字典来自 48,402 个周期三角规则实例。每类都使用 128 条规则。512/512 力求周期边多重集复原，确认 C2 逐 Token 回放。事件单位和 BPE Token 没有等效成本，不可用其比值直接估计模型吞吐。周期频率字典从总字段量 72,551 节约 1,071 字段，扣除仅按字段计的 896 字典字段后为 175（0.24%）。字典序列化/执行开销未计入。

[N15_Heldout_Production_Coverage.csv](P162_N15_N16_hierarchical_graph_generation/N15_Heldout_Production_Coverage.csv)、[N15_Train_Only_Rule_Dictionaries.json](P162_N15_N16_hierarchical_graph_generation/N15_Train_Only_Rule_Dictionaries.json)

## 裁决

STOP。周期规则有可逆性，但词元表示的增量低于门槛且不优于通用非周期频率规则。没有执行生成、训练或材料质量评估。
