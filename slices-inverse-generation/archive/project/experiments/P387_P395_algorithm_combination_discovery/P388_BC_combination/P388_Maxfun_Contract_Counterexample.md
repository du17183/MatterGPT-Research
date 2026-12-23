# B6 函数评价上限反例

**已直接核查。** 自然候选 MLE:P113-test-9301-cif_0137-7 两臂源字符串、重建 RNG、目标 SHA、求解器初值和周期图证书完全一致。D01 在 369 次迭代、累计实体目标函数求值 15022 后达到 maxfun 停止。B6 在 375 次迭代后满足相对目标缩减准则，累计求值 15318，SciPy 回执的 fg 外层调用仅 414。原样重新执行一次时，各自的终止原因和 CIF SHA 均复现。末态力最大范数分别为 0.257790 和 0.164118 eV/Å，力摘要与两份 CIF 都发生变化。

**由源码与回执确定的原因。** SciPy 在新迭代检查其 ScalarFunction 的 sf.nfev 是否超过 15000。D01 的原数值差分把每个探针计为目标调用，P370 B6 则把值与已批量求得的梯度一次返回给 SciPy，内部探针计入单独的 materialized_f_values，因此两种接口在上限附近的停止语义不同。不能宣称 B6 无条件与 D01 等价。新反例没有改写旧 64 个结构结论。后续修复应在保持 SciPy 迭代边界的同时匹配标量探针计数，并将此反例作为独立数值回归的必要案例。

- [实际反例与重复回执索引](../raw/quality_counterexample.json)
- [P370 Worker 的近似梯度切换](../../P363_P370_historical_reassessment/src/p96_worker.py:119)
- [SciPy 实际停止判断](@WORKSPACE@/alm/.venv/lib/python3.10/site-packages/scipy/optimize/_lbfgsb_py.py:453)
