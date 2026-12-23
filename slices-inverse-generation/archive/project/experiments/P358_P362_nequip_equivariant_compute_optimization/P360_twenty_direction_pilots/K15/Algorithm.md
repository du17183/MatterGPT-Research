# K15 可逆性审计的角向路径精度分配

只舍入实际角特征 l=1 的值，检查相同能量图的力与等变误差。强参照为 全FP32角特征、FP64输出。适用范围为 CPU精度扰动，GPU数值不可推断。保持权重和真实场，记录顺序、精度和误差。增益外推上限按本轮联合模型占全程 6.89% 计算，局部结果需要在实际计算上验证。复杂度与结构规模按下节登记。

[FP](https://doi.org/10.1137/0914050) · [NequIP](https://www.nature.com/articles/s41467-022-29939-5) · [CuEq](https://nvidia.github.io/cuEquivariance/)
