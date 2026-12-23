# 解析 Jacobian 与原目标

度量按等长组传递。ψ_ax=1[g(a)=x]/m_g(a)。∂G_ab/∂m_x=G_ab·(ψ_ax+ψ_bx)/2。∂A_i/∂Z_bc=U_i,cocycle(b)e_c。故对于槽 (i,j)，∂y=A_j·∂G·A_i 加上任一 arc 的导数与另一个 G 加权 arc。Gram 残差导数乘 2w(y−T)。covered 的链式权重为 −24 Kc σ¹² y⁻⁷ 仅当 y>1e−10。非键对由 v=(P_i−P_j)AL0 和 r=||v|| 求导，∂r=vᵀ∂v/r 仅在 r>0。外层有效支 r>1e−8 且 r<cutoff 时乘 −48 Ku σ¹² r⁻¹³。其余平滑支导数为 0，硬 cutoff 的等号处不宣称存在导数。梯度以 Jᵀ·loss multipliers 实现，保存完整 J 与 CSR 边界的实际 nnz。原生 F 继续按原始 float 顺序给优化器。

36 个真实状态的残差 J 逐轴验证最大相对误差 2.9023e-09。梯度相对多步 longdouble 参考最大 2.2789e-09。P6 已有解析 VJP 为主要强对照。P6 返回的浮点 f 与冻结点级数学模型的原始求和可存在差异。真实集成 B9 使用原生 f 加 P6 解析 g。
