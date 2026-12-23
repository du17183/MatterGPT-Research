# K14 曲率候选步的原势接受判定

HVP给沿力方向的 Rayleigh 曲率，gclip 是相同范数预算；比较一轮 BFGS 和试探步。强参照为 同初值原生ASE BFGS和冻结停止条件。适用范围为 CPU一步局部；不放行替换优化器。保持权重和真实场，记录顺序、精度和误差。增益外推上限按本轮联合模型占全程 6.89% 计算，局部结果需要在实际计算上验证。复杂度与结构规模按下节登记。

[ASE](https://docs.ase-lib.org/ase/optimize.html) · [HVP](https://doi.org/10.1162/neco.1994.6.1.147) · [Trust](https://ntrs.nasa.gov/citations/20040100728)
