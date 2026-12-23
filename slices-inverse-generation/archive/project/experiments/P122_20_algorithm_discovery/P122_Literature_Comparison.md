# P122 文献对照登记

**已完成 I01，I02 做进入训练前的重叠核查，I03–I20 移至排队。** 每个方向的文献集随其独立实验封存。核查日期 2026-12-01。

| 方向 | 最接近的一手来源 | 当前证据 |
| --- | --- | --- |
| I01 | [Cryslator，npj Computational Materials 2023](https://doi.org/10.1038/s41524-023-01094-5)，[DeepRelax，Nature Communications 2024](https://doi.org/10.1038/s41467-024-52378-3)，[Equiformer，ICLR 2023](https://openreview.net/forum?id=KwmPfARgOTD)，[SLICES](https://doi.org/10.1038/s41467-023-42870-7) | 已有坐标和晶胞残差、周期几何边及图注意力。P122 的固定图 + 原生 Stage 1 消融未显示独立增益。 |
| I02（入口） | [Graph Propagation Transformer，IJCAI 2023](https://www.ijcai.org/proceedings/2023/396)，[Edge-augmented Graph Transformer，KDD 2022 作者稿](https://www.cs.rpi.edu/~zaki/PaperDir/SIGKDD22.pdf) | 前者直接覆盖 node-to-edge、edge-to-node 的双向传播，后者已有可学习边通道。普通交替更新重合度高。若继续，须具体针对并行周期镜像边携带的独立几何信息，验证当前汇合造成的损失。I01 的关边对照只能评价本轮实现。 |
| I03–I20 | 待各自方向审计 | 未评估本轮实现与收益。 |

[I01 逐篇对照与官方代码](I01_residual_geometry_transformer/Literature_Review.md)。
