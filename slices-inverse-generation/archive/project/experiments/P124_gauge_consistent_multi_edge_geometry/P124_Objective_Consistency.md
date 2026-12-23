# P124 目标、约束和评价口径

原始 SLI2Cry 的 Stage 2 从同一 GFN-FF 数值目标出发。变量含晶胞对角度量和 cocycle，初始相关系数固定，按原生比例给定边界。周期电压与循环固定，边弧是固定绕行和待优化 cocycle 的线性组合。每个目标矩阵、实际损失索引、权重与边界保存在 [48 个原始目标](data/48_targets_identity.jsonl.gz)。

| 方法 | 目标和先验 | 自由度和边界 | 计算 |
| --- | --- | --- | --- |
| B0 Stage 1 | 标准放置及 GFN-FF 目标缩放 | 原始 F、H | 复用历史共同初值。 |
| B1 原生 Stage 2 | \(\sum_k w_k(a_{i_k}Ga_{j_k}^T-P_{i_kj_k})^2\)，加已覆盖键斥力，以及未覆盖近对的截断 \(4\epsilon(\sigma/r)^{12}\) | 晶格类型绑定对角度量，保持原相关系数。cocycle 与晶格均有原生 box 边界 | L-BFGS-B 前向差分。 |
| B2 P6 解析 Stage 2 | 同一标量、截断和钳位，按分支解析梯度 | 同 B1 | 同预算 L-BFGS-B。 |
| B3 固定 F 错规约负控 | \(\sum_e(\phi(v_e)^\top g-P_{ee})^2\)，用错配标签 | 固定 F，六维 G，无原生 box | 一次 SVD 最小范数解。失败退 B0。 |
| B4 固定 F 正确规约 | 同 B3 的目标形式和每边 \(P_{ee}\)，用一致的 \(v_e\) | 同 B3 | 同 B3。 |
| 消融 | 最短镜像、乘重数、仅 t、按端点均值方程 | 固定 F，保留相同六维和 SPD 护栏 | 各臂的信息和目标配对规则显式保存。 |

原生对角权重为 1，非对角权重是 angle_weight × colattice_weights，本合同 angle_weight=0.5。已覆盖、未覆盖的斥力使用各自 eps 参数，后者按原 Stage 1 晶格计算，距离钳位和截断执行源码。B1/B2 的 factr=1e7、pgtol=1e−5、maxfun=maxiter=15000、maxls=20、m=10，差分 epsilon 为 1e−8。B3/B4 的 rcond=1e−8，G 最小特征值必须 >1e−8、条件数≤1e4。最低范数是按同初值选择零空间解，目标没有额外的显式岭正则。

**B1/B2 是同目标优化比较。** B3/B4 只定位规约造成的差异。简化版相对原生的变化同时涉及丢去角项/斥力、放开晶胞自由度和冻结坐标，属于不同目标的辅助诊断。原生已使用全部有效带标签边，规约一致的换表示保留已知确定性边向量。NequIP OAM-L 的共同单点用于独立检查能量与力。旧 AMFR Stage 3 指标来自已弛豫结构，以独立列呈现。

[原生目标](../../repositories/SLICES-v4.0.2/src/slices/core.py#L1545) · [原生参数化](../../repositories/SLICES-v4.0.2/src/slices/core.py#L1439) · [P6 解析式](../../../experiments/20261121_compute-1_sli2cry_p6/src/geometry.py#L55) · [数值结果](P124_48_Case_Comparison.csv)。
