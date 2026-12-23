# P444 环境与 FP64 合同

原项目的解释器是 Python 3.10.12。冻结版本包括 NumPy 2.2.6、SciPy 1.15.3、PyTorch 2.9.0+cu128、ASE 3.29.0、pymatgen 2025.6.14、NequIP 0.17.1、matscipy 1.2.0、monty 2025.3.3、networkx 3.4.2 和 einops 0.8.2，来源为 P407 环境报告及实际环境的发行包元数据。P406 的 software_runtime、physical_runtime 与已封存配置记录原 CPU 体系结构、L-BFGS-B、BLAS 路径与线程限制。

本轮用官方 PyPI 和 PyTorch CPU wheel 在独立目录安装 Python 包。Torch 2.9.0+cpu 已加载真实检查点。已撤销 matscipy 1.1.1 引起的 NumPy 1.26.4 降级，恢复原 matscipy 1.2.0 和 NumPy 2.2.6。精确 CPU 包版本由隔离环境实际导出至 work/rebuild-cpu.lock。冻结 SLICES 4.0.2 的官方提交为 94ef8e079b69c37138159805e3c701b8df87a5d7，源码与 GFN-FF、Fortran、原生 BLAS/LAPACK 动态库的对应 SHA256 见 P444_Native_Library_Identity.csv。

CPU 检查使用 x86-64、GCC 11.4.0、FP64，C 归约的编译禁用 fast-math 和 FP64 FMA 收缩。单线程 OpenMP、OpenBLAS、MKL 与 Torch。使用 L-BFGS-B 的冻结有限差分调用次序，严格模式给完整 FG 预留物理次数，Hard 物理上限 15,000。CPU 测试禁用 CUDA。新 CPU 轮子与旧 cu128 链接环境存在构建差异。历史 H20 与原 CPU 的逐位及性能范围需在原环境单独复核。
