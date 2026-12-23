# N11 周期图无同构增量生成

## 适用问题与历史边界

在 C2 轨迹完成之前发现落在同一周期商图等价类的候选，并在保持合法扩展和生成目标的条件下复用或避免计算。

P10 已有静态 E2 去重。P120 讨论同拓扑的几何多解，P123–P124 给出带周期标签的多重边与规约身份。P109 已验证相同边集的边序会影响 logits。这里新增测试的是规范构造路径和在线剪枝的必要条件。 [voltage_graph.py](../../../experiments/20261121_compute-1_mattergpt_p10/src/voltage_graph.py)、[P120_Symmetry_Equivalence_Analysis.md](../P120_periodic_geometry_feasibility/P120_Symmetry_Equivalence_Analysis.md)、[P109_GO_STOP_Decision.md](../P109_frozen_same_state_prediction/reports/P109_GO_STOP_Decision.md)

## 数学模型

E2 固定商图及商胞指数。以列向量表示边 (u,v,t) 且邻接位于 v+t，节点规约 k 后 t′=t+k_u−k_v。坐标换基写作 t′=Ut，U∈GL(3,ℤ)。反向边是 (v,u,−t)，保留元素色、非零周期自环与不同平移标签的平行边。E1 是字符串层证据，E3 是几何层结构匹配。

## 算法与正确性

按带色骨架分桶，先颜色细化再枚举剩余节点置换。每个非自环边端点对减去边电压的组质心梯度，保留成对差分与循环电压。穷举独立锚向量符号和基，比较有理坐标及整数行格 HNF 规范元组。超工作上限返回 UNKNOWN。有限字母表上用带标记边的规范最小像确定可接受父节点并合并兄弟轨道。

在有限控制问题里，组作用保持边字母表和删除操作，规范边轨道随同构协变。对每个孩子删去该轨道代表所得父类，由归纳必经过其规范代表，兄弟去重保留一个扩展。对真实 C2，同构图前缀还可能拥有不同的剩余 Token、端点半边，GL 变换后的标签也可能超出 {−1,0,1}。例如同一图由一次和重复插入得到，余 1 slot 的状态仅能结束，余 4 slot 的状态仍可加入一条边。即使合法后继相同，冻结 Transformer 仍可对两前缀给出不同概率。生产剪枝需证明一个保持条件分布与后继转移的映射，或重新定义图类目标并校正路径质量。有限控制证明仅覆盖它自己的固定字母表。

## 协议

以 P115 的正式 MLE+C2 历史池为主，P116 C2 与 P159-S 两个 Screen 作独立视角。重复只在同目标同采样池 K8 内计算。另比较普通字符串和前缀复用，严格保留 UNKNOWN 与无法解析请求。

## CPU 与历史结果

| 历史队列 | E2 重复/可解析 | 比率与目标分组 95% CI | 全请求 | 完全相同 Token | 显示规约去重 | 新增跨表示重复 | 全知 Token | 图已完整之后 | 精确比较次数 |
|---|---|---|---|---|---|---|---|---|---|
| P115_C2_MLE | 595/2488 | 23.91% [17.61%, 30.46%] | 2496 | 362 | 380 | 233 | 15.886% | 0.195% | 830 |
| P116_C2 | 6/3026 | 0.20% [0.03%, 0.40%] | 3072 | 4 | 5 | 2 | 0.110% | 0.001% | 30 |
| P159S_BPE | 144/1016 | 14.17% [9.13%, 19.74%] | 1024 | 111 | 115 | 33 | 6.180% | 0.084% | 148 |
| P159S_PEAR | 143/1002 | 14.27% [9.21%, 19.84%] | 1024 | 111 | 112 | 32 | 6.249% | 0.087% | 189 |

- 主队列重复按全部请求为 595/2,496（23.84%），按可解析请求为 595/2,488（23.91%）。分母口径分别保留。测得 830 次精确 E2 判定，未知 0。主队列 E2 分类本身耗时 94.21 秒。P116、BPE、PEAR 各以自身候选池与模型为口径。
- 全知删尾的分母是有效记录的 post-prompt Token 步数，无法换算成 GPU·h。已知整图之后主队列 595 步、P116 仅 6 步，多数也没有安全机会。主队列的重复整图案例各只剩终止步可节省。
- 已知变换 144 组，新规范器可在工作上限内判定 102 组，102/102 规范元组一致，42 组标 UNKNOWN。其中 P10 独立判定还能认证 40 组，其余 2 组也报告 UNKNOWN。三个反例均通过。固定 12 边字母表上 1–5 边的 1,585 个标号边集合，分别得 7、36、115、255、406 个类，零误删类。
- 历史 K8 池的成功端点在 E2 分组内没有观察到多个已评 E3。P10/P120 的几何多解证据限制了结论，实际系统禁止用 E2 自动保留首个 CIF。


[P160_N11_Isomorphism_Test.csv](P160_N11_periodic_isomorph_free_generation/P160_N11_Isomorphism_Test.csv)、[Canonical_Parent_Exhaustive.csv](P160_N11_periodic_isomorph_free_generation/Canonical_Parent_Exhaustive.csv)、[P160_N11_Pruning_Results.csv](P160_N11_periodic_isomorph_free_generation/P160_N11_Pruning_Results.csv)、[Historical_E2_Comparisons.csv](P160_N11_periodic_isomorph_free_generation/Historical_E2_Comparisons.csv)、[Per_Group_Oracle.csv](P160_N11_periodic_isomorph_free_generation/Per_Group_Oracle.csv)、[N11_Target_Bootstrap.csv](P160_N11_periodic_isomorph_free_generation/N11_Target_Bootstrap.csv)

## 裁决

IMPLEMENTATION_BLOCKED。真实解码器中的合法扩展与概率都无法仅由周期同构类决定。四个队列的晚期节省机会均小，暂不实施真实解码剪枝。
