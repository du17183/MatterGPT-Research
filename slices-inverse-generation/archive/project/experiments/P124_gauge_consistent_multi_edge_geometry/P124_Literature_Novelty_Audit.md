# P124 一手文献和独立性

核查日期 2026-12-02。给定几何构图与给定整数电压的 SLICES 反求几何属于不同输入口径。文献计时与指标不并入本轮。

| 方法 | 周期镜像/整数标签 | 消息、聚合或规约 | 与 P124 的任务关系 |
| --- | --- | --- | --- |
| [GPTrans，IJCAI 2023](https://www.ijcai.org/proceedings/2023/396) | 通用 node/edge 通道，独立周期镜像身份未核查 | node-to-edge 与 edge-to-node，未针对 SLICES 树规约 | 双流已有先例。 |
| [CGCNN，PRL 2018](https://arxiv.org/abs/1710.10324) | 周期近邻保留多条边，逐边距离，裸整数 t 输入未核查 | 逐边变换后作节点聚合 | 从给定几何预测属性。 |
| [Matformer，NeurIPS 2022 §4.1](https://proceedings.neurips.cc/paper_files/paper/2022/file/6145c70a4a4bf353a31ac5496a72a72d-Paper-Conference.pdf) | 周期多边，六个晶格特征距离作自连接 | 每个 h 号镜像独立参与边注意力，再归约。通过已知几何建周期不变图 | 先于普通逐镜像 Transformer。 |
| [ALIGNN，npj Comput. Mater. 2021](https://www.nature.com/articles/s41524-021-00650-1) | 周期邻居各边可变成线图节点 | 线图处理两键角，边门控逐边变换与聚合 | 属性预测，完整图到未知晶胞的协议不同。 |
| [GemNet，NeurIPS 2021](https://proceedings.neurips.cc/paper_files/paper/2021/file/35cf8659cfcb13224cbd47863a34fc58-Paper.pdf) | 独立几何方向，固定 SLICES 电压未核查 | edge-centric 角和两跳消息 | 边中心化已有先例。 |
| [ComFormer，ICLR 2024](https://arxiv.org/abs/2403.11857) | 以已知几何和局部格向量建周期完整表示，等变方向可进消息 | 讨论被动周期对称和几何完备性 | 本轮局部秩不足以替代其完备性分析。 |
| [CycleNet，LoG](https://proceedings.mlr.press/v231/yan24b.html) | 边–循环空间信息。整数电压绕行未用于官方实验 | 投影编码对循环基不变 | I03 的强对照。换树得同绕行子格属于正确性。 |
| [DeepRelax，Nature Communications 2024](https://www.nature.com/articles/s41467-024-52378-3) | UCOE 区分跨胞图边，预测距离、位移和晶胞 | 周期 GNN 加欧氏距离几何恢复，并评价不确定度及结构 | 与多边连续重建直接重合。固定 SLICES 规约和数据口径具有工程特色，暂无独立学习收益。 |
| [SLICES，Nature Communications 2023](https://doi.org/10.1038/s41467-023-42870-7) | 原生带整数周期标签、多镜像、自边 | 已用循环/cocycle 与边内积重建 | 是本轮主要同图对照。 |

P124 新证据是 R2 在冻结样本中的可逆边界、等边数碰撞、原生树规约和独立目标诊断。一般整数换基、局部线性秩和逐镜像消息已有成熟先例。这些部件本身缺乏独立的论文算法增量。
