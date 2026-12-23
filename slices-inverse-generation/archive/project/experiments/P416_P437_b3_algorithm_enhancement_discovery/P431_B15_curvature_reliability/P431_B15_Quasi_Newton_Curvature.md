# P431_B15 · L-BFGS curvature pair reliability

Compare sᵀy with a dot-product gradient-error threshold; any update change requires a separate solver.

误差加权割线拒收已在 P346 N14 真 P96 检查。阻尼/重置将换优化器逻辑；本轮没有可信误差界和一条未覆盖的参数无关策略。

冻结接口为 Secant admission gate; frozen Fortran solver has no public gate。风险为 Suspicious pairs can be benign; rejecting loses useful curvature。历史对照 `P343_P347_gfnff_gradient_solver_discovery/P346_twenty_direction_pilots/N14;P343_P347_gfnff_gradient_solver_discovery/P346_twenty_direction_pilots/N03`。文献 `XBN,BLNZ` 解析见 P416 统一文献表。
