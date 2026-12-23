# I08 GPU 约束状态转移

**BUDGET_LIMITED**。H20 状态一致性、吞吐、同步开销未测。原生终止仍外部。

- 机制。用紧凑状态和 coverage 更新零 header C2 的边事件、可复核 host parity
- 对照。冻结 CPU、普通 Dense GPU Mask、Gram2Token
- 结果。3905 真状态 host 编码检查全通过；共享 CPU/CUDA 转移离线编译了 sm_90。
- 不确定度。未报告
- 历史重叠。P173 F04；完整终态仍原生 SLICES
- 文献。Gram2Token；XGrammar。见 [出处](../P290_final_report/P290_Literature_Novelty_Audit.md)。
- 成本。新 GPU 前向 0，见 [CPU 阶段台账](../P290_final_report/P290_Compute_Cost_Summary.md)。
- 代码。[infra_pilots.py](../src/infra_pilots.py) · [c2_wire.hpp](../src/c2_wire.hpp) · [c2_kernels.cu](../src/c2_kernels.cu) · [host_probe.cpp](../src/host_probe.cpp)。
- 原始结果。[host_shadow.csv](host_shadow.csv) · [wire_fixtures.txt](wire_fixtures.txt)。

每个比例仅适用于上述样本和对照。未运行端点、训练或 GPU 的方向没有对应产物。
