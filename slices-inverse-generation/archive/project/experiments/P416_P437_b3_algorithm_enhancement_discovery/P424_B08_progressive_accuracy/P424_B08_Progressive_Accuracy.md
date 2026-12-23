# P424_B08 · Stage-aware gradient accuracy

Switch from scaled to audited smaller errors near the projected-gradient target; compare fixed schedule.

4 个 P338 开发真实目标，每目标准备初始、中期和末端共 3 个位置。主误差对解析分支内导数，另保留同状态高阶差分与误差不确定性；碰到分支切换的轴单列。所有替代梯度计入实际试探点评价，一次 FG 预留整数上界。Stage 2 结果有数值末端但没有完成 P96 或 CIF。

冻结接口为 Control with preceding gradient signal at FG boundary。风险为 Stage release can induce gradient discontinuities。历史对照 `P343_P347_gfnff_gradient_solver_discovery/P346_twenty_direction_pilots/N10;P348_P352_structure_aware_differentiation/P351_lbfgsb_integration`。文献 `DES,BLNZ` 解析见 P416 统一文献表。
