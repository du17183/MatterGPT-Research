# P123 原始周期多重边源码审计

## 解码、符号与原生几何

| 阶段 | 实际代码 | 保留与改变 |
| --- | --- | --- |
| 带标签周期图 | [SLICES core.py:177](../../repositories/SLICES-v4.0.2/src/slices/core.py#L177)、[core.py:911](../../repositories/SLICES-v4.0.2/src/slices/core.py#L911) | EconNN 等策略创建 pymatgen StructureGraph，多条镜像边有独立 to_jimage，编码时按边遍历。原构图的邻居选择范围与还原给定 SLICES 的完整边范围分开。 |
| Strategy 4 原始解析 | [core.py:274](../../repositories/SLICES-v4.0.2/src/slices/core.py#L274)、[core.py:298](../../repositories/SLICES-v4.0.2/src/slices/core.py#L298) | edge_indices 按原 Token 顺序逐行，to_jimages 的 -,o,+ 分别为 −1,0,+1。不同标签在这层都有一行。 |
| 原生 fix_duplicate_edge | [core.py:318](../../repositories/SLICES-v4.0.2/src/slices/core.py#L318) | 只在端点逆序时换端点并取负。按完整五列去重。异位移平行边保留。自镜像 ±t 在 i=j 分支不会互折，若两符号都显式出现，两行保留。零平移自环也不在此步骤过滤。 |
| 原生周期 Net | [core.py:1228](../../repositories/SLICES-v4.0.2/src/slices/core.py#L1228)、[tobascco_net.py:173](../../repositories/SLICES-v4.0.2/src/slices/tobascco_net.py#L173) | 逐边 e# 和电压数组，MultiDiGraph 用 e# 作 key。没有按端点 coalesce。构造生成树时的选择不覆盖整图，其余边参与周期环。 |
| 研究规范表示 | [P10 Graph.from_edges](../../../experiments/20261121_compute-1_mattergpt_p10/src/voltage_graph.py#L38) | 取 min(原三元组, 反向三元组)，即自镜像 ±t 统一。用 set 排除精确重复。P123 统计另排除普通零自环，原始串保存。 |
| I01 读入、Batch | [data122.py](../P122_20_algorithm_discovery/I01_residual_geometry_transformer/src/data122.py)、[model122.py:33](../P122_20_algorithm_discovery/I01_residual_geometry_transformer/src/model122.py#L33) | 源图用 symbols/edges JSON，完整不同镜像到达 pack。pack 返回单个稠密 pair 张量，dataset 只堆栈，不用 PyG/DGL Data 或任何通用 coalesce。 |
| I01 计算 | [model122.py:53](../P122_20_algorithm_discovery/I01_residual_geometry_transformer/src/model122.py#L53)、[model122.py:85](../P122_20_algorithm_discovery/I01_residual_geometry_transformer/src/model122.py#L85) | 逐边临时计算后聚合成有向端点槽，即 log(1+count)、平均三维分数位移、平均 l/4、平均 (l/4)^2、平均 \|\|t\|\|/2。GNN 每有向端点槽一个权重、同节点值向量，另含计算自环。Transformer 基于 B,n,n,7 做边 bias，每端点槽一项 softmax，前后没有镜像级隐状态。 |
| I01 关边 | [model122.py:103](../P122_20_algorithm_discovery/I01_residual_geometry_transformer/src/model122.py#L103)、[model122.py:118](../P122_20_algorithm_discovery/I01_residual_geometry_transformer/src/model122.py#L118) | zeros_like 清空全部七维，包括端点存在性、重数和几何摘要。注意力仅用真实节点 padding mask，保持节点/坐标/晶胞和全连接注意力。不等于“邻接保留、只去标签”的 B1 或 B2。 |

源仓库 HEAD 94ef8e079b69c37138159805e3c701b8df87a5d7。原生运行仅初始化 no relaxer 版本、解码、转换 Net。没有启动 GFN-FF、L-BFGS-B、MLIP 或任何模型训练。

## 平移标签与坐标规约

以当前图的行晶格基 H 和分数坐标 f 表示，边向量为 \(d=(f_j+t-f_i)H\)。反向为 \((j,i,-t)\)。用原生解码与 pymatgen 的 jimage 距离逐例核对。Net 的周期环由 [get_voltage](../../repositories/SLICES-v4.0.2/src/slices/tobascco_net.py#L346) 对边标签做带符号组合。

**I01 还有一个独立的坐标规约风险。** [原生 get_coordinates](../../repositories/SLICES-v4.0.2/src/slices/core.py#L1359) 将树边弧直接从根累积为分数坐标。设 \(k_i\) 为树中从根到 i 的有向电压和，则已存 \(F_i^{tree}=F_i^{raw}+k_i\)。在树规约坐标上计算边向量时须把标签转换为 \(t^{tree}=t+k_i-k_j\)，或将坐标减回 \(k\)。P6 的 48 个原生求解上下文逐边回对真实弧矩阵。直接把原标签套到原生树坐标 48/48 不一致，显式变换后 48/48 一致，最大误差约 2.89e−15（分数坐标）。I01 特征直接把原标签加在存档树坐标差上。本轮未重训或重判 I01，不能单独归因其历史 STOP，但后续对照必须隔离规约与粒度两个变量。

[原生重放](data/native_parser_replay.csv) · [P6 逐案弧校验](data/P6_tree_gauge.csv) · [源码与依赖入口](src/replay123.py)。
