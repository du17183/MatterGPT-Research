# P123 一手文献核查

访问日期 2026-12-02。区分“从已给定的几何建立邻居”和“已给定 SLICES 电压图求连续几何”。前者已有多种保留镜像的实现及更强几何表示。

| 文献及对应段落 | 是否区分相同端点的多个镜像 | 属性、聚合和适用边界 |
| --- | --- | --- |
| [CGCNN，Xie & Grossman，PRL 2018](https://arxiv.org/abs/1710.10324) | 是。周期近邻可在同节点对产生多条边 | 使用独立连边的距离特征、逐边非线性后按邻居聚合。距离相同的镜像未必能藉由该标量区分方向。 |
| [Matformer，Yan 等，NeurIPS 2022，第 4.1 节](https://proceedings.neurips.cc/paper_files/paper/2022/file/6145c70a4a4bf353a31ac5496a72a72d-Paper-Conference.pdf)，[作者补充](https://openreview.net/references/attachment?id=h0s0L0UEPw&name=supplementary_material) | 是。半径/距离图建模 \(h\) 号镜像，周期重复也含自连接 | 各镜像进入独立边嵌入/消息，依赖周期距离。\(k\) 用于构图，未认证所有裸整数标签作为模型输入。属于强直接先例。[作者实现](https://github.com/YKQ98/Matformer) |
| [ComFormer，Yan 等，ICLR 2024，第 3 节](https://proceedings.iclr.cc/paper_files/paper/2024/file/0ab51646ca369140c3c3ece011b66587-Paper-Conference.pdf) | 是。完整几何描述包括基于现有晶格的周期镜像关系 | iComFormer 使用距离和角，eComFormer 使用等变向量。原文研究其既知几何图的几何完备性，说明有边不必然表示完备。这一证明不能引用为离散 SLICES 唯一决定几何。 |
| [ALIGNN，Choudhary & DeCost，npj Comput. Mater. 2021](https://www.nature.com/articles/s41524-021-00650-1) | 原子周期邻居图的各键可作为 line graph 节点 | 在 atom graph 与 line graph 做 edge-gated 消息，双键角显式建模，对应多边本身及边间关系的先例。 |
| [GPTrans，IJCAI 2023，第 3 节](https://www.ijcai.org/proceedings/2023/0396.pdf) | 原方法有显式节点–边通道，通用公式没有 SLICES 周期多电压表保证 | 有 node-to-node、node-to-edge 和 edge-to-node。把普通双流更新迁移到本项目不足以成为贡献。 |
| [CrystalFlow，Luo 等，2025，方法 II.4](https://arxiv.org/html/2412.11693v4) | 完全连接图对输入位置使用相对分数坐标的 Fourier 特征，未核查固定 SLICES 多边参数 | 全图消息，含周期路径与晶胞联合生成。没有公开证明把每个已知整数镜像独立注入几何求解。 |
| [Crystalite，Hadži Veljković 等，arXiv:2604.02270v1 正文，GEM](https://arxiv.org/html/2604.02270v1) | GEM 从晶格和坐标最小化距离，每个端点选一个最小镜像 | 用选中最小镜像计算添加到注意力的 bias。该机制是周期对几何增强，非给定多镜像集的全保留。 |
| [DeepRelax，Nature Communications 2024](https://www.nature.com/articles/s41467-024-52378-3) | 是。周期位移用 UCOE，并有镜像级距离/位移 | 给定粗几何预测弛豫度量，再经欧氏距离几何求解，覆盖用多镜像帮助几何重建的宽泛机制。 |
| [CycleNet，Yan 等，LoG](https://proceedings.mlr.press/v231/yan24b.html)，[Cellular Transformer](https://arxiv.org/abs/2405.14094) | 研究循环空间的基不变性以及胞腔上的注意力 | 为 I03 的近邻先例。要测周期 winding 或整数规约的独立价值，普通 cycle tokens 即有重叠。 |
| [SLICES，Xiao 等，Nature Communications 2023](https://doi.org/10.1038/s41467-023-42870-7) | 商图明确保留不同的整数周期边 | 原生重建已经用全边的内积和周期环空间作优化。若提出新方法，需胜过原生 Stage 1、Stage 2 与无参数的强多边几何比较。 |

P123 的直接证据是**整数规约验证、I01 的同重数完整输入碰撞和其几何后果**。多镜像 token、普通边注意力、line graph、多边距离推断及局部最小二乘均已有近源前例。现阶段不授予这些元素原创性。
