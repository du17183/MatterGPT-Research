# 实际计算图

1. P96 CPU 的 ASE ExpCellFilter 读取力和应力。已有 Calculator 状态缓存，同态不会自动重复发起一次模块。
2. ASE Atoms → 原子类型映射 → matscipy ijS → 场 pos、cell、edge_index、edge_cell_shift。E 条边各有整数镜像向量。
3. GraphModel 过滤编译输入字典 → ForceStressOutput。为实际 p 与 3×3 对称应变 ε 建图，对 cell 同步变换。
4. d_e = p_j − p_i + shift_e·cell，产生 l=0/1 的球谐属性。边长归一化 → 8 维 Bessel 和 cutoff → 径向 embedding；原子类型进入 embedding。
5. 两层卷积先线性映射节点，边 MLP 产生逐边权重。e3nn 成员张量积从 source gather 输入，按 destination 聚合。每层完整输出再做门控、readout。第二层自连接（sc）为实际计算。
6. 每原子能量执行类型缩放和平移，叠加 ZBL，再归约 E。一次 autograd.grad 对位置和位移同时反传，F=−∂E/∂p，stress=∂E/∂ε / V。输出转 ASE，优化器继续至原 fmax。
7. 模型的另一分支接受预给 edge_vectors 并求 dE/de。那是本来就有的原生接口，P96 ASE 默认不走该分支。

实际 Shape/Dtype/梯度参与/物化张量字节、以同一原生子模块采集的每帧时间与归约事件保存。各 CSV 观测范围注明。 [张量边与节点](../P358_nequip_source_and_runtime_audit/operator_tensor_nodes.csv) · [实际 CPU profiler](../P358_nequip_source_and_runtime_audit/cpu_profiler_ops.csv) · [完整冻图IR](../model_source/GraphModel.frozen.ir.txt) · [前反向对照](../P358_nequip_source_and_runtime_audit/P358_Force_Autograd_Profile.csv)

模型处于 eval，训练标志控制 create_graph 和 retain_graph，当前均 False。每次都有一个真实标量 E 和一个联合反向。2431 次为优化器跨不同状态的实际调用计数，非重复执行一帧相同的图。总能量、力与应力从输出中各自读取，最终 L 模型能量仍按 P96 守卫禁用。

冻结服务入口与 ASE adapter 代码已保存。 [TorchScript loader](../model_source/runtime_nequip/torchscript.py) · [ASE adapter](../model_source/runtime_nequip/ase.py) · [P96](../../P96_component_aware_backend_repair/src/reconstruction_backend.py) · [逐字节补证](../P358_nequip_source_and_runtime_audit/Force_Autograd_Profile_Scope.md)
