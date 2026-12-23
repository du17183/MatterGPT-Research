# K07 力的端点发生矩阵稀疏转置

常数 B_{ei}=−1,B_{ej}=+1；以 CSR / 稠密 matmul 对真实边梯度转置。强参照为 原生边导数+index_add。适用范围为 CPU Torch参考，CUDA核不可见。保持权重和真实场，记录顺序、精度和误差。增益外推上限按本轮联合模型占全程 6.89% 计算，局部结果需要在实际计算上验证。复杂度与结构规模按下节登记。

[NequIP_ASE](https://nequip.readthedocs.io/en/develop/api/ase.html) · [OEQ](https://arxiv.org/abs/2501.13986) · [FP](https://doi.org/10.1137/0914050)
