# Top 3 现场热点

以下按 84 个分层真实请求的单任务 wall 相加计量，父子阶段不重复累加。总和 429.431 秒。61 个成功 CIF 的 SHA 与冻存一致。快速、慢速、失败三层都保留。

1. **L-BFGS-B 43.92%。** 271,448 次真实目标调用。重复树坐标耗时 107.00 秒，占整批 24.92%。由于差分，约束和路径对同一候选的每次评估重复使用。主要强对照是冻结 L-BFGS-B 与 P6 向量/解析版本，对照浮点顺序、收敛和最终身份。[SciPy L-BFGS-B](https://docs.scipy.org/doc/scipy/reference/generated/scipy.optimize.fmin_l_bfgs_b.html) · [P6 工程结论](../../../../experiments/20261121_compute-1_sli2cry_p6/README.md)。
2. **GFN-FF 目标 38.51%。** 原生 C/Fortran from_nbf 单独占 36.11%，Python NBF 构造只占 1.95%。需区分有限超胞组成的全局电荷、配位与中心目标的局部组装。建议强对照用原 NBF 精确相同的 FIFO、按索引重构和 vendor PBC 接口，边身份不足或参数漂移即视为质量风险。[GFN-FF 方法](https://doi.org/10.1002/anie.202004239) · [vendor 方法](https://github.com/pprcht/gfnff) · [SLICES 原文](https://www.nature.com/articles/s41467-023-42870-7)。
3. **NequIP 精修 12.82%。** 3,312 次计算器调用，占全批 6.62%。ASE 优化和 RMS/应力控制同势下比较，改步长、换力场或省掉力评估的终态风险须单列。[NequIP](https://arxiv.org/abs/2101.03164) · [ASE Optimizers](https://wiki.fysik.dtu.dk/ase/ase/optimize.html)。

旧 P107/P313 的端到端和新 P96 的分层 CPU 同时存在。该样本用于找 P96 内部头部开销，P96 在整个生成→属性→D4 的比例受并发、分母和机器影响，尚无同一 live 队列的全分解。本轮不外推到整个高通量系统。

[B1 逐组记录](../P314_p96_source_and_runtime_audit/P314_Stage_Timing.csv) · [Amdahl](../P315_bottleneck_confirmation/P315_Amdahl_Analysis.csv) · [干预](../P315_bottleneck_confirmation/P315_Bottleneck_Intervention.csv)。

# 干预和优化上界

`S=(1-f+f/s)^(-1)`。每项 2、5、10 倍及全消除的理论结果见 CSV。实际输入固定的三类干预仅用于上限辨识，跳过求解的版本不会成为生产输出。只有输入连同原配置一致才可以用原来的 tape 值执行诊断。候选优化的最终端点另跑。

| 阶段 | 干预 | 重复计时 | 均值 s | P50 s | P95 s |
| --- | --- | --- | --- | --- | --- |
| gfnff_target | frozen_topology_bypass_ceiling | 18 | 0.12852 | 0.118481 | 0.279127 |
| gfnff_target | native | 18 | 2.565122 | 1.705934 | 8.103913 |
| lbfgsb_objective | native_f | 42 | 0.000329 | 0.00032 | 0.000715 |
| lbfgsb_objective | same_probe_coordinate_snapshot | 42 | 0.000174 | 0.000161 | 0.000309 |
| lbfgsb_objective | same_probe_objective_snapshot_ceiling | 42 | 0.0 | 0.0 | 1e-06 |
| nequip_relax_force_substage | native_forward | 12 | 0.007489 | 0.007362 | 0.009613 |
| nequip_relax_force_substage | same_configuration_ASE_cache | 12 | 0.000216 | 0.000218 | 0.00031 |

异常数 0，详见干预收据。GFN-FF 解析或 graph solve 只能解释低个位数成本，稀疏 solve 和 CIF 写入均不应作为主攻。树坐标纯规则、重复量极大，适合比对浮点顺序、确定性与完整 P96 端点。原生 force 仅占部分 Stage 3，单次微基准不能替代完整优化迭代改善。

[原公式](https://doi.org/10.1145/1465482.1465560) · [原始干预](../P315_bottleneck_confirmation/P315_Bottleneck_Intervention.csv) · [干预收据](../P315_bottleneck_confirmation/intervention_receipt.json)。

干预表与收据位于 [P315](../P315_bottleneck_confirmation/)。三种干预都是锁定状态的计算诊断。
