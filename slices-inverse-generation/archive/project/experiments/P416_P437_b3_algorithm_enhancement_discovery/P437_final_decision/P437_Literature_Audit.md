# P416 文献与实现边界

核查日期 2026-12-10。每项与历史的局部重合及可检验差异见登记表。原文提供数学或系统先例，实验观测来源于冻结 P96。

- MW · [Moré & Wild, Estimating Derivatives of Noisy Simulations](https://www.mcs.anl.gov/~wild/papers/2012/JJMSMW11.html)
- SXXN · [Shi et al., Adaptive Finite-Difference Interval Estimation](https://arxiv.org/abs/2110.06380)
- Fornberg · [Fornberg, Generation of Finite Difference Formulas on Arbitrarily Spaced Grids](https://doi.org/10.1090/S0025-5718-1988-0935077-0)
- SciPy · [SciPy derivative documentation](https://docs.scipy.org/doc/scipy/reference/generated/scipy.differentiate.derivative.html)
- BLNZ · [Byrd et al., A Limited Memory Algorithm for Bound Constrained Optimization](https://epubs.siam.org/doi/10.1137/0916069)
- DES · [Dembo et al., Inexact Newton Methods](https://doi.org/10.1137/0719025)
- ABFT · [Huang & Abraham, Algorithm-Based Fault Tolerance for Matrix Operations](https://doi.org/10.1109/TC.1984.1676475)
- ReproBLAS · [Berkeley ReproBLAS and Demmel et al. 2016](https://www2.eecs.berkeley.edu/Pubs/TechRpts/2016/EECS-2016-121.html)
- OneMKL · [Intel oneMKL numerical reproducibility](https://www.intel.com/content/www/us/en/docs/onemkl/developer-reference-dpcpp/2025-0/numerical-reproducibility.html)
- Cilk · [Blumofe & Leiserson, Scheduling Multithreaded Computations by Work Stealing](https://doi.org/10.1145/324133.324234)
- Halide · [Ragan-Kelley et al., Halide scheduling](https://people.csail.mit.edu/jrk/halide-pldi13.pdf)
- MT · [Moré & Thuente, Line Search Algorithms with Guaranteed Sufficient Decrease](https://doi.org/10.1145/192115.192132)
- XBN · [Xie et al., Analysis of BFGS with Errors](https://arxiv.org/abs/1901.09063)
- GCC · [GCC floating-point implementation](https://gcc.gnu.org/onlinedocs/gcc/Floating-point-implementation.html)
- CH · [Carson & Higham, Accelerating the Solution of Linear Systems by Iterative Refinement in Three Precisions](https://doi.org/10.1137/17M1140819)
- ST · [Squire & Trapp, Using Complex Variables to Estimate Derivatives of Real Functions](https://doi.org/10.1137/S003614459631241X)

一阶有界单边差分的 Richardson 用 p=1。自适应步长沿用噪声与截断的平衡动机，不能把 ULP 稳定性当作整条物理计算的形式化上界。原生 line search 的逐步接受规则继续保留。ReproBLAS 给出分区无关精度合同的先例，B3 的原始顺序才是逐位基线。
