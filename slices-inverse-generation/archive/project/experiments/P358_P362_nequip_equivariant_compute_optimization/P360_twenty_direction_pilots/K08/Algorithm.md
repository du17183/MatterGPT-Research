# K08 实际Irrep路径的Warp占用上界

按每条path 1或3个输出及32线程分组，对实测shape做储存需求和空lane计数。强参照为 同源码OpenEquivariance、cuEquivariance。适用范围为 解析参考；GPU warp kernel不可见。保持权重和真实场，记录顺序、精度和误差。增益外推上限按本轮联合模型占全程 6.89% 计算，局部结果需要在实际计算上验证。复杂度与结构规模按下节登记。

[OEQ_source](https://passionlab.github.io/OpenEquivariance/supported_ops/) · [Triton](https://github.com/triton-lang/triton) · [CUTLASS](https://github.com/NVIDIA/cutlass)
