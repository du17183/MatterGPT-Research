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

[原公式](https://doi.org/10.1145/1465482.1465560) · [原始干预](P315_Bottleneck_Intervention.csv) · [干预收据](intervention_receipt.json)。
