# P96 冻结实现审计

【已直接核查】P96 用 CPU 固定 90 s 外部进程时限。真实第三方链包括 NumPy/SciPy、NetworkX、SymPy 整数证书、pymatgen、ASE、ctypes 调用的 GFN-FF Fortran 库，以及 CPU TorchScript NequIP-OAM-S。旧配置名 nequip-s+l 由 P95 包装剔除 L 终态头并提供 NaN 占位。没有 GPU 前向或终态势能评价。[P96 入口](../../P96_component_aware_backend_repair/src/reconstruction_backend.py#L123) · [时限](../../P96_component_aware_backend_repair/src/guarded_cpu96.py#L13) · [P95 包装](../../P95_reconstruction_property_bottleneck_attribution/src/replay95.py#L172)。

| 位置 | 实际算法 | 输出 |
| --- | --- | --- |
| validated_edges / check_SLICES | 解析、规范有向端点和整数 shift，保留非重复周期多重边 | 原生图及凭据 |
| P96 forest_system / solve | 确定性森林、环/余环方程、Smith 电压群，分组件 dense solve | 分量和 harmonic 弧、坐标、残差 |
| P96 describe | 对断连图同晶胞观测方程求解，未辨识相对位移保持符号化 | 参数族或有独立观测的唯一解 |
| get_nbf_blist | 有限 27 块超胞，排除越过有限盒的边后逐原子扫描，邻居最多 19 槽 | NBF 文本与中心边槽 |
| get_inner_p_target | GFN-FF topology-only 初始化及取 bond/angle 表，构建 inner-product 目标。已知零电压自环走原 guard | 权重、row/col 目标槽、显式失败 |
| SLICES Stage 2 | NetworkX 周期图初值，L-BFGS-B 数值差分，重复计算 arc/Gram/树坐标/LJ | 优化后起点及求值、收敛计数 |
| Stage 3 | ASE ExpCellFilter、BFGS、CPU NequIP，退化时原 FIRE fallback | 几何精修结构及收敛证据 |
| 冻结几何 | ASE 周期邻居和组成/体积/条件数，pymatgen 写出/读回 | CIF、合理性状态及 SHA |

SLICES commit 94ef8e079b69c37138159805e3c701b8df87a5d7。实际文件和 vendor 动态库单独锁定。无可独立归因的 Fortran/BLAS 内核细分，以真实 Ctypes 入口记录。实际图方程采用 dense NumPy，不把稀疏拓扑当作活跃求解器。

[SLICES 阶段](../../../repositories/SLICES-v4.0.2/src/slices/core.py#L1770) · [GFN-FF 边界](../../../repositories/SLICES-v4.0.2/src/slices/gfnff_helper.py#L91) · [CPU relaxation](../../../repositories/SLICES-v4.0.2/src/slices/relax_backends.py#L410) · [冻结 CIF 规则](../../../scripts/evaluate.py#L67)。
