# J06 融合式 C2 Mask–TopK–Sampling

**CONDITIONAL GO**。可保留实现。算子之外无 10% 端到端收益，融合方法已有前驱。加对等 Triton 后 CUDA 增量 14.57% [14.06%, 15.07%]。

- 新决策。在完整 Dense head 后预序对 mask、温度、TopK、TopP、inverse-CDF，p=1 无排序。
- 主要对照。同序 FP64 CDF、无排序 Torch/Triton、原生 Multinomial。
- 实测或档案回放。H20 上同序无排序 CDF 62.94→12.92 μs。原生 multinomial 105.23 μs。缓存解码+采样的最大可消除份额约 5.68%。
- 不确定度。79.88% [79.47%, 80.35%] 核耗时降幅
- 历史重叠。P290 I07 只改 head，I09 mask 传输。
- 源码。[new_kernels.cu](../src/new_kernels.cu) · [gpu_pilots.py](../src/gpu_pilots.py) · [fast_sample.cu](../src/fast_sample.cu) · [confirmation_gpu.py](../src/confirmation_gpu.py) · [triton_baseline_gpu.py](../src/triton_baseline_gpu.py)。
- 原始产物。[gpu.csv](gpu.csv) · [pilot.csv](pilot.csv) · [triton_baseline.csv](triton_baseline.csv)。
- 复验合同。[预注册](../manifests/prereg.md) · [文献和代码定位](../P292_literature_audit/P292_Literature_Audit.md) · [计算账本](../P313_final_report/P313_Compute_Cost_Summary.md)。

本方向未运行的 GPU、CIF 或训练指标保留为未测，实际统计单位见结果文件。
