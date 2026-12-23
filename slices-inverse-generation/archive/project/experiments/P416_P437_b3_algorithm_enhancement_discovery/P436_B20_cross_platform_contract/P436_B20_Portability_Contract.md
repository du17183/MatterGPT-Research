# P436_B20 · Portable numerical contract

Fingerprint SciPy/BLAS/compiler/fenv, test environment rejection separately from observed equivalence.

环境指纹与同机实验定义本轮验证边界。拒绝策略只声明在清单外回退或停止，未测试的路径不赋予可复现保证。

冻结接口为 Preflight and verification contract。风险为 Different threads is not different hardware; same bits does not imply universal portability。历史对照 `P401_P406_ordered_fp64_algorithm_refinement/P402_batch_order_numerical_consistency;P407_P410_final_system_integration_and_thesis_freeze/P409_performance_robustness`。文献 `OneMKL,GCC,ReproBLAS` 解析见 P416 统一文献表。
