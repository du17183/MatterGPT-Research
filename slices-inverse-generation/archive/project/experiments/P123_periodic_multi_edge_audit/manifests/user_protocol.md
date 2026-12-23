# P123：Periodic Multi-Edge Representation Audit
## SLICES 周期多重边信息保留与几何重建可行性研究

### 一、研究目标

本阶段正式探索 I02：

**Periodic Multi-Edge Representation Learning（周期多重边表示学习）**

核心研究问题：

在 SLICES 周期商图中，同一对原子节点可能通过不同的周期平移标签连接。

例如：

e1 = (i, j, n1)

e2 = (i, j, n2)

其中 n1、n2 属于整数周期平移向量，且 n1 不等于 n2。

这两条边虽然拥有相同的节点端点，但对应不同的周期镜像关系。

需要回答：

1. 当前 SLICES 解码是否保留了所有周期多重边？
2. 周期多重边在图预处理、数据加载、Batch 和模型编码过程中是否被合并？
3. 现有 GNN/Transformer 是否真正利用了不同周期平移标签？
4. 周期多重边是否包含对连续几何重建有价值的信息？
5. 如果保留多重边，是否能改善几何重建？
6. 是否值得进一步设计 Node-Edge 或 Periodic Multi-Edge Transformer？

本阶段只做数据、代码和表示审计。

**不启动模型训练，不使用 GPU，不修改 C2，不修改历史 Checkpoint。**

---

### 二、研究背景与数学定义

周期晶体图中的边不能仅表示为：

e = (i, j)

必须同时保留整数周期平移标签：

e = (i, j, n_ij)

其中：

n_ij = (n_x, n_y, n_z)

表示周期镜像平移。

按照当前项目的坐标约定：

r = fH

一条周期边对应的几何向量为：

d_ij = (f_j + n_ij - f_i)H

注意：实际代码可能使用相反的平移标签约定，必须从原始 SLICES 解码器和周期图构造代码中确认符号，不能直接假设。

对于无向周期图，反向边应满足：

(i, j, n) ↔ (j, i, -n)

同一端点对的不同周期镜像：

(i, j, n1)、(i, j, n2)

必须分别保留。

还需要特别检查自镜像边：

(i, i, n)，其中 n 不为零向量。

这类边不能被当成普通自环删除。

本阶段将以下情况区分开：

A. 真正的周期多重边：
端点相同，但周期平移标签不同。

B. 完全重复边：
端点和周期平移标签都相同。

C. 反向重复边：
端点顺序反转，周期标签同步取负。

D. 普通自环：
(i, i, 0)。

E. 周期自镜像边：
(i, i, n)，n 不为零。

不得将 B、C、D 错误统计为真正的周期多重边。

---

### 三、阶段 A：历史代码和数据审计

重点读取：

P122：
@PROJECT_ROOT@/experiments/P122_20_algorithm_discovery/

I01：
@PROJECT_ROOT@/experiments/P122_20_algorithm_discovery/I01_residual_geometry_transformer/

P120：
@PROJECT_ROOT@/experiments/P120_periodic_geometry_feasibility/

P121：
@PROJECT_ROOT@/experiments/P121_periodic_geometry_pilots/

重点检查：

1. 原始 SLICES 解析器。
2. 周期商图构造代码。
3. 原子节点和边索引生成代码。
4. 周期整数平移标签生成代码。
5. Graph Data / PyG Data / DGL Graph 等数据结构。
6. 图 Batch 构造代码。
7. Graph Coalescing。
8. Edge Deduplication。
9. Edge Attribute Aggregation。
10. GNN Message Passing。
11. Transformer Attention 输入。
12. I01 中关闭周期边的消融实现。

必须追踪完整数据路径：

原始 SLICES
→ 周期商图
→ edge_index
→ edge_attr
→ 图预处理
→ Batch
→ 模型输入
→ Message Passing / Attention。

对于每一步，记录：

- 节点数量。
- 边数量。
- 周期平移标签数量。
- 多重边数量。
- 重复边数量。
- 不同周期镜像数量。
- 是否发生合并。
- 是否发生删除。
- 是否发生属性聚合。
- 最终进入模型的边信息。

特别注意：

即使 edge_index 保留重复端点，模型也可能在 scatter sum、mean、max 或 Attention 聚合时丢失周期镜像之间的区别。

不能只检查数据结构，还必须检查最终模型实际使用的信息。

输出：

P123_Source_Code_Audit.md

P123_Data_Pipeline_Audit.md

---

### 四、阶段 B：真实数据周期多重边统计

首先复核 P122 I01 的数据：

- 500 条历史请求。
- 495 条认证的真实几何配对。
- 105 条独立测试样本。

然后尽可能扩展到完整的 25,225 条真实几何标签数据。

所有统计必须基于原始周期商图，而不是经过可能已经丢失信息的预处理图。

对每个结构：

