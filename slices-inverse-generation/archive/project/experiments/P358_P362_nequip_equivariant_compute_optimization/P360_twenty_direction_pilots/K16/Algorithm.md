# K16 实际径向权重矩阵条件秩检查

实际 W_e 按块奇异值截断，记录相对误差及实际TP偏差。强参照为 完整 radial MLP 已计算边权。适用范围为 CPU代数上界和实际TP输出。保持权重和真实场，记录顺序、精度和误差。增益外推上限按本轮联合模型占全程 6.89% 计算，局部结果需要在实际计算上验证。复杂度与结构规模按下节登记。

[MACE](https://arxiv.org/abs/2206.07697) · [Allegro](https://www.nature.com/articles/s41467-023-36329-y) · [CuEq](https://nvidia.github.io/cuEquivariance/)
