# 文献与公开实现

2026-12-09 核查论文、项目和已安装源码。最接近基线为 e3nn 的选择规则与 codegen、OpenEquivariance 的 fused CG/散射、NVIDIA cuEquivariance 的 segmented tensor，编译和 autograd 采用公开 AOTAutograd/PyTorch 文档。L-BFGS、HVP、信赖域和蒸馏都有直接先例。第三方仓库用于核对其声明与公开实现，GPU 后端没有在本环境跑分。每方向至少三项关系见 [60+ 条关联](../P359_twenty_algorithm_directions/P359_Related_Work_Comparison.csv)。此扫描不是全球专利或查新认证。

- [NequIP](https://www.nature.com/articles/s41467-022-29939-5) · 原始等变模型与能量导数
- [e3nn](https://docs.e3nn.org/en/stable/api/o3/o3_tp.html) · 标准路径选择、归一化和代码生成
- [e3nn_source](https://github.com/e3nn/e3nn/tree/main/e3nn/o3/_tensor_product) · 公开 TensorProduct 代码
- [CuEq](https://nvidia.github.io/cuEquivariance/) · NVIDIA segmented tensor primitives
- [CuEq_source](https://github.com/NVIDIA/cuEquivariance/releases) · 后端发布和动态 shape 优化
- [OEQ](https://arxiv.org/abs/2501.13986) · GPU 稀疏 CG、前反向和融合
- [OEQ_source](https://passionlab.github.io/OpenEquivariance/supported_ops/) · 算子支持和硬件限制
- [Allegro](https://www.nature.com/articles/s41467-023-36329-y) · 严格局部等变势
- [Allegro_source](https://github.com/mir-group/allegro) · 实现
- [MACE](https://arxiv.org/abs/2206.07697) · 高阶等变信息和共享收缩
- [MACE_source](https://github.com/ACEsuit/mace) · 实现
- [Equiformer](https://arxiv.org/abs/2206.11990) · 替代等变架构和通道
- [EquiformerV2_source](https://github.com/atomicarchitects/equiformer_v2) · 另一 SO(3) 公开实现
- [Triton](https://github.com/triton-lang/triton) · 通用编译和 autotune
- [CUTLASS](https://github.com/NVIDIA/cutlass) · 块级 CUDA 布局
- [AOT](https://docs.pytorch.org/docs/main/user_guide/torch_compiler/torch.compiler_backward.html) · AOTAutograd 编译的反向语义
- [AOT_source](https://github.com/pytorch/pytorch/blob/main/torch/_functorch/aot_autograd.py) · AOTAutograd 公开代码
- [Autograd](https://docs.pytorch.org/docs/main/notes/autograd.html) · 保存、计算图和 VJP
- [NequIP_ASE](https://nequip.readthedocs.io/en/develop/api/ase.html) · 实际工程接口
- [HVP](https://doi.org/10.1162/neco.1994.6.1.147) · 矩阵自由 Hessian 向量积
- [ASE](https://docs.ase-lib.org/ase/optimize.html) · 经典 BFGS 检查与精修
- [Trust](https://ntrs.nasa.gov/citations/20040100728) · 多保真信赖域模型管理
- [FP](https://doi.org/10.1137/0914050) · 求和舍入
- [Distill](https://pubs.rsc.org/en/content/articlehtml/2025/dd/d5dd00085h) · 势模型蒸馏和独立 Student
- [AngleDistill](https://www.nature.com/articles/s41524-026-02062-5) · 角关系蒸馏及力目标
- [DistillEnsemble](https://arxiv.org/abs/2503.14293) · 集成标签和力-能量学生训练
