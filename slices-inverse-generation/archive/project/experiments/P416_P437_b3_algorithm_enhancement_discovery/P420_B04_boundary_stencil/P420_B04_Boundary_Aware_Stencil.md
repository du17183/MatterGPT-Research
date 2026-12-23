# P420_B04 · Boundary-aware stencil

Use second order two-sided derivative inside and weighted one-sided at bounds, with legal offset rounding.

4 个 P338 开发真实目标，每目标准备初始、中期和末端共 3 个位置。主误差对解析分支内导数，另保留同状态高阶差分与误差不确定性；碰到分支切换的轴单列。所有替代梯度计入实际试探点评价，一次 FG 预留整数上界。Stage 2 结果有数值末端但没有完成 P96 或 CIF。

冻结接口为 Box checks and effective offsets。风险为 Native B3 already flips sign; cutoff crossings may dominate。历史对照 `P348_P352_structure_aware_differentiation/src/derivatives.py;P343_P347_gfnff_gradient_solver_discovery/P346_twenty_direction_pilots/N04`。文献 `Fornberg,BLNZ` 解析见 P416 统一文献表。

四个真实上下文的 12 个位置合计 414 个坐标观察，其中 267 个恰在盒边界。`d_slow_02` 的原 B3 在上限内接受 19 次迭代，消耗 1,485 个物理目标点，目标值 8,111.88。高阶模板接受 8 次迭代，消耗 1,417 个物理点，目标值 11,263.18。额外模板成本与公用预算足以解释迭代机会不同，现有记录不能单独归因于求解盆地改变。
