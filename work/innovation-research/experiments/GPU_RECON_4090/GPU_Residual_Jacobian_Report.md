# G06 Stage 2 GPU 解析残差和 Jacobian

从冻结 P96 真正的 Stage 2 入口恢复参数盒、循环/余循环变换、Gram 目标、键/角及两类排斥。原生 NumPy 残差逐项校验。GPU 采用同一硬截止与最小距离夹紧，函数未平滑。计时将 host 打包与传输、常驻执行和 CUDA event 区间分离。

|精度|真实参数点|padded 最大残差相对差|padded 最大 Jacobian 相对差|padded 分支错配|padded 非有限点|ragged 最大 Jacobian 相对差|
|---|---:|---:|---:|---:|---:|---:|
|fp64|320|1.01e-14|1.24e-14|0|0|1.25e-14|
|fp32|320|inf|3.06e-06|0|12|1.83e-06|
|tf32|320|inf|0.000662|0|12|3.08e-06|

FP32 与 TF32 在某些盒内测试点出现非有限值。TF32 仍以 FP32 存储。强排斥项的高次方在极短距离可超出 FP32 表示范围，应保留双精原目标核验。

真实 cutoff 邻域探针 产生 224 份读数，其中 43 份分支状态不一致。 这个边界结果与常规采样点单列。稀疏区的累加与 padded 矩阵使用不同浮点顺序。常规分支比较同时记录 active 与 clamp 位。64 晶体的 FP64 常驻残差与 Jacobian P50 为 padded 0.339 ms，bucket 2.045 ms，exact_shape 16.400 ms，ragged 0.453 ms。

[逐点差异](stage4_gpu_solver/full/parity.csv) · [打包与常驻速度](stage4_gpu_solver/full/kernel_timings.csv) · [截止邻域](stage4_gpu_solver/cutoff_probe.csv)
