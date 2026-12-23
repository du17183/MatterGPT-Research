# 原生 P96 调用链

| 阶段 | 实际入口 | 输入 → 输出 |
|---|---|---|
| 周期图与异常 | ReconstructionBackend.reconstruct | SLICES、种子、索引 → 有向带像移多重边、证书、分组件或参数族、明确错误 |
| 可辨识几何和冻结后端 | CpuGeometry.call、SLICES.to_structures | 周期环/余环、lattice basis → 固定 scaled cell、周期 arc 初值 |
| 有限 GFN 目标 | SLICES.get_nbf_blist、get_inner_p_target、run_gfnff_helper | 有序元素及 27 像有限邻接、中心边索引 → 键和角参数、目标 Gram/索引/权重 |
| Stage2 目标 | SLICES.func | 盒内 x、静态目标和 LJ 常量 → 标量几何目标 F |
| 数值梯度与收敛 | SciPy fmin_l_bfgs_b、ScalarFunction、_lbfgsb.setulb | x、F、梯度近似 → 受限试探点、FG 请求、终止码、最终 x |
| 精修与验收 | NequIPRelaxer、P96 CpuGeometry | Cholesky 晶格、分数坐标 → OAM-S 力/应力精修、ASE 几何、状态与 CIF |
| 终态能量 | P95 replay 包装 | P96 冻结几何口径只跑 OAM-S，未执行 OAM-L 终态性质；P344 单独诊断 GFN 能量不进入 P96 |

[P96 封存入口](@PROJECT_ROOT@/experiments/P96_component_aware_backend_repair/src/reconstruction_backend.py#L123) · [SLICES 实际入口](@PROJECT_ROOT@/repositories/SLICES-v4.0.2/src/slices/core.py#L1770) · [GFN helper](@PROJECT_ROOT@/repositories/SLICES-v4.0.2/src/slices/gfnff_helper.py#L91) · [精修](@PROJECT_ROOT@/repositories/SLICES-v4.0.2/src/slices/relax_backends.py#L410)
