# P397 分离执行顺序、算术归约和分块

原始代码 exact_step_points 依次构造 0..d−1 的扰动。GeometryDerivatives.batch 用 C 连续 FP64 Gram/距离工作数组输入 reduce_many。槽位遍历按原 colattice 序，未覆盖距离尾项按原枚举序，核心每个探针独立浮点累加。有序与倒序差在索引行访问，倒序按原坐标 ID 回填。用同一个保序归约核隔离批执行顺序，普通 NumPy 路径作为不同点内浮点表达的强对照。

分块上限是已有 512 KiB 工作数组估计。局部 C/F、不同批宽、BLAS 1/2 线程交叉使用三份真实归档 Stage 2 目标。完整臂固定单 BLAS/NequIP 线程，进程 RSS 来自驻留 Worker 的高水位。同版本的 SciPy 标量数值差分通过 B0/轻复核引入。自适应高阶 Jacobian 和 SciPy 1.15.3 无等价的批向量 worker 接口，独立 B5 标记 NOT_APPLICABLE，NumPy 批已是直接向量化强基线。