1. 读取节点和周期边。
2. 统一边方向。
3. 对反向边进行规范化。
4. 按端点对分组。
5. 统计不同周期平移标签。
6. 区分重复边和真正多重边。
7. 统计周期自镜像边。

需要输出以下指标：

| 指标 | 含义 |
|---|---|
| Total Graphs | 图数量 |
| Total Edges | 原始周期边数量 |
| Unique Endpoint Pairs | 不同端点对数量 |
| Multi-edge Endpoint Pairs | 存在多重边的端点对数量 |
| Multi-edge Ratio | 多重边端点对比例 |
| Max Multiplicity | 最大多重边数量 |
| Mean Multiplicity | 平均多重边数量 |
| Non-zero Translation Ratio | 非零周期平移边比例 |
| Self-image Edge Count | 周期自镜像边数量 |
| Duplicate Edge Count | 完全重复边数量 |
| Reverse Edge Consistency | 正反向边一致率 |

进一步统计：

- 不同原子数的图。
- 不同元素组成的图。
- 不同晶系编码的图。
- 不同周期平移向量的分布。
- 不同多重边数量对应的几何重建误差。

必须分别统计 Train、Validation、Test。

不能把同一规范化结构的不同表示当成独立样本。

输出：

P123_Multi_Edge_Statistics.csv

P123_Translation_Distribution.csv

P123_Multi_Edge_Analysis.md

P123_Examples.jsonl

---

### 五、阶段 C：周期多重边信息是否真的丢失？

这是本阶段最重要的部分。

建立以下数据处理版本：

B0：Raw Periodic Multigraph

完整保留：

(i, j, n_ij)

B1：Endpoint-only Graph

仅保留：

(i, j)

忽略周期平移标签。

B2：Coalesced Endpoint Graph

将相同端点对的不同周期边合并为一条边。

B3：Aggregated Periodic Edge Graph

保留不同周期标签，但在消息传递前进行属性聚合。

B4：Full Periodic Multi-Edge Graph

完整保留每条边及其独立周期标签。

对每种版本检查：

1. 节点数量是否改变。
2. 边数量是否改变。
3. 周期标签是否保留。
4. 不同周期镜像是否能够区分。
5. 反向边关系是否正确。
6. Batch 后是否保持原始信息。
7. 消息聚合后是否仍然保留必要信息。

特别检查当前 I01 的代码：

关闭周期边后，RMS 由 0.02987 变成 0.02975。

需要确认关闭周期边具体关闭了什么：

- 删除周期标签？
- 删除周期边？
- 删除边特征？
- 仅关闭边 Attention？
- 仍然保留普通端点关系？

不能把不同消融操作混为一谈。

如果 I01 的关闭周期边操作与 B1 或 B2 不一致，必须重新建立准确对照。

输出：

P123_Representation_Comparison.md

P123_Information_Loss_Report.md

---

### 六、阶段 D：构造最小可验证案例

不使用 GPU。

建立至少以下四类人工周期图：

Case 1：单一端点对、单一周期边。

Case 2：相同端点对、两个不同周期平移标签。

Case 3：相同端点对、多个不同周期镜像。

Case 4：包含周期自镜像边的结构。

对于每个案例：

1. 构造原始周期图。
2. 构造 Endpoint-only 图。
3. 构造 Coalesced 图。
4. 构造完整 Multi-edge 图。
5. 检查每条边的几何向量。
6. 检查反向边。
7. 检查周期平移关系。
8. 检查图等价性。

还需要构造一个受控信息丢失实验：

固定节点和端点对，只改变周期平移标签。

验证：

- 原始多重边表示能否区分。
- Endpoint-only 表示能否区分。
- Coalesced 表示能否区分。

不能仅凭两个图的边数量不同，就声称信息损失。

必须证明丢失的信息确实影响几何边向量或后续几何预测。

输出：

P123_Toy_Graph_Tests.md

P123_Toy_Graph_Results.json

---

### 七、阶段 E：多重边信息与几何重建误差的关系

复用 P122 I01 已认证的 495 条配对数据。

重点分析：

1. 多重边比例与坐标 RMS 的相关性。
2. 周期平移向量数量与几何重建误差的关系。
3. 多重边较多的图是否更容易出现重建错误。
4. 相同端点对被合并后，几何边长度信息是否发生变化。
5. 多重边信息是否与晶胞度量误差有关。
6. 不同图规模下，多重边的影响是否不同。

使用：

- Spearman 相关。
- 按规范化图分组的 Bootstrap。
- 分层统计。
- 置信区间。

注意：

这些结果只能说明统计关联，不能直接说明因果关系。

如果多重边比例与重建误差没有关联，也不代表多重边信息完全无用，但需要进一步降低该方向的优先级。

输出：

P123_Geometry_Error_Association.md

---

### 八、阶段 F：文献查新

重点检查：

