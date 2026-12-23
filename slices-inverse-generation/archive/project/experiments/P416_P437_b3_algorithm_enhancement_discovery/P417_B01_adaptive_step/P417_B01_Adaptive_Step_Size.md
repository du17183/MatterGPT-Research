# P417_B01 · Adaptive coordinate step

Use a bound-width scale h_i and compare with fixed and |x|-based steps.

4 个 P338 开发真实目标，每目标准备初始、中期和末端共 3 个位置。主误差对解析分支内导数，另保留同状态高阶差分与误差不确定性；碰到分支切换的轴单列。所有替代梯度计入实际试探点评价，一次 FG 预留整数上界。Stage 2 结果有数值末端但没有完成 P96 或 CIF。

冻结接口为 P96 stage2 single-coordinate perturbation builder。风险为 Branch crossing and arbitrary unit weight。历史对照 `P343_P347_gfnff_gradient_solver_discovery/P346_twenty_direction_pilots/N06;P348_P352_structure_aware_differentiation/src/derivatives.py`。文献 `MW,SXXN` 解析见 P416 统一文献表。
