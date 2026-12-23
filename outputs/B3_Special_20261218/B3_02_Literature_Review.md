# 02　已有技术与本研究的问题边界

检索与核对截至 2026-12-18。优先期刊、正式会议、源码标签和官方文档。网页动态版本只用来界定通用能力。本机实测版本另列。以下是算法谱系与最近邻对照，无法据此推断历史作者的阅读顺序。没有以检索未命中作为原创证明。

## 一　五个近邻与十二类问题

1. **并行有限差分、并行拟牛顿。** Byrd 等提出盒约束有限记忆方法。Gerber 与 Furrer 的 optimParallel 将梯度需要的目标值分配给进程并缓存结果，有中心与前向差分选择。外层搜索仍有前后依赖。B3 沿用拟牛顿迭代，处理的是一批独立点的几何执行和逐行参考算术，不能主张首创并行 L-BFGS-B。
2. **批量数值微分、向量目标。** [SciPy 1.15.3 源码](https://github.com/scipy/scipy/blob/v1.15.3/scipy/optimize/_numdiff.py)的稠密两点路径按列处理，并已使用实际可表示增量。[1.16.0 官方说明](https://docs.scipy.org/doc/scipy-1.16.0/reference/optimize.minimize-lbfgsb.html)加入 workers，且明确数值梯度可能突破 maxfun。[官方教程](https://docs.scipy.org/doc/scipy/tutorial/optimize.html)示范 vectorized_maplike 将迭代器堆叠为数组再传给特定目标。本研究的 T 臂按这一思想引入项目批目标。不能将堆叠动作作为贡献。另有[向量化 Jacobian 接口](https://docs.scipy.org/doc/scipy/reference/generated/scipy.differentiate.jacobian.html)，其自适应模板不保证同一请求序列。
3. **确定性归约、浮点复现、优化过程复现。** [Pool.map](https://docs.python.org/3/library/multiprocessing.html)有序返回解决结果与坐标的对应关系，没有规定函数内部使用何种求和。[NumPy sum](https://numpy.org/doc/stable/reference/generated/numpy.sum.html)在部分情形下使用部分成对求和。本项目 N 已用 add.accumulate，它仍可能因幂的逐项实现而偏离。Ahrens 等采用可复现累加器，[ReproBLAS 源码](https://github.com/willow-ahrens/ReproBLAS)与[项目主页](https://bebop.cs.berkeley.edu/reproblas/)提出独立于归约顺序的重现目标。Collange 等及 [ExBLAS](https://github.com/riakymch/exblas)研究高精度并行归约。两者的正确结果均可能不同于旧版逐项舍入。项目官网直连受限时使用原论文元数据与代码仓核对。未把这些库当成本机实测臂。
4. **函数评价预算。** Hansen 等的 COCO 用目标评价次数刻画黑盒优化成本。计量标准本身不规定何时停止 L-BFGS-B、整组拒绝、异常挂账和恢复策略。P403 保持既有行定义，并实现一组差分中基点、批次和停止状态的事务边界。W47 的通用包装亦能守住该边界。
5. **稀疏 Jacobian、结构感知优化、自动微分。** Curtis 等借不相冲突的变量支撑合并扰动。Hill 与 Dalle 进一步研究稀疏性检测。残差 Jacobian 可用支撑，标量总和会丢失归属。P349 发现的 18 个完全冲突图直接限制了此处的列压缩。Baydin 等综述的 AD 可求选定计算分支的导数。P350 实现 CPU AD，优化器实际接收的前向差分仍可与 AD 不同。[SciPy TRF](https://docs.scipy.org/doc/scipy/reference/generated/scipy.optimize.least_squares.html)处理残差最小二乘和边界，改变信赖域路径。P6、P351、N14 为实际对照。
6. **晶体重构。** Xiao 等的 SLICES 及[作者实现](https://github.com/xiaohang007/SLICES)确定周期图到三维几何的应用背景。沿用其目标，具体代码以本地 v4.0.2 为准。本文不把晶体表示、目标物理模型或力场算作 B3 贡献。

## 二　不同可复现定义

A 为固定平台、固定排程下重复得到相同输出。B 为允许执行次序变化仍获得同一输出。C 为在给定平台、环境、初值和停止协议下与指定参考输出逐位相同。一个固定错误的求和次序也可以满足 A。高精度可重现归约可能满足 B 而不满足 C。B3 追求 C，允许不同扰动行跨行调度，但严格限制行内次序。未承诺任意排序不变。W47 反序实验直接检验这条边界。

## 三　近期研究

2024 年 SC Workshops 的工作展示非结合性在 HPC 和学习程序中的传播。2025 年 TMLR 工作给出适用于稀疏导数的检测方法，不能消去实际存在的冲突。2026 年 Li 等预印本关注带噪随机差分及先导校准，与本研究固定确定性步长及参考轨迹的目标不同。2026 项按预印本引用，未声称同行评议。文献只支持方法关系。有关 B3 的计时或正确性均来自本项目，不从论文外推。

## 核对过的论文与原始链接

- [An invertible, invariant crystal representation for inverse design of solid-state materials using generative deep learning](https://doi.org/10.1038/s41467-023-42870-7)，Hang Xiao and Rong Li and Xiaoyang Shi and Yan Chen and Liangliang Zhu and Xi Chen and Lei Wang，Nature Communications，2023。
- [A Limited Memory Algorithm for Bound Constrained Optimization](https://doi.org/10.1137/0916069)，Richard H. Byrd and Peihuang Lu and Jorge Nocedal and Ciyou Zhu，SIAM Journal on Scientific Computing，1995。
- [optimParallel: An R Package Providing a Parallel Version of the L-BFGS-B Optimization Method](https://doi.org/10.32614/RJ-2019-030)，Florian Gerber and Reinhard Furrer，The R Journal，2019。
- [Algorithms for Efficient Reproducible Floating Point Summation](https://doi.org/10.1145/3389360)，Willow Ahrens and James Demmel and Hong Diep Nguyen，ACM Transactions on Mathematical Software，2020。
- [Numerical reproducibility for the parallel reduction on multi- and many-core architectures](https://doi.org/10.1016/j.parco.2015.09.001)，Caroline Collange and David Defour and Stef Graillat and Roman Iakymchuk，Parallel Computing，2015。
- [On the Estimation of Sparse Jacobian Matrices](https://doi.org/10.1093/imamat/13.1.117)，A. R. Curtis and M. J. D. Powell and J. K. Reid，IMA Journal of Applied Mathematics，1974。
- [Automatic Differentiation in Machine Learning: a Survey](https://jmlr.org/papers/v18/17-468.html)，Atilim Gunes Baydin and Barak A. Pearlmutter and Alexey Andreyevich Radul and Jeffrey Mark Siskind，Journal of Machine Learning Research，2018。
- [COCO: Performance Assessment](https://arxiv.org/abs/1605.03560)，Nikolaus Hansen and Anne Auger and Dimo Brockhoff and Dejan Tušar and Tea Tušar，arXiv 1605.03560，2016。
- [Impacts of floating-point non-associativity on reproducibility for HPC and deep learning applications](https://doi.org/10.1109/SCW63240.2024.00028)，Sanjif Shanmugavelu and Mathieu Taillefumier and Christopher Culver and Oscar Hernandez and Mark Coletti and Ada Sedova，Proceedings of SC 2024-W，2024。
- [Sparser, Better, Faster, Stronger: Sparsity Detection for Efficient Automatic Differentiation](https://arxiv.org/abs/2501.17737)，Adrian Hill and Guillaume Dalle，Transactions on Machine Learning Research，2025。
- [Near-Oracle Robustification of Finite-Difference Stochastic Gradient Estimators via Cheap Pilot Calibration](https://arxiv.org/abs/2607.23725)，Haidong Li and Henry Lam and Yijie Peng，arXiv 2607.23725，2026。

[五种近邻对照](B3_02_Related_Work_Comparison.csv) · [BibTeX](B3_02_References.bib)
