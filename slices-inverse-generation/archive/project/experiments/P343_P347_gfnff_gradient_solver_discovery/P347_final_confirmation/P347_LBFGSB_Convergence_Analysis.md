# P344 真实调用和成本归因

**50,953 次 Stage2 标量目标 = 1,100 次梯度基点 + 49,853 次差分扰动。** 18 个进入 L-BFGS-B 的 P338 请求逐结构满足 F=(d+1)×FG，其中 1,082 次 FG 是线搜索试探，49,197 次扰动发生在线搜索梯度内。二者嵌套，不能相加归因。49 次同 x 可被历史精确缓存命中。余下 49,804 不能当成已证明可安全跳过的调用。原始终止 {'CONVERGENCE: NORM OF PROJECTED GRADIENT <= PGTOL': 3, 'CONVERGENCE: RELATIVE REDUCTION OF F <= FACTR*EPSMCH': 15}；样本未见实际异常线搜索终止，不能据此断言内部没有任何退回。

六条固定 CPU 轨迹在真正 approx_derivative 边界捕获扰动 12,695 和基点 331，最终 x、f、调用数逐条一致。在这些带插桩的任务中差分包含 97.34% 的 Stage2 时间（含差分包装及 F 内部），不会将该子集当成全量成本；先前 84 条实测 Stage2 占 P96 43.92%。重复拓扑目标构建和 CPU NequIP 分开，GFN vendor 的唯一一次每结构初始化是真实 Stage1 开销。复用的 84 个端点按原快慢和失败固定分层 {'fast': 28, 'slow': 28, 'failure': 28}；历史真超时作为上一轮独立失败证据保留。 [梯度真实复核](../P344_numerical_gradient_profiling/P344_Live_FG_Reconciliation.csv) · [历史超时](@PROJECT_ROOT@/experiments/P338_P342_p96_dependency_solver_optimization/P338_d01_p6_fair_comparison/P338_Failure_Analysis.md)

### 数值差分和已有解析梯度

36 个真实起点和终点。相对误差与 longdouble 四阶或盒边单边参考比较，P6 dot/LJ 参考遵循同数学支，未假定目标位级相同。长精度差分仍有尺度误差。耗时仅本机当前重复探针，方向支路记录另列。

| 方法 | 扰动 F | 中位相对 L2 | 中位单次 ms |
|---|---:|---:|---:|
| native_2point | 1312 | 5.246e-07 | 16.135 |
| forward_smaller | 1312 | 4.667e-06 | 15.914 |
| forward_larger | 1312 | 2.861e-06 | 15.807 |
| box_central_1e-4 | 2624 | 2.218e-08 | 30.522 |
| box_central_1e-6 | 2624 | 6.565e-09 | 30.446 |
| box_central_1e-8 | 2624 | 8.449e-07 | 29.832 |
| scaled_2point | 1312 | 3.321e-07 | 15.429 |
| P6_joint | 0 | 1.807e-11 | 0.205 |
| longdouble_half | 0 | 1.475e-11 | 未测（预计算） |

真实联合 GFN 的 singlepoint 调用中位 1.420 ms，独立 energy-only 与 gradient-only 在公开绑定中不可分别定时。P96 中这两项均未进入 Stage2。15 次 Stage2 重优化在同一盒及原 L-BFGS-B 收敛配置下比较 F、步数、时间和终态几何。差分误差低不自动意味着求解路径或后续 CIF 完全一致。

[P344 单次剖析](../P344_numerical_gradient_profiling/P344_Objective_Function_Profile.csv) · [重优化](../P344_numerical_gradient_profiling/P344_Reoptimization.csv) · [Amdahl](../P344_numerical_gradient_profiling/P344_Amdahl_Analysis.csv) · [实测 GFN 接口](../P343_gfnff_source_audit/P343_Vendor_Singlepoint_Final.csv)
