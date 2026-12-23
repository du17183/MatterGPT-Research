# K11 边变量 VJP 的力与应力拉回

单次原生 edge_force 求导；F=-Bᵀa，σ=sym(eᵀa)/V。强参照为 冻结 ForceStressOutput 位置与对称应变支路。适用范围为 CPU完整模型和端点诊断。保持权重和真实场，记录顺序、精度和误差。增益外推上限按本轮联合模型占全程 6.89% 计算，局部结果需要在实际计算上验证。复杂度与结构规模按下节登记。

[NequIP](https://www.nature.com/articles/s41467-022-29939-5) · [NequIP_ASE](https://nequip.readthedocs.io/en/develop/api/ase.html) · [Autograd](https://docs.pytorch.org/docs/main/notes/autograd.html)
