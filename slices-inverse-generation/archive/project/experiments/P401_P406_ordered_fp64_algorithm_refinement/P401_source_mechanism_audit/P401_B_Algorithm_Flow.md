# P401 B 执行流程

1. 读取 SciPy 当前有界 FP64 x、原始 eps、上下界和既有目标。
2. 构造坐标编号、受界后的替换值及可表示的步长，保留批行与变量的散射索引。
3. 协议 A 按原生延迟停止。协议 B 先预留全部 d+1 行。基点走原生标量目标。
4. 按批构造度量、cocycle 连接、A、Q、D01 坐标和距离。
5. C 内核逐 Lane 计算项值并左折叠。批行可以倒序、置换或分片。各行的项表达式和归约保持。
6. 按原坐标索引回填 f_i。以实际步长恢复 g_i。组完整且有限时返回。
7. 沿用原生 L-BFGS-B 驱动。严格预算不足时返回最近 NEW_X，或已有完整起始 FG 时回退至起点。

[实现](../src/objective_budget.py) · [几何与 C 接口](../src/kernel.py) · [预算器](../P403_physical_evaluation_budget/P403_Budget_Controller.py)
