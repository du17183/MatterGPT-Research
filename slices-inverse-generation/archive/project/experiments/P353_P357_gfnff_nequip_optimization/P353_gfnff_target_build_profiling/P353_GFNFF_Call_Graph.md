# 调用关系

P96.reconstruct → CpuGeometry → frozen evaluate.calculate → SLICES.to_structures → get_inner_p_target。

- get_nbf_blist → 有限 27 像 → 端点重编号 → NBF 19 槽。
- run_gfnff_helper → parse_nbf_text → 参数模式 → GFNFFTopology.from_nbf → GFNFFCalculator.from_nbf → c_gfnff_calculator_init_nbf_param → Fortran calc%init。
- topology_sizes / topology_copy → 四数组和 Python list → deallocate → 中心键及角方向连接 → Gram 目标和权重。
- SciPy L-BFGS-B 随后使用另一几何拟合标量，完成后 OAM-S 精修、写出 CIF 或失败与结构族记录。

计时保留嵌套函数和墙钟。C 观测器只转发到实际 vendor LAPACK。 [C 实现](../src/lapack_observer.c) · [完整符号](../logs/gfnff_exported_symbols.txt)
