# K06 消息收缩分块接续聚合

固定原边顺序按块算 TP，再按原 destination 顺序 scatter_add_，计反向临时量。强参照为 当前同时物化 E×通道的 tp_scatter。适用范围为 CPU同图前向和VJP。保持权重和真实场，记录顺序、精度和误差。增益外推上限按本轮联合模型占全程 6.89% 计算，局部结果需要在实际计算上验证。复杂度与结构规模按下节登记。

[OEQ](https://arxiv.org/abs/2501.13986) · [CuEq](https://nvidia.github.io/cuEquivariance/) · [NequIP](https://www.nature.com/articles/s41467-022-29939-5)
