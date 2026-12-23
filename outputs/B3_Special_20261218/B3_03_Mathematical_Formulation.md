# 03a　从参考程序到受约束的批量映射

## 输入和优化对象

沿用 core.py:1387–1543、1545–1608、1879–1885 和 P348/src/study.py:23。固定从周期图生成的环表示 $C_0$、环与余循环变换的逆矩阵 $U$、目标内积 $T$、原始度量 $M$、有向树、固定参考晶格 $L$ 及排斥参数。三维连通分支有 $n$ 个顶点、$e$ 条周期边。$x=(a,\operatorname{vec}Z)$，$Z\in\mathbb R^{(n-1)\times3}$，$a$ 是自由度量对角分量。$d=k+3(n-1)$，晶格类型 1、21、22、23、3 对应从零编号的轴组 000、011、010、001、012。$k$ 是不同组数。

在 initialize_x_bounds 给出的盒中最小化标量目标。坐标初值来自原度量和余循环。自由轴长平方的上下界按对应原度量对角乘 shrink² 及 $(1.01\,expand)^2$，余循环分量为 $[-\delta_x,\delta_x]$。实际使用调用方给的 bounds，初值由 SciPy 投影。不得另加独立可调晶角、体积罚或周期边数拟合。设 $G_{ii}=a_{g(i)}$，按程序从左至右计算

$$G_{ij}=M_{ij}/\sqrt{M_{ii}}/\sqrt{M_{jj}}\cdot\sqrt{G_{ii}}\cdot\sqrt{G_{jj}},\quad G_{ji}=G_{ij}.$$

$A=U[C_0; Z]$ 表示按行拼接后左乘，$Q=(AG)A^\top$。沿树用父节点值加减有向弧，得到 $H(A)$，未覆盖对距离 $r_l=\max(\|(H(A)_u-H(A)_v)L\|,10^{-8})$。浮点实现必须先作 $H(A)L$ 再减两行，不能把差移入乘法。该分支使用固定 $L$，不是随 $G$ 更新的新晶格。

## 真实目标

有序约束索引为 $(i_t,j_t)$，记 $q_t=Q_{i_tj_t}$，$z_t=q_t-T_{i_tj_t}$。先逐个累加 $m$ 个约束，再按给定未覆盖对次序加入开启排斥且严格低于截止的项。

$$F(x)=\sum_{t=1}^m
\begin{cases}z_t^2+4k_c(\sigma_t/\sqrt{\max(q_t,10^{-10})})^{12},&i_t=j_t\\
w_t z_t^2,&i_t\ne j_t\end{cases}
+\sum_{l:r_l<c_l}4k_u(\sigma_l/r_l)^{12}.$$

$w_t$ 含 angle_weight 与 colattice_weights。$k_c,k_u$ 是传入的两类排斥深度，参数为零时相应项为零。式中求和只定义实数目标，参考舍入程序由 batch_reduce.c 与上游标量代码给出。目标并非形成能或带隙。GFN-FF 用于目标构建，NequIP 负责后续松弛，均不因批量差分而免除。

## 差分和停止

原生为绝对步长 $10^{-8}$ 的有界单边两点差分，非中心差分。若加法无变化，用 $\sqrt{\epsilon_{64}}\operatorname{sgn}_+(x_i)\max(1,|x_i|)$ 代替，零取正。调用 _adjust_scheme_to_bounds，先反向或在必要时缩至可用侧。以 $s_i=\mathrm{fl}(x_i+h_i)$ 构造扰动矩阵，每行仅赋值一个坐标。实际分母 $\delta_i=\mathrm{fl}(s_i-x_i)$，不使用名义步长。非法或零分母退出。$g_i=\mathrm{fl}((F(x^{(i)})-F(x))/\delta_i)$，分子减法也按双精度舍入。

保持 L-BFGS-B 的 m=10、factr=10⁷、pgtol=10⁻⁵、maxls=20、maxiter=15000、原生 maxfun=15000。投影梯度上限及相对下降（按 max(1,|旧值|,|新值|) 归一，阈值 factr 乘机器精度）、迭代限制、线搜索失败与异常均可终止。每个未缓存 FG 包括线搜索的请求都耗 $d+1$ 行，FG 数一般大于 nit。严格模式把原生 maxfun 置为 10⁹，独立的 15000 行控制器优先生效。两协议的终点不一定相同。

原始入口 P401/src/objective_budget_validated.py:14–27、84–215。完整公开推导见 [正确性](B3_03_Correctness_Analysis.md)、[复杂度](B3_03_Complexity_Analysis.md)和 [LaTeX 伪代码](B3_03_Algorithm_Pseudocode.tex)。
