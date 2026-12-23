# P401 B 源码审计

锁定 P96、SLICES v4.0.2、D01、SciPy 私有差分与 L-BFGS-B 驱动。逐件 SHA 见 [源码锁](../manifests/source_lock.csv)。P400 的 30 个持出组成与 P370 的 64 个结构留作历史证据。本轮使用 P116 历史 C2 请求中的新组成，24 开发、58 确认。见 [抽样锁](../manifests/inputs.sha256)。

- [冻结 Stage 2 目标](../../P396_P400_final_second_contribution_validation/manifests/original_sources/core.py#L1545) 与第 1879 行的求解参数分别核查。每个 Stage 2 标量目标点消耗一份本节定义的预算。GFN-FF 参数准备、NequIP、CIF 写出各属于其他 P96 项。
- D01 复用树的根路径前缀。路径符号、加减顺序和树边选择沿用 [OrderedTree](../../P396_P400_final_second_contribution_validation/manifests/original_sources/algebra.py#L67)。各臂共享。
- [P352 batched objective](../../P396_P400_final_second_contribution_validation/manifests/original_sources/derivatives.py#L114) 批量组装几何张量，[C 内核](../../P396_P400_final_second_contribution_validation/manifests/original_sources/batch_reduce.c) 按冻结槽序计算并累加。编译禁 fast-math、内建 pow 重写与 FMA 合并。
- SciPy 在 NEW_X 后先检查 maxiter，再检查 nfev 是否严格大于 maxfun。联合回调的外层次数与内部物理预算分别统计。见 [SciPy 驱动](../../P396_P400_final_second_contribution_validation/manifests/original_sources/_lbfgsb_py.py#L433)。
