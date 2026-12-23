# D01 与 P6 源码和协议

P6 的 GeometryObjective 初始化签名路径矩阵 S。其完整向量版还预投影 T 和周期常数到非键对，解析版改变函数及梯度接口。B1 由已封存历史类实际构造 S，按 S·arc 替换路径归约，保留原生差分。P340 与 P341 另评完整 P6。原 P6 的 48 对在 Stage1+2 加速中位 1.27×，另有一条目标恶化 12.7%。旧队列来自 AMFR/MP-20，不并入新计时。 [历史类](@EARLY_EXPERIMENTS_ROOT@/20261121_compute-1_sli2cry_p6/src/geometry.py) · [历史协议](@EARLY_EXPERIMENTS_ROOT@/20261121_compute-1_sli2cry_p6/configs/protocol.json) · [历史结果](@EARLY_EXPERIMENTS_ROOT@/20261121_compute-1_sli2cry_p6/README.md)

D01 用已冻结 C 内核按树拓扑逐边 FP64 左折叠。B1/B2 在同一 Stage2 求解入口接管，仍用共同的初始化、原生 GFN、L-BFGS-B 配置、ASE NequIP 和 CIF 验证。首次真实坐标比较失败会退回。原始起点、目标、盒约束分别核对摘要。 [D01](@PROJECT_ROOT@/experiments/P314_P337_p96_reconstruction_optimization/src/algebra.py) · [执行器](../src/replay.py)
