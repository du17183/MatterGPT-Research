# 两套目标的导数边界

独立 GFN singlepoint 输入原子序、Bohr 坐标与晶格，返回 Hartree 能量、Hartree/Bohr 原生解析梯度、Hartree 应力张量量纲。本轮 CPU 验证在冻结产生的真实 CIF 上对比此梯度和同一实例 central FD；坐标式构造器使用 stock GFN 参数，结果只确认接口。由 ASE 转换时力是能量梯度取负再换单位。源码没有独立 energy-only 或 gradient-only 计时接口，选择只读某个返回值也会计算联合结果。

P96 Stage2 的 F 是拟合角键 inner products 的误差加固定图上的 LJ 支路。它依赖混合盒变量 x，经拓扑和 metric 映射。它与材料势能不是同一标量，GFN 的 Cartesian force 不等于 Stage2 的 ∂F/∂x。P6 已提供 Stage2 分支解析导数和实验性 Torch AD。二者是对照并保留既有近角/距离截断、求解路径差异和端点风险。

[计算器](@PROJECT_ROOT@/repositories/SLICES-v4.0.2/src/slices/_vendor/gfnff/calculator.py#L325) · [活动 f](@PROJECT_ROOT@/repositories/SLICES-v4.0.2/src/slices/core.py#L1545) · [P6 实现](@EARLY_EXPERIMENTS_ROOT@/20261121_compute-1_sli2cry_p6/src/geometry.py) · [数值证据](../P343_gfnff_source_audit/P343_Vendor_Singlepoint_Final.csv)