1. Periodic Multigraph Representation。
2. Crystal Graph Periodic Image Edges。
3. Multi-edge Message Passing。
4. Periodic Graph Neural Networks。
5. Edge-centric Graph Transformer。
6. Line Graph Neural Networks。
7. Cycle-aware Graph Transformer。
8. Crystal Structure Geometry Reconstruction。

特别核查：

- GPTrans 原论文。
- Matformer。
- CrystalFlow。
- Crystalite。
- 其他周期晶体图网络。

研究它们是否：

- 保留同端点对的不同周期镜像。
- 将周期标签作为独立边特征。
- 在消息聚合时合并多重边。
- 使用 Edge-centric 表示。
- 显式建模周期镜像间的关系。

不能仅因为论文没有使用 Multi-Edge 这个名称，就认定它没有相同机制。

输出：

P123_Literature_Audit.md

---

### 九、阶段 G：GO / STOP 裁决

根据实际审计结果判断。

#### GO

同时满足：

1. 数据中存在足够数量的真实周期多重边。
2. 当前预处理或模型确实丢失了部分周期镜像信息。
3. 丢失的信息与连续几何具有明确关系。
4. 完整保留多重边能够提供不同于普通端点图的表示能力。
5. 存在合理的独立测试样本支持后续实验。

允许进入 I02-B 小规模模型实验。

#### CONDITIONAL GO

满足：

- 多重边确实存在。
- 当前表示存在部分信息损失。
- 但真实样本数量或几何影响证据不足。

只允许继续做 CPU 或极小规模 Pilot。

#### STOP

出现以下情况：

1. 当前流程已经完整保留所有多重边信息。
2. 预处理没有发生实质信息损失。
3. 多重边在真实数据中极少。
4. 相关周期镜像信息对几何重建没有可验证价值。
5. 已有方法已经完整实现相同机制，且没有新的算法差异。

如果 STOP，不得通过更换 Transformer 结构、增加 Attention 或增加 Loss 强行继续。

---

### 十、如果 I02-A 通过，准备 I02-B 但暂不自动训练

如果 P123 得到 GO，只生成下一阶段实验设计。

I02-B 候选对照：

| 编号 | 表示方法 | 网络 |
|---|---|---|
| B0 | Endpoint-only | GNN |
| B1 | Periodic Multi-edge | GNN |
| B2 | Endpoint-only | Transformer |
| B3 | Periodic Multi-edge | Transformer |

要求：

- 相同模型参数量。
- 相同训练预算。
- 相同初始化。
- 相同数据划分。
- 相同训练 Seed。
- 相同评价指标。

先验证：

1. 多重边表示的独立贡献。
2. Transformer 相对 GNN 的额外贡献。
3. 多重边与 Attention 是否存在交互。

只有 B1 明显优于 B0，才继续比较 B3。

不能直接将 B3 的结果归因于 Transformer 或多重边。

I02-B 需要单独生成实施计划、预计成本和 GO/STOP 门槛，等待下一阶段授权。

---

### 十一、资源管理

本阶段：

- GPU 使用量必须为 0。
- 不训练模型。
- 不修改正式代码。
- 不修改历史数据。
- 不修改 C2。
- 不修改 I01 结果。
- 不覆盖历史 Checkpoint。
- 优先使用 CPU。
- 不重新运行完整 SLI2Cry 大规模重建。

所有实验只读运行，必要的测试代码放入独立工作目录。

原始数据和历史文件保持冻结。

---

### 十二、最终交付

建立目录：

@PROJECT_ROOT@/experiments/P123_periodic_multi_edge_audit/

交付：

1. P123_Source_Code_Audit.md
2. P123_Data_Pipeline_Audit.md
3. P123_Multi_Edge_Statistics.csv
4. P123_Translation_Distribution.csv
5. P123_Multi_Edge_Analysis.md
6. P123_Representation_Comparison.md
7. P123_Information_Loss_Report.md
8. P123_Toy_Graph_Tests.md
9. P123_Toy_Graph_Results.json
10. P123_Geometry_Error_Association.md
11. P123_Literature_Audit.md
12. P123_Optional_I02B_Protocol.md
13. P123_GO_STOP_Decision.md
14. SHA256SUMS

保存：

- 原始图结构样本。
- 完整周期边列表。
- 规范化边列表。
- 多重边统计脚本。
- 信息丢失测试脚本。
- 反向边测试。
- 几何向量计算结果。
- 统计分析代码。

全部结果必须能够从原始数据重新计算。

---

### 十三、最终研究目标

本阶段只回答一个核心问题：

**SLICES 周期商图中的多重周期镜像边，是否包含现有图表示没有充分利用的连续几何信息？**

如果答案成立，下一步才研究：

Periodic Multi-Edge GNN / Transformer。

如果答案不成立，停止 I02，继续 I03 Cycle-Space Token Transformer。

本阶段不要求获得正向结果。

**优先发现真实的信息缺失，再设计算法补足；不要先设计复杂网络，再寻找可以解释它的理由。**