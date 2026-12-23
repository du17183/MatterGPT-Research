# J08 GPU 常驻确定性约束采样

**ENGINEERING_ONLY**。现成计数器可复用；旧 sampler、整个模型与完整 native 周期状态未统一作为独立常驻系统。

- 新决策。Philox(request_key,position) 和逆 CDF 协议，卡上计数与 CPU逐字验证。
- 主要对照。原生 CPU/GPU、已公开批不变模式。
- 实测或档案回放。CPU/GPU Philox 123 组字相同，换 batch 行顺序不改变已核对请求的随机字。
- 不确定度。固定输入一致性
- 历史重叠。P290 N02 未执行提案，P107 请求 seed。
- 源码。[new_kernels.cu](../src/new_kernels.cu) · [runtime_pilots.py](../src/runtime_pilots.py) · [gpu_pilots.py](../src/gpu_pilots.py)。
- 原始产物。[gpu.csv](gpu.csv) · [pilot.csv](pilot.csv)。
- 复验合同。[预注册](../manifests/prereg.md) · [文献和代码定位](../P292_literature_audit/P292_Literature_Audit.md) · [计算账本](../P313_final_report/P313_Compute_Cost_Summary.md)。

本方向未运行的 GPU、CIF 或训练指标保留为未测，实际统计单位见结果文件。
