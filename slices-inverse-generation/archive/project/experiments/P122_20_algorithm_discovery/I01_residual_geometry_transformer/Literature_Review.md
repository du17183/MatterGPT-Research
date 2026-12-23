# I01 文献查新

2026-12-01 核查论文正文、会议页面和作者代码。关键词为 crystal relaxation, coordinate/cell residual, periodic geometry graph transformer, integer voltage graph, SLICES reconstruction。初始网络请求失败，后续取得下列原始来源。原论文的匹配容差、各自数据和耗时不用于本 Pilot 分母。

| 原始来源 | 主机制与最相关重合 | I01 可独立验证的差异 | 可得代码 |
| --- | --- | --- | --- |
| [Xiao 等，SLICES，Nature Communications 2023](https://doi.org/10.1038/s41467-023-42870-7) | 从带整数偏移的图建立周期几何，经标准布置、GFN-FF 辅助重建和弛豫。提供此任务的输入与确定性参考。 | 用真实 Stage 1 几何做一次坐标、晶胞残差；没有改变词表或冻结 C2。 | 官方 SLICES、本地 v4.0.2 锁定。 |
| [A structure translation model for crystal compounds，npj Computational Materials 2023](https://doi.org/10.1038/s41524-023-01094-5) | Cryslator 生成晶体嵌入，结构预测器结合初始猜测直接预测原子位置与晶胞变化。坐标和晶胞残差均有直接先例。 | 固定可追踪 SLICES 电压图，以整数见证将同一个真实 CIF 的监督移到 Stage 1 的节点和基。需检验周期图相对于初值和普通 GNN 的增量。 | 论文公开，本文未移植权重和 Python 环境。 |
| [DeepRelax，Nature Communications 2024](https://doi.org/10.1038/s41467-024-52378-3) | 从初始结构的周期邻居图，用周期等变 GNN 同时预测位移、边距离、晶胞；再做欧氏距离几何求解。已覆盖单次学习精修、周期单元偏移以及不确定度。 | I01 用 SLICES 给定的图和原生初值，以等预算残差、直接和关闭边信号公平消融。径向信息及位移先例限制原创主张。 | [作者官方代码](https://github.com/Shen-Group/DeepRelax) 已核查。 |
| [Liao、Smidt，Equiformer，ICLR 2023](https://openreview.net/forum?id=KwmPfARgOTD) | 三维原子图上的 SE(3)/E(3) 等变图注意力，边几何和学习注意力已有公开实现。 | I01 使用注册后的晶胞图基与普通注意力，明确测量节点、原点和整数换基的边界。 | [官方 Equiformer](https://github.com/atomicarchitects/equiformer)。 |
| [Khastagir 等，CrysLLMGen，NeurIPS 2025](https://papers.nips.cc/paper_files/paper/2025/hash/f789a628fca473e922c806657512a20f-Abstract-Conference.html) | LLM 先输出元素、粗坐标和晶格；固定元素，扩散细化连续几何。 | I01 在固定完整带标签周期边下，以非神经初值做单次残差；两阶段“粗到细”叙事已有先例。 | [官方项目](https://github.com/kdmsit/crysllmgen/) 可定位。 |
| [Luo 等，CrystalFlow，Nature Communications 2025](https://doi.org/10.1038/s41467-025-64364-4) | 以等变 GNN 与条件流匹配生成晶格和周期位置，连续晶体参数化已有成熟前例。 | I01 的实证问题是已知图与已知初始化的确定性修正；真实数据多模态低，从前轮继承学习约束。 | 论文可核查，未下载任何外部权重。 |

结论：普通残差、周期边加入 Attention、使用 SPD 和从粗几何精修均有文献基础。I01 可验证的增量只限于**固定 SLICES 电压图的显式边信息，能否提高同原生几何初值的连续重建**。若强对照下没有该增量，不能以把组件并在一起构成立论。
