"""Document measured and proven limits of the derivative implementations."""
from collections import Counter
from statistics import median
from study import R,A,B,C,rows,out,md
def main():
    v=rows(C/"P350_Gradient_Accuracy.csv")
    tab=[]
    for arm in dict.fromkeys(r["arm"] for r in v):
        a=[r for r in v if r["arm"]==arm]
        count=sum(r["gradient_bitwise_native"]=="True" for r in a)
        tm=median(float(r["wall_ns"]) for r in a)/1e6
        er=max(float(r["relative_l2"]) for r in a)
        tab.append(dict(arm=arm,n=len(a),local_gradient_bitwise=count,median_instrumented_ms=tm,max_rel=er))
    out(C/"P350_Method_Summary.csv",tab)
    m={a["arm"]:a for a in tab}
    q=rows(C/"P350_Analytic_Jacobian_Results.csv")
    md(C/"P350_Analytic_Jacobian.md",f"""
# 解析 Jacobian 与原目标

度量按等长组传递。ψ_ax=1[g(a)=x]/m_g(a)。∂G_ab/∂m_x=G_ab·(ψ_ax+ψ_bx)/2。∂A_i/∂Z_bc=U_i,cocycle(b)e_c。故对于槽 (i,j)，∂y=A_j·∂G·A_i 加上任一 arc 的导数与另一个 G 加权 arc。Gram 残差导数乘 2w(y−T)。covered 的链式权重为 −24 Kc σ¹² y⁻⁷ 仅当 y>1e−10。非键对由 v=(P_i−P_j)AL0 和 r=||v|| 求导，∂r=vᵀ∂v/r 仅在 r>0。外层有效支 r>1e−8 且 r<cutoff 时乘 −48 Ku σ¹² r⁻¹³。其余平滑支导数为 0，硬 cutoff 的等号处不宣称存在导数。梯度以 Jᵀ·loss multipliers 实现，保存完整 J 与 CSR 边界的实际 nnz。原生 F 继续按原始 float 顺序给优化器。

36 个真实状态的残差 J 逐轴验证最大相对误差 {max(float(x['jac_relative']) for x in q):.5g}。梯度相对多步 longdouble 参考最大 {m['dense_analytic_Jt']['max_rel']:.5g}。P6 已有解析 VJP 为主要强对照。P6 返回的浮点 f 与冻结点级数学模型的原始求和可存在差异。真实集成 B9 使用原生 f 加 P6 解析 g。
""")
    md(C/"P350_Sparse_FD_Implementation.md","""
# 稀疏与分色差分

P349 的 support 由精确零模式及恒等式建立，原始 P96 所测的 18 个冲突图均完整。建立逐残差验证和冲突组恢复小程序只用于证伪，没有继续搭建无节约的生产 B3。保留下界、构图耗时、同组无共享行的证明和全部 FD 警戒证据。Central 仍可作为参考误差，不是彩色中央拟合结果。

[P349 结构证明](../P349_jacobian_sparsity_analysis/P349_Jacobian_Sparsity.md)
""")
    md(C/"P350_Autodiff_Compatibility.md",f"""
# 自动微分兼容性

原生 SLICES.func 的 NumPy 与 C 拓扑初始化不能直接由 Torch backprop 穿过。将固定已知图、U、常量、盒和当前 branch mask 作为已固定输入，在数学等价的 P6 Torch forward 图上比较。B5 在联合接口单独调用原生 f 值，AD 只提供梯度。块内的矩阵乘、sqrt 与乘幂可微。离散邻居关系、周期像、初始 GFN、硬 cutoff 和有界投影不参与普通自动微分。极近截断须单独判断导数意义。实际 CPU AD 最大梯度误差 {m['cpu_autodiff']['max_rel']:.5g}，没有执行 GPU、JAX 或新增 C++ AD。
""")
    md(C/"P350_Vectorized_FD.md",f"""
# 普通 batch 与有序编译 batch

按 SciPy 表示位移与盒边界构造 n 个单轴试探。共享静态周期输入，按 lane 计算 A、G 与 Gram；树递推保留原 IEEE 加/减顺序，距离只抽出原消费槽。编译 C 每个 lane 内用 libm、原槽顺序和原始左结合归约。编译禁用 FMA contraction 与 fast math，保留准确的非线性分支与 native f0。SciPy 接口返回同一 x 的联合 (F,g)。此实现降低每批耗时，仍逐一评价各扰动状态，不凭较少接口调用宣称减少 F。

普通 NumPy 批在 {m['numpy_batch']['local_gradient_bitwise']}/36 梯度点保持位级。编译批 {m['compiled_order_batch']['local_gradient_bitwise']}/36，局部实测中位 {m['compiled_order_batch']['median_instrumented_ms']:.3f} ms，D01 逐轴为 {m['D01_forward']['median_instrumented_ms']:.3f} ms。工作数组估计和 RSS 列已保存；无 host-device 复制。CPU 2 子进程分支的热调度和冷启动另单列。版本确认前零假设是不能把这些结果当作跨系统保证。

[代码](../src/derivatives.py) · [局部性能](P350_Vectorized_FD_Results.csv) · [多进程](P350_Multiprocess_FD.csv) · [真实 FG 轨迹](P350_Adaptive_Stage2_Convergence.csv)
""")
    md(C/"P350_Hybrid_Differentiation.md",f"""
# 分项混合求导

Gram 拟合和 covered 排斥用解析 Jᵀ；uncovered 行的解析 multiplier 在主结果中置零，用 native L0 和相同距离、clamp、cutoff 的独立子目标作三点有限差分再加回。固定的 m 对这部分严格没有影响，因此只给 z 做数值扰动。不会同时对这部分贡献使用两种导数。原生 f 返回完整公式。最大相对误差 {m['hybrid_term_split']['max_rel']:.5g}。混合方法用于真实强对照；因中央试探需双倍 z 次子目标，优势需依 P351 实际数据判断。
""")
    md(C/"P350_GO_STOP_Decision.md","""
# P350 裁决

B4 显式 J、B5 CPU AD、B6 有序批差分、B7 split 同时进入不能改物理目标的 P351 pilot。B6 优先考虑数值等价，B8 记为同方案不重计。已记录 relative、scaled、central 的误差、实际 Stage2 收敛与坐标哈希，保留原多步参考的边界限制。真正收益需与 P6 和 D01 完整配对并过几何门。
""")
if __name__=="__main__":main()
