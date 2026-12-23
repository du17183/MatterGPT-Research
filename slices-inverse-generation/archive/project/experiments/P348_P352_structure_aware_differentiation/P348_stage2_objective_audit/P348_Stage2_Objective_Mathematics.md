# Stage2 冻结目标的数学读出

入口为 P96 CpuGeometry 经 P95 包装调用 SLICES.to_structures，有限 27 像 GFN-FF helper 先构建静态有序角键 inner-product 目标 T。Stage2 的变量 x=(m,z)，m 有 k=1,2,3 个等长组对角度量 Å²，z 有 3(n−1) 个无量纲 cocycle 元素。图不能用自由原子 xyz 替代这组参数。度量 m_j 的上下界分别是冻结初始化对角约束乘 shrink²、(1.01 expand)²，z 由 δx 限定，本批在变量 manifest 明确。G_aa=m_g(a)，G_ab=G0_ab/√G0_aa/√G0_bb × √m_g(a)√m_g(b)。最终晶格由 Cholesky(G) 获得。

A=U·[C;Z]。U 是实际 inverse cycle-cocycle，C 是周期图周期回路整数积，Z 是余环连续参数；因此 raw 周期像先经图证书，迭代没有重新选邻居。树路径 P 的符号和顺序确定分数坐标 PA。非键排斥计算 q_{ij}=||((P_i−P_j)A)L0||₂，L0 是初始化 scaled lattice，保持固定。这部分没有每次最小镜像搜索。重新参数化和交换多重边会改变有序输入，不以同组成作等价。

令 y_k=(AGAᵀ)_{i_k,j_k}，r_k=y_k−T_ij。原生顺序遍历捕获的槽序列 k，重复索引保留。对角贡献为 r_k²+4Kc σ_i¹²·max(y_k,1e−10)⁻⁶，非对角贡献为  angle_weight·w_k·r_k²。有排斥时，按原 uncovered_pair 顺序继续加 4Ku·(σ_ij/s)¹²·1[s<cutoff]，s=max(q_ij,1e−8)。角键 Gram 拟合、covered clamp 与非键 cutoff 是不同残差类型。后者在截断处有有限跳变，两个 max 有折点。低位加法顺序和 BLAS 形状可能影响差分。因此数学等价和 FP64 逐位分开。

S 是由表达式非零系数、相关度量块、树路径及作用边得到的保守上界。默认 0 只在结构层可证不依赖处给出。未把当前尺度的零或小导数当成结构零；在合并多项式前避免用浮点近抵消转成结构零。坐标输出的包装、Cholesky 和 NequIP 属于解后流程。

SciPy 1.15.3 使用 fprime=None, approx_grad=True 的带界两点差分，abs_step=1e−8。m=10，factr=10⁷，pgtol=10⁻⁵，maxfun=maxiter=15000，maxls=20。历史 F=50,953，其中扰动 49,853、基点 1,100。原 R/C 计费包含在线搜索 FG 内做的扰动，不能重复归因。旧精确重复 49 次。历史 Euler 明确不复跑。

[真实源码](@PROJECT_ROOT@/repositories/SLICES-v4.0.2/src/slices/core.py#L1545) · [调用](@PROJECT_ROOT@/repositories/SLICES-v4.0.2/src/slices/core.py#L1879) · [原 P347](@PROJECT_ROOT@/experiments/P343_P347_gfnff_gradient_solver_discovery/P347_final_confirmation/P347_README.md)
