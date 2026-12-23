# 算法定义

## N01 Metric 射线 Euler 消元

compute one metric derivative from homogeneity of the actual P96 target。m·∇ₘF=2Σ w q(q−t)−6Σ active R; substitute one coordinate。复杂度 O(r) reductions plus d−1 native probes。判别量 耐受误差；少一个 F 全量调用的上限。

## N02 逐残差消差

evaluate ΔF before summing residuals。Σ(R_i(x+h)−R_i(x))/h, P6-long-double reference。复杂度 O(d·r)。判别量 共同目标下相对误差与时间。

## N03 历史割线梯度预测

predict the next gradient with a rank-one same-request secant model。ĝ₂=g₁+(g₁−g₀)(s₀ᵀs₁)/(s₀ᵀs₀)。复杂度 O(d)。判别量 下一真实步梯度误差，不共享结构间 Hessian。

## N04 有界轴符号筛选

skip bound-fixed dimensions only when sign is certified。at lo require g−ε>0, at hi require g+ε<0。复杂度 O(d) plus witness。判别量 可冻结轴占比；误冻为零。

## N05 成组随机方向梯度

test random directions as a low-evaluation proposal。ĝ = mean d y yᵀg for unit signed y。复杂度 O(k·costF)。判别量 实际保真与跨随机方向方差。

## N06 分支裕量约束自适应步长

choose forward h by truncation/noise estimate then bound check。h≈sqrt(2u·|F|/|F″|), clipped by shared admissible box and branch。复杂度 O(d) ideal, curvature input separately charged。判别量 不调试高精度参考，不在未知支硬用。

## N07 导数求和消差

sum analytical residual derivatives accurately before T transpose。math.fsum(Jᵢ·rᵢ) per coordinate, differential to existing BLAS。复杂度 O(d·r)。判别量 P6 两尺度误差和数值和开销。

## N08 固定分支复步

hold branches fixed and differentiate holomorphic operands。Im(F_branch(x+i h eᵢ))/h。复杂度 O(d·r)。判别量 离散条件不能用复数比较；真实支处对照。

## N09 切点分支定向修正

apply native FD only to axes whose trial crosses a branch。g_i=g_i^P6 on observed stable branch, fallback native FD on changed branches。复杂度 O(d·r) bound check plus selected probes。判别量 必须优于纯 P6 且保持原生状态。

## N10 误差区间下的投影停机

certify that the raw native pgtol criterion holds across a gradient interval。max(|x−clip(x−(g±ε),l,u)|)。复杂度 O(d) enclosure。判别量 保守证书可用率及假放行。

## N11 非负残差 Armijo 下界

test premature rejection without fully evaluating positive loss terms。partial Σ nonnegative R > F₀+c₁αg₀ᵀp。复杂度 O(r) worst case。判别量 真实试探不误拒；有无可截断的前缀。

## N12 距离阈值事件根

partition a same-structure line segment by LJ cutoff event。solve fixed-cell ||a+t b||²=r_cut² in [0,1]。复杂度 O(number of pairs)。判别量 真实步跨阈事件预测和执行占比。

## N13 耦合 Schur 盒内步

test metric/cocycle curvature coupling before using block Newton。solve PSD-clipped H via Schur then project original box。复杂度 O(d³) probe。判别量 对角、全空间步和原目标验证。

## N14 割线误差拒收

refuse low signal curvature histories under derivative uncertainty。sᵀy > ∑|sᵢ|(εᵢ+ε_prevᵢ)。复杂度 O(d) after gradient checks。判别量 用真实迭代，检测错拒或不提供增量。

## N15 原生目标试探点二次预测

reuse one accepted direction's predicted minimum only for proposing new α。clip(−gᵀp/(pᵀBp),0,α_max)。复杂度 O(d) plus frozen evaluation。判别量 与历史试探和原 Armijo gate对照。

## N16 目标平移的终止映射

test exact f-offset recentering with original stopping reconstruction。F̃=F−b and stop with denominator max(1,|F̃_{k}+b|,|F̃_{k+1}+b|)。复杂度 O(1)。判别量 可逆舍入与停机恢复。

## N17 方向先验的延迟全梯度

evaluate only directional derivative for line-search trials; compute full g after acceptance。φ′(α) from bounded directional FD, reconstruct strong Wolfe test。复杂度 O(2 C_F) per deferred FG versus O(d C_F)。判别量 守住真实方向判定并证明可替换 SciPy seam。

## N18 残差支撑度压缩门

test exact disjoint support occupancy before multi-column probes。support residual incidence; conflict if same residual depends on both columns。复杂度 O(r d²) identification。判别量 实测密度过高即停止，不强行着色。

## N19 可逆二次幂变量变换

exact dyadic transform plus physical stop audit。x=s*y, s=2^k; map box, eps, and descent certificate to original x。复杂度 O(d)。判别量 只在反变换保真且有条件改善上限时进入 solver。

## N20 周期变量基的整数剪切

test non-orthogonal cocycle chart and exact image of its bounds。z'=Uz integer unimodular; native box becomes l≤U⁻¹z'≤u。复杂度 O(d²) + constraint check。判别量 剪切有利时仍须以盒闭合证书放行。
