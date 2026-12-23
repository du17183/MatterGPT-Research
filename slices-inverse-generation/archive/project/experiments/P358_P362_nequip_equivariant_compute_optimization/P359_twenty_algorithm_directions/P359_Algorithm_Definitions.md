# 算法定义及对照

## K01 标量和三维内积的收缩次序

标量 (xw)y0，收缩向量 (x·(y1/√3))w；比较直接乘积和 bmm。强参照为 实际序列化 e3nn TP。适用范围为 CPU路径和VJP。保持权重和真实场，记录顺序、精度和误差。增益外推上限按本轮联合模型占全程 6.89% 计算，局部结果需要在实际计算上验证。复杂度与结构规模按下节登记。

[e3nn](https://docs.e3nn.org/en/stable/api/o3/o3_tp.html) · [CuEq](https://nvidia.github.io/cuEquivariance/) · [OEQ](https://arxiv.org/abs/2501.13986) · [AOT](https://docs.pytorch.org/docs/main/user_guide/torch_compiler/torch.compiler_backward.html)

## K02 可达常数通道的微分消元

实际球谐 Y0=1 且 dY0/dv=0，只在保证该输入合同下省去两个标量乘法。强参照为 完全同形状张量积 e3nn。适用范围为 实际坐标流和模型力。保持权重和真实场，记录顺序、精度和误差。增益外推上限按本轮联合模型占全程 6.89% 计算，局部结果需要在实际计算上验证。复杂度与结构规模按下节登记。

[e3nn](https://docs.e3nn.org/en/stable/api/o3/o3_tp.html) · [NequIP](https://www.nature.com/articles/s41467-022-29939-5) · [MACE](https://arxiv.org/abs/2206.07697)

## K03 运行态径向权重块支撑的精确筛查

找 w_path 全零的端点和通道，零阈值，核对扰动下结构性。强参照为 原生同路径与逐元素非零。适用范围为 实际边权与对流。保持权重和真实场，记录顺序、精度和误差。增益外推上限按本轮联合模型占全程 6.89% 计算，局部结果需要在实际计算上验证。复杂度与结构规模按下节登记。

[OEQ](https://arxiv.org/abs/2501.13986) · [CuEq](https://nvidia.github.io/cuEquivariance/) · [Allegro](https://www.nature.com/articles/s41467-023-36329-y)

## K04 对角 CG 的符号与指数表示

三维 scalar contraction C_ij=δ_ij/√3，以三项对角和与实际生成核对照。强参照为 原 e3nn 编译的 CG 路径。适用范围为 CPU真实向量及链式对偶。保持权重和真实场，记录顺序、精度和误差。增益外推上限按本轮联合模型占全程 6.89% 计算，局部结果需要在实际计算上验证。复杂度与结构规模按下节登记。

[e3nn_source](https://github.com/e3nn/e3nn/tree/main/e3nn/o3/_tensor_product) · [CuEq](https://nvidia.github.io/cuEquivariance/) · [OEQ](https://arxiv.org/abs/2501.13986)

## K05 共享径向范数的切空间 VJP

用同一 r,n 作 Y1=√3 n，原始 r；VJP d_r n+√3/r(I−nnᵀ)d_Y1。强参照为 冻结图 SH/边长的原生反向。适用范围为 CPU完整模型调用。保持权重和真实场，记录顺序、精度和误差。增益外推上限按本轮联合模型占全程 6.89% 计算，局部结果需要在实际计算上验证。复杂度与结构规模按下节登记。

[NequIP](https://www.nature.com/articles/s41467-022-29939-5) · [Autograd](https://docs.pytorch.org/docs/main/notes/autograd.html) · [MACE](https://arxiv.org/abs/2206.07697)

## K06 消息收缩分块接续聚合

固定原边顺序按块算 TP，再按原 destination 顺序 scatter_add_，计反向临时量。强参照为 当前同时物化 E×通道的 tp_scatter。适用范围为 CPU同图前向和VJP。保持权重和真实场，记录顺序、精度和误差。增益外推上限按本轮联合模型占全程 6.89% 计算，局部结果需要在实际计算上验证。复杂度与结构规模按下节登记。

[OEQ](https://arxiv.org/abs/2501.13986) · [CuEq](https://nvidia.github.io/cuEquivariance/) · [NequIP](https://www.nature.com/articles/s41467-022-29939-5)

## K07 力的端点发生矩阵稀疏转置

常数 B_{ei}=−1,B_{ej}=+1；以 CSR / 稠密 matmul 对真实边梯度转置。强参照为 原生边导数+index_add。适用范围为 CPU Torch参考，CUDA核不可见。保持权重和真实场，记录顺序、精度和误差。增益外推上限按本轮联合模型占全程 6.89% 计算，局部结果需要在实际计算上验证。复杂度与结构规模按下节登记。

[NequIP_ASE](https://nequip.readthedocs.io/en/develop/api/ase.html) · [OEQ](https://arxiv.org/abs/2501.13986) · [FP](https://doi.org/10.1137/0914050)

## K08 实际Irrep路径的Warp占用上界

按每条path 1或3个输出及32线程分组，对实测shape做储存需求和空lane计数。强参照为 同源码OpenEquivariance、cuEquivariance。适用范围为 解析参考；GPU warp kernel不可见。保持权重和真实场，记录顺序、精度和误差。增益外推上限按本轮联合模型占全程 6.89% 计算，局部结果需要在实际计算上验证。复杂度与结构规模按下节登记。

[OEQ_source](https://passionlab.github.io/OpenEquivariance/supported_ops/) · [Triton](https://github.com/triton-lang/triton) · [CUTLASS](https://github.com/NVIDIA/cutlass)

## K09 逐位可逆保存张量压缩

仅当 fp16 往返相等且 signed-zero 不变，才打包 FP32 保存张量。强参照为 同原生计算图与保存钩子计数。适用范围为 CPU实际保存和恢复。保持权重和真实场，记录顺序、精度和误差。增益外推上限按本轮联合模型占全程 6.89% 计算，局部结果需要在实际计算上验证。复杂度与结构规模按下节登记。

[AOT](https://docs.pytorch.org/docs/main/user_guide/torch_compiler/torch.compiler_backward.html) · [Autograd](https://docs.pytorch.org/docs/main/notes/autograd.html) · [AOT_source](https://github.com/pytorch/pytorch/blob/main/torch/_functorch/aot_autograd.py)

## K10 按实际路径规模选择收缩实现

以实际 Irrep/path 的工作维度预测 direct 与 bmm，按小图拟合留出预测。强参照为 恒定 e3nn 和逐形状时间oracle。适用范围为 CPU成本模型；GPU autotune不可见。保持权重和真实场，记录顺序、精度和误差。增益外推上限按本轮联合模型占全程 6.89% 计算，局部结果需要在实际计算上验证。复杂度与结构规模按下节登记。

[Triton](https://github.com/triton-lang/triton) · [CuEq_source](https://github.com/NVIDIA/cuEquivariance/releases) · [OEQ_source](https://passionlab.github.io/OpenEquivariance/supported_ops/)

## K11 边变量 VJP 的力与应力拉回

单次原生 edge_force 求导；F=-Bᵀa，σ=sym(eᵀa)/V。强参照为 冻结 ForceStressOutput 位置与对称应变支路。适用范围为 CPU完整模型和端点诊断。保持权重和真实场，记录顺序、精度和误差。增益外推上限按本轮联合模型占全程 6.89% 计算，局部结果需要在实际计算上验证。复杂度与结构规模按下节登记。

[NequIP](https://www.nature.com/articles/s41467-022-29939-5) · [NequIP_ASE](https://nequip.readthedocs.io/en/develop/api/ase.html) · [Autograd](https://docs.pytorch.org/docs/main/notes/autograd.html)

## K12 位置与应变的精确AD模式对照

单原生反向 vs 方向 JVP 逐轴，用同能量图核对 dE。强参照为 原生一次 energy→autograd.grad。适用范围为 CPU实测。保持权重和真实场，记录顺序、精度和误差。增益外推上限按本轮联合模型占全程 6.89% 计算，局部结果需要在实际计算上验证。复杂度与结构规模按下节登记。

[Autograd](https://docs.pytorch.org/docs/main/notes/autograd.html) · [AOT](https://docs.pytorch.org/docs/main/user_guide/torch_compiler/torch.compiler_backward.html) · [HVP](https://doi.org/10.1162/neco.1994.6.1.147)

## K13 从同权重标量能量取矩阵自由曲率

∇(vᵀ∇E)；用成对力差和不同步长核对同邻居图。强参照为 同坐标结构的中央差分梯度。适用范围为 CPU真实HVP。保持权重和真实场，记录顺序、精度和误差。增益外推上限按本轮联合模型占全程 6.89% 计算，局部结果需要在实际计算上验证。复杂度与结构规模按下节登记。

[HVP](https://doi.org/10.1162/neco.1994.6.1.147) · [NequIP](https://www.nature.com/articles/s41467-022-29939-5) · [Trust](https://ntrs.nasa.gov/citations/20040100728)

## K14 曲率候选步的原势接受判定

HVP给沿力方向的 Rayleigh 曲率，gclip 是相同范数预算；比较一轮 BFGS 和试探步。强参照为 同初值原生ASE BFGS和冻结停止条件。适用范围为 CPU一步局部；不放行替换优化器。保持权重和真实场，记录顺序、精度和误差。增益外推上限按本轮联合模型占全程 6.89% 计算，局部结果需要在实际计算上验证。复杂度与结构规模按下节登记。

[ASE](https://docs.ase-lib.org/ase/optimize.html) · [HVP](https://doi.org/10.1162/neco.1994.6.1.147) · [Trust](https://ntrs.nasa.gov/citations/20040100728)

## K15 可逆性审计的角向路径精度分配

只舍入实际角特征 l=1 的值，检查相同能量图的力与等变误差。强参照为 全FP32角特征、FP64输出。适用范围为 CPU精度扰动，GPU数值不可推断。保持权重和真实场，记录顺序、精度和误差。增益外推上限按本轮联合模型占全程 6.89% 计算，局部结果需要在实际计算上验证。复杂度与结构规模按下节登记。

[FP](https://doi.org/10.1137/0914050) · [NequIP](https://www.nature.com/articles/s41467-022-29939-5) · [CuEq](https://nvidia.github.io/cuEquivariance/)

## K16 实际径向权重矩阵条件秩检查

实际 W_e 按块奇异值截断，记录相对误差及实际TP偏差。强参照为 完整 radial MLP 已计算边权。适用范围为 CPU代数上界和实际TP输出。保持权重和真实场，记录顺序、精度和误差。增益外推上限按本轮联合模型占全程 6.89% 计算，局部结果需要在实际计算上验证。复杂度与结构规模按下节登记。

[MACE](https://arxiv.org/abs/2206.07697) · [Allegro](https://www.nature.com/articles/s41467-023-36329-y) · [CuEq](https://nvidia.github.io/cuEquivariance/)

## K17 带Frobenius误差上界的径向权重稀疏门

用 |Δz|≤‖Δw‖∞×‖坐标对应线性项‖2 的当前态上界；导数审查单列。强参照为 保留全部真实径向路径。适用范围为 CPU实际权重及力风险。保持权重和真实场，记录顺序、精度和误差。增益外推上限按本轮联合模型占全程 6.89% 计算，局部结果需要在实际计算上验证。复杂度与结构规模按下节登记。

[OEQ](https://arxiv.org/abs/2501.13986) · [e3nn](https://docs.e3nn.org/en/stable/api/o3/o3_tp.html) · [AngleDistill](https://www.nature.com/articles/s41524-026-02062-5)

## K18 保守形式的径向力蒸馏首检

独立极小 Student 学 E=元素偏置+不变径向基线性组合，F=-∇E。强参照为 冻结双层NequIP Teacher。适用范围为 CPU拟合留出开发结构。保持权重和真实场，记录顺序、精度和误差。增益外推上限按本轮联合模型占全程 6.89% 计算，局部结果需要在实际计算上验证。复杂度与结构规模按下节登记。

[Distill](https://pubs.rsc.org/en/content/articlehtml/2025/dd/d5dd00085h) · [AngleDistill](https://www.nature.com/articles/s41524-026-02062-5) · [DistillEnsemble](https://arxiv.org/abs/2503.14293)

## K19 双层模型删除末层的可辨识性筛查

用第一层已可测标量作线性重建头，分别核对余层与昂贵计算的保留必要性。强参照为 第二层原始读出与同一教师。适用范围为 CPU结构留出诊断。保持权重和真实场，记录顺序、精度和误差。增益外推上限按本轮联合模型占全程 6.89% 计算，局部结果需要在实际计算上验证。复杂度与结构规模按下节登记。

[Allegro](https://www.nature.com/articles/s41467-023-36329-y) · [MACE](https://arxiv.org/abs/2206.07697) · [AngleDistill](https://www.nature.com/articles/s41524-026-02062-5) · [Equiformer](https://arxiv.org/abs/2206.11990) · [EquiformerV2_source](https://github.com/atomicarchitects/equiformer_v2)

## K20 力代理的信赖域覆盖与查询记账

割线投影 F̂(x)；接受仍需同固定目标精确值和真 fmax，区分候选与接受步。强参照为 每步完整 NequIP / 常力和 HVP 代理。适用范围为 真实相邻优化态；剩余查询不计假加速。保持权重和真实场，记录顺序、精度和误差。增益外推上限按本轮联合模型占全程 6.89% 计算，局部结果需要在实际计算上验证。复杂度与结构规模按下节登记。

[ASE](https://docs.ase-lib.org/ase/optimize.html) · [Trust](https://ntrs.nasa.gov/citations/20040100728) · [HVP](https://doi.org/10.1162/neco.1994.6.1.147)

## 复杂度及正向增益的限度

K01–K06 的工作量按 E 条边、C 个通道和 l=0/1 的路径计算，在本模型是 O(EC)，原生已经显式消掉未出现的高阶组合。K03、K17 的 eligibility 检查也扫描 O(EC)，后者界为实数数学下的局部输出界，不自动约束力梯度。K07 incidence 回拉 O(E) 但储存、规约及共同计算 VJP 都计入。K08 warp 尾部利用率属于分析值。K09 扫描保存激活 O(S)，S 为逻辑 saved 元素；K10 样本选择的代价随路径和每结构记录数增长。K11 仍需一次真实能量图前向和边 VJP，外加 O(E) 的端点和力矩计算。K12 纯位置全轴需要 3N 个方向，原生联合反向一次得到完整梯度。K13/14 每条曲率方向需要额外二阶反传，候选步的实际校验仍需一次原生计算；无迭代收益证据。K15 同步保持前向和反向路径，量化诊断没有节省推理图 FLOPs。K16 测试的 SVD 按矩阵大小是稠密算子，顶替不了已经生成的径向输出。K18/19 分别缩为径向线性回归和一级隐藏层的线性读出；前者推理为 O(E×basis)，后者还包含第一条 full convolution。K20 割线路径 O(N)，计时不包括本必须执行的真模型验收。每项的预期安全收益为对应的原计算阶段可省时间，不能与未实现的全程跳过法相加。
