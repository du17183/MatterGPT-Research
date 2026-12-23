# I09 Mask 分层压缩

**BUDGET_LIMITED**。压缩率已测，传输和解包延迟无实机证据。

- 机制。183 bit 支持，图像相位全域/空域编码，逐位置解码等价
- 对照。183 bool、六 uint32 Bitset
- 结果。41385 个 mask 逐位可恢复；183 B byte mask→24 B bitset；image 相位类别码 1 B。
- 不确定度。固定编码长度，不需区间
- 历史重叠。P30 cutoff；P173 mask 编译
- 文献。CFGzip；XGrammar。见 [出处](../P290_final_report/P290_Literature_Novelty_Audit.md)。
- 成本。新 GPU 前向 0，见 [CPU 阶段台账](../P290_final_report/P290_Compute_Cost_Summary.md)。
- 代码。[infra_pilots.py](../src/infra_pilots.py) · [c2_kernels.cu](../src/c2_kernels.cu)。
- 原始结果。[pilot.csv](pilot.csv)。

每个比例仅适用于上述样本和对照。未运行端点、训练或 GPU 的方向没有对应产物。
