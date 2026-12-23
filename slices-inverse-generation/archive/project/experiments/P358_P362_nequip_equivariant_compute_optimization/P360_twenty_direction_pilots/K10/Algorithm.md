# K10 按实际路径规模选择收缩实现

以实际 Irrep/path 的工作维度预测 direct 与 bmm，按小图拟合留出预测。强参照为 恒定 e3nn 和逐形状时间oracle。适用范围为 CPU成本模型；GPU autotune不可见。保持权重和真实场，记录顺序、精度和误差。增益外推上限按本轮联合模型占全程 6.89% 计算，局部结果需要在实际计算上验证。复杂度与结构规模按下节登记。

[Triton](https://github.com/triton-lang/triton) · [CuEq_source](https://github.com/NVIDIA/cuEquivariance/releases) · [OEQ_source](https://passionlab.github.io/OpenEquivariance/supported_ops/)
