# J02 合法 Logit 排序保持混合精度

**INCONCLUSIVE**。上界可行，但逐项界要额外 matmul 或离线校准。H20 静态 FP16/BF16/FP8 head 已测，动态执行、INT8 真 kernel 与真实端点未证。

- 新决策。以每个合法 logit 的绝对误差上界，第一名下界大于所有其余上界才放行，其他走高精度。
- 主要对照。FP32 FP16 BF16 FP8，INT8 operand，直接低精度 GPU GEMM。
- 实测或档案回放。真实 head 的静态 FP16 100.00%（证书 1279/1282）；BF16 100.00%（证书 1248/1282）；FP8 99.14%（证书 823/1282）；INT8 99.77%（证书 1147/1282）。
- 不确定度。CPU 数值描述；实机低精度见可用证据
- 历史重叠。P51/P52 数值修复仅针对 TOP；P290 N12 未执行预提案。
- 源码。[model_pilots.py](../src/model_pilots.py) · [triton_baseline_gpu.py](../src/triton_baseline_gpu.py)。
- 原始产物。[gpu.csv](gpu.csv) · [pilot.csv](pilot.csv)。
- 复验合同。[预注册](../manifests/prereg.md) · [文献和代码定位](../P292_literature_audit/P292_Literature_Audit.md) · [计算账本](../P313_final_report/P313_Compute_Cost_Summary.md)。

本方向未运行的 GPU、CIF 或训练指标保留为未测，实际统计单位见结果文件。
