# P418_B02 · Forward Richardson

Combine D(a), D(b) as (a D(b)-b D(a))/(a-b); gate by branch and measured cost.

4 个 P338 开发真实目标，每目标准备初始、中期和末端共 3 个位置。主误差对解析分支内导数，另保留同状态高阶差分与误差不确定性；碰到分支切换的轴单列。所有替代梯度计入实际试探点评价，一次 FG 预留整数上界。Stage 2 结果有数值末端但没有完成 P96 或 CIF。

冻结接口为 Second offset lane and first-order extrapolation。风险为 Noise amplification and actual rounded spacing。历史对照 `P348_P352_structure_aware_differentiation/P350_derivative_implementations`。文献 `Fornberg,SciPy` 解析见 P416 统一文献表。
