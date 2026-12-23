# J15 周期图状态 JIT 特化

**STOP**。减少相位条件的候选未表现稳定增量。这里是静态模板先导，运行时 JIT 未实施；考虑编译费用仍先停止。

- 新决策。把相位写入模板，加载时按 selector 派发，探测去分支上界。
- 主要对照。手工 C++ scalar SIMD，Gram2Token 机制核查。
- 实测或档案回放。离线编译相位模板派发相对优化 scalar 0.85% [0.37%, 1.32%]。
- 不确定度。0.85% [0.37%, 1.32%] 热路径
- 历史重叠。P173 F04 编译 cutoff、P290 I14 投影。
- 源码。[c2_simd.cpp](../src/c2_simd.cpp) · [export_independent.py](../src/export_independent.py)。
- 原始产物。[pilot.csv](../P306_J14/pilot.csv)。
- 复验合同。[预注册](../manifests/prereg.md) · [文献和代码定位](../P292_literature_audit/P292_Literature_Audit.md) · [计算账本](../P313_final_report/P313_Compute_Cost_Summary.md)。

本方向未运行的 GPU、CIF 或训练指标保留为未测，实际统计单位见结果文件。
