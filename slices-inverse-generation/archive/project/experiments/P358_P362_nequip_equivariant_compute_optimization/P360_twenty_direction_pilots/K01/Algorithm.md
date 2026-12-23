# K01 标量和三维内积的收缩次序

标量 (xw)y0，收缩向量 (x·(y1/√3))w；比较直接乘积和 bmm。强参照为 实际序列化 e3nn TP。适用范围为 CPU路径和VJP。保持权重和真实场，记录顺序、精度和误差。增益外推上限按本轮联合模型占全程 6.89% 计算，局部结果需要在实际计算上验证。复杂度与结构规模按下节登记。

[e3nn](https://docs.e3nn.org/en/stable/api/o3/o3_tp.html) · [CuEq](https://nvidia.github.io/cuEquivariance/) · [OEQ](https://arxiv.org/abs/2501.13986) · [AOT](https://docs.pytorch.org/docs/main/user_guide/torch_compiler/torch.compiler_backward.html)
