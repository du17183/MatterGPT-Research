# P441 B16 源码与算术审计

历史 OrderedMetric 在 P416_P437_b3_algorithm_enhancement_discovery/src/ordered_kernels.py，冻结 SHA256 为 1371515db50090aaaeb2b78a8d5478d59a4b2ef977d6112bc8e47dcc6fc5120b。本轮用历史 NumPy 度量构造分支复核，历史 C 度量分支保留此前结果。

StrictMetric 仅在已检查有限性和正对角的上下文下复用原算式的非对角因子，且要求当前平方轴长为正。每次覆盖可变周期项，逐元素仍用两次顺序乘法，沿用原批矩阵乘法、距离和 C 归约。Strict+Workspace 另保留不变周期块与已分配 metric/periodic 空间。遇到不支持条件走冻结 Kernel。

本地 GCC 编译 C 外围函数处理行复制、原索引回填和差分减除，没有替换物理目标。参数为 x86-64、FP64 禁止 fast-math 与 FMA 收缩。动态加载和本地冷启动独立记录。冻结解释器未发现 Numba/Cython。

历史与严格版只有在全部 Objective、Gradient、轨迹、CIF 和预算一致时才视为严格执行等价。真实胜负查看 Native/Hard 完整 P96 与核秒联合门。
