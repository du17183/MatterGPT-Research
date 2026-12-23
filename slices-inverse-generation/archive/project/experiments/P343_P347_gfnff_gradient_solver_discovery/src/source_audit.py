from common import A,out,md,R,OLD

p=R.parent.parent
S=p/"repositories/SLICES-v4.0.2/src/slices"
W=R.parent/"P96_component_aware_backend_repair/src/reconstruction_backend.py"
L="@WORKSPACE@/alm/.venv/lib/python3.10/site-packages/scipy/optimize"
def page(name,s):md(A/("P343_"+name+".md"),s)
page("P96_Call_Chain",f"""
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

[P96 封存入口]({W}#L123) · [SLICES 实际入口]({S}/core.py#L1770) · [GFN helper]({S}/gfnff_helper.py#L91) · [精修]({S}/relax_backends.py#L410)
""")
page("GFNFF_Source_Audit",f"""
# GFN-FF 源码与 ABI

P96 使用 legacy86_overlay 放进去的参数文件、NBF 文本、20×nat 有序列表和有限域 27 像。每个进入该阶段的请求初始化一次，实际输出 blist、vbond、alist、vangl 和 metadata。Topology.from_nbf 用 try/finally 释放句柄，之后 Stage2 不持有此 calculator。Native 目标初始化内部的单独参数解析、原子对与周期像的细粒度代价没有可认证编译源码/插桩，保留 ABI 总时间。不能把文件读取次数或全部 native 开销归给参数解析。

独立 calculator 的 singlepoint 现成输出 energy+gradient+sigma，C ABI 必须提供三个输出缓冲，未找到该公开绑定的独立 energy-only 或 gradient-only 路径。Fortran engrad 符号与现成 OAM 型别不同；解析导数由该传统力势提供，外部包装未调用 SciPy 逐坐标差分或自动微分。坐标式 periodic constructor 和旧 topology-only 的参数适配入口不同。ASE 包装在物种或 PBC 改变重建句柄，cell 作为当前输入；对所有几何步的内部近邻更新频率不能由 Python 层判定。相同结构 ASE 属性读取已能从本次计算同时取得力、能量和应力。

[拓扑入口]({S}/_vendor/gfnff/topology.py#L42) · [原生符号](../logs/vendor_symbols.txt) · [ASE 缓存]({S}/_vendor/gfnff/ase_calculator.py#L81) · [GFN-FF 原文](https://doi.org/10.1002/anie.202004239) · [供应实现](https://github.com/pprcht/gfnff)
""")
page("Energy_Gradient_Interface",f"""
# 两套目标的导数边界

独立 GFN singlepoint 输入原子序、Bohr 坐标与晶格，返回 Hartree 能量、Hartree/Bohr 原生解析梯度、Hartree 应力张量量纲。本轮 CPU 验证在冻结产生的真实 CIF 上对比此梯度和同一实例 central FD；坐标式构造器使用 stock GFN 参数，结果只确认接口。由 ASE 转换时力是能量梯度取负再换单位。源码没有独立 energy-only 或 gradient-only 计时接口，选择只读某个返回值也会计算联合结果。

P96 Stage2 的 F 是拟合角键 inner products 的误差加固定图上的 LJ 支路。它依赖混合盒变量 x，经拓扑和 metric 映射。它与材料势能不是同一标量，GFN 的 Cartesian force 不等于 Stage2 的 ∂F/∂x。P6 已提供 Stage2 分支解析导数和实验性 Torch AD。二者是对照并保留既有近角/距离截断、求解路径差异和端点风险。

[计算器]({S}/_vendor/gfnff/calculator.py#L325) · [活动 f]({S}/core.py#L1545) · [P6 实现](@EARLY_EXPERIMENTS_ROOT@/20261121_compute-1_sli2cry_p6/src/geometry.py) · [数值证据](P343_Vendor_Singlepoint_Final.csv)
""")
page("LBFGSB_Interface",f"""
# SciPy 数值差分和停止

fprime=None、approx_grad=True、m=10、factr=10⁷、pgtol=10⁻⁵、epsilon=10⁻⁸、maxfun=15000、maxiter=15000、maxls=20。每个独立请求产生新内存，未复用 L-BFGS 曲率历史。SciPy 用 2-point 绝对步长和 bound 检查，正向默认，遇上界可以反向或收短；超小增量有替换策略。梯度用同一基点 f0。ftol=factr·eps64≈2.22×10⁻⁹。tol 规则包含相对 f 降低和投影梯度，无异常终止不代表每次都达 gtol。FG_LNSRCH 是新的 F/g 试探请求，和其内部用于形成 g 的 F 次数分项。

[调用]({S}/core.py#L1879) · [SciPy 内核]({L}/_lbfgsb_py.py) · [差分]({L}/_numdiff.py) · [L-BFGS-B 论文](https://doi.org/10.1137/0916069)
""")
page("Numerical_Variable_Definition",f"""
# 盒变量

x=(m,z)。m 为 1、2 或 3 个晶胞度量张量对角项，即长度平方 Å²，由 lattice_type 1、21/22/23 或 3 映射到等长组。非对角 (G_{{ij}}=r_{{ij}}\sqrt{{m_i m_j}})，相关系数 r 来自初始化。z 通常有 3(n−1) 个无量纲余环系数，z 不是原子的分数坐标本身。P96 通过周期环/余环矩阵映射到 arc，再做 signed tree path 落到分数坐标。原始 metric 盒按 lattice shrink/expand 的平方约束，z 按原 delta_x（历史实际 ±0.45）。在一个请求内，LJ 中的 scaled L₀ 固定而变化的 G 进入 Gram 部分，存在耦合。冻结上下界、维度和输出终止逐结构保存在 P338 原日志。 [定义]({S}/core.py#L1383) · [盒]({S}/core.py#L1440) · [P338 数值收据]({OLD}/P340_lbfgsb_gfnff_algorithm_analysis/P340_LBFGSB_Profile.csv)
""")
out(A/"P343_Gradient_Implementation_Audit.csv",[
 dict(layer="GFN topology-only P96",entry="GFNFFTopology.from_nbf",energy_calls=0,gradient_calls=0,numeric="not applicable",scope="frozen Stage1"),
 dict(layer="GFN separate Cartesian",entry="GFNFFCalculator.singlepoint",energy_calls="joint",gradient_calls="analytic joint",numeric="native backend",scope="standalone probe only"),
 dict(layer="P96 Stage2",entry="SLICES.func + SciPy approx_derivative",energy_calls="no material energy",gradient_calls="2-point absolute epsilon",numeric="FD baseline",scope="frozen"),
 dict(layer="historical P6",entry="GeometryObjective.analytic/TorchGeometry",energy_calls="same mathematical Stage2 model",gradient_calls="analytic / historical AD",numeric="smooth active branch",scope="strong comparator"),
 dict(layer="Stage3",entry="OAM-S TorchScript/ASE",energy_calls="joint forces/stress",gradient_calls="model derivative",numeric="CPU frozen",scope="geometry; no terminal L checkpoint evaluation")])
page("GO_STOP_Decision","""
# P343 裁决

GO 到 CPU 数值剖析。阶段 1 直接复用 GFN 的解析力无法形成 Stage2 梯度加速。Stage2 已有 P6，新的可行性必须在同一目标、同一盒和强基线下测。现成的独立 GFN 联合接口只作接口核对。
""")
