# W44-B　现代数值优化强基线与新颖性边界

**核心问题**　SciPy 可以同时做到并行处理扰动和按输入顺序返回结果。B3 的可检验增量在单进程批量构造几何、点内标量算术和完整 FG 预算核算。单独使用有序 map、FP64 或计数器均不足以支撑独立创新。

## 官方实现与本地源码核对

|对象|已有能力|本轮对照|
|---|---|---|
|[SciPy 1.15.3 L-BFGS-B](https://docs.scipy.org/doc/scipy-1.15.3/reference/optimize.minimize-lbfgsb.html)|原生数值差分，maxfun 在数值求导时可能被超过|Eorig、E0 串行桥接，与同栈 B3 配对|
|[SciPy 1.16 接口](https://docs.scipy.org/doc/scipy-1.16.0/reference/optimize.minimize-lbfgsb.html)及[发行说明](https://docs.scipy.org/doc/scipy-1.16.0/release/1.16.0-notes.html)|引入 workers，可接受整数或 map 型调用。1.16.0 要求 Python 3.11–3.13|主栈固定到 1.16.3，E0、E1 同用 3.12.3|
|[SciPy 优化教程](https://docs.scipy.org/doc/scipy/tutorial/optimize.html)|可复用进程池，也可在 map 中直接对一批点求向量化目标|A1 使用原标量语义，A2 使用普通 NumPy 批|
|[Python 进程池](https://docs.python.org/3.12/library/multiprocessing.html#multiprocessing.pool.Pool.map)|Pool.map 返回有序结果，异步完工次序可不同。无序接口需自行做索引还原|持久化 2、3、4 进程与 2、4 线程先做独立微基准。三进程胜出，主试验不再选参|
|[1.16.3 数值差分源码](https://github.com/scipy/scipy/blob/v1.16.3/scipy/optimize/_numdiff.py#L682-L688)|两点法依次消费 workers 返回的扰动目标，与对应真实差分分母相配|A1 保留 SciPy 的点生成、差商和回填，A1 与 A4 合并|
|[1.16.3 优化器源码](https://github.com/scipy/scipy/blob/v1.16.3/scipy/optimize/_lbfgsb_py.py#L451-L492)|新迭代处检验 nfev 大于 maxfun，无法保证每次新 FG 开始时均有足额预算|把完整 FG 放行检查置于求值前，独立核对 worker 实际行数|

[本机实现](../src/compare44.py)通过临时转发把 workers 交给内部 L-BFGS-B 驱动，保留 fmin 的参数转换，试验后恢复引用。A1 使用已绑定几何状态的等价标量函数，避免反复序列化整个求解器。A2 对每点内部向量化算幂与项，再按原顺序用 `np.add.accumulate` 累加。因而 A2 的差异不可全归于加法顺序。各比较均固定边界、步长和原生停止规则。

## 四种顺序分别控制

1. 不同扰动可同时执行。进程提前完成不会自行改变点内语义。
2. 单点计算的矩阵路径、幂函数、项表达式、编译器变换以及归约会决定最后几位。差商可把末位差按 1/|δ| 放大。
3. 扰动目标必须归还原坐标。有序 map 自然满足此项，B3 显式索引也满足。
4. 迭代更新和线搜索仍由同一 L-BFGS-B 串行决定，需同时保留目标、梯度和停止计数。相同迭代次数并不能证明同轨迹。

[ReproBLAS](https://bebop.cs.berkeley.edu/reproblas/) 使用分箱累加等技术处理可复现运算。[Ahrens、Demmel、Nguyen，ACM TOMS 2020](https://doi.org/10.1145/3389360)研究可复现求和，[伯克利技术报告](https://www2.eecs.berkeley.edu/Pubs/TechRpts/2015/EECS-2015-229.html)说明了与输入顺序无关的目标。B3 要复现一个指定串行累加器的舍入路径。通用可复现和指定串行位模式是两种不同合同，前者不能直接保证后者。本轮未将 ReproBLAS 作为已运行性能臂。

## 预算和实用性能

严格预算至少要求整组准入、实际行计费、并发唯一所有权、失败时处理未完成派发以及返回完整端点。SciPy 默认 workers 不附带这套协议。[W44-E](W44E_Budget_Correctness.md)验证了可移植的父进程包装器。对故障持久化，冻结控制器支持可选同步日志，简化包装器只验证正常和拒绝路径。

解析梯度、解析 Jacobian 加 TRF 会改变导数或迭代语义，具备实用替代价值。[P351 的 B6 对 B9](../../../../../slices-inverse-generation/archive/project/experiments/P348_P352_structure_aware_differentiation/P351_lbfgsb_integration/P351_Paired_Effects.csv)与 [N14 的 87 例](../../N14_deep_4090/confirmation/Paired_Requests.csv)的复算见 [W44-F](W44F_Strong_Baseline_Analysis.md)。不跨数据集直接比较秒数，也没有把这些方法当作逐位复现的反例。

**新颖性判断**　专用批处理对同点计算有实测降时，结合严格算术的实现具有技术价值。轨迹保持和整组预算可由成熟并行差分附加通用协议实现。尚无证据支持将这两项作为排他的独立能力，文献核查也不构成全球首创性证明。
