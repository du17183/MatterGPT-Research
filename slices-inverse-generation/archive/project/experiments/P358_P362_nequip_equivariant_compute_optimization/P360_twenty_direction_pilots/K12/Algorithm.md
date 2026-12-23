# K12 位置与应变的精确AD模式对照

单原生反向 vs 方向 JVP 逐轴，用同能量图核对 dE。强参照为 原生一次 energy→autograd.grad。适用范围为 CPU实测。保持权重和真实场，记录顺序、精度和误差。增益外推上限按本轮联合模型占全程 6.89% 计算，局部结果需要在实际计算上验证。复杂度与结构规模按下节登记。

[Autograd](https://docs.pytorch.org/docs/main/notes/autograd.html) · [AOT](https://docs.pytorch.org/docs/main/user_guide/torch_compiler/torch.compiler_backward.html) · [HVP](https://doi.org/10.1162/neco.1994.6.1.147)
