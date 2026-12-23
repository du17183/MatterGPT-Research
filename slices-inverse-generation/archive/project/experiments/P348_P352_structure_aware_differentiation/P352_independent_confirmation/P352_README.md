# P348–P352 · 结构感知求导与完整 P96

**本轮形成可复现的工程优化，第二创新点未放行。** 数学审计覆盖 18 个实际 Stage2 实例、3,547 个残差槽和 656 个变量实例。真实冲突图全部完全，着色无法减少扰动。

有序 FP64 批接口在 36/36 个梯度点逐位复现原生 stencil。12 条开发请求、8 个实际臂，共 96 次完整 P96。B6 相对 D01 的 Stage2 降时 **40.07%（95% CI -29.48% 至 56.12%）**，P96 全程降时 **10.12%（95% CI -7.61% 至 21.50%）**，同一结构的物化 F 没有被优化器接口计数掩盖。B6 共 9/9 对称结构匹配，12/12 个请求 CIF 身份一致（含无 CIF 分支）。GPU **0 GPU·h**，64 条独立确认未运行。

- [最终裁决](P352_GO_STOP_Decision.md) · [整段效果](../P351_lbfgsb_integration/P351_Paired_Effects.csv) · [几何护栏](../P351_lbfgsb_integration/P351_Geometry_Comparison.csv)
- [解析和自动微分](../P350_derivative_implementations/P350_Evaluation_Cost.csv) · [结构证明](P352_Jacobian_Sparsity_Analysis.md) · [物化 F](../P351_lbfgsb_integration/P351_Objective_Evaluation_Count.csv)
- [成本](P352_Compute_Cost_Summary.md) · [论文定位](P352_Thesis_Recommendation.md) · [SHA256](SHA256SUMS)

## 速度证据的范围

局部单梯度中位耗时从 9.109 ms 降到 2.269 ms。完整 P96 的单请求 P50 从 2.541 s 变为 2.639 s，P95 从 10.211 s 降到 8.061 s。这里的 10.12% 是 12 条配对请求累计耗时的变化。Stage 2 的 40.07% 对应两臂均进入求解的 9 条。两项区间均跨零，开发面板尚不能支持稳定加速。CPU 共享的影响和各请求结果见 [时耗原表](P352_Full_P96_Runtime.csv)。

解析 J、自动微分和混合求导都通过了局部梯度检验，在真实重建中各只有 4/9 份可用参考 CIF 通过结构等价。采用解析梯度的 P6 强对照也只有 4/9 通过。结构等价采用历史固定 matcher（ltol=0.2、stol=0.3、angle_tol=5°，对称测试，关闭缩放和超胞），相同 CIF SHA 直接验证。参见 [完整几何记录](../P351_lbfgsb_integration/P351_Geometry_Comparison.csv)。
