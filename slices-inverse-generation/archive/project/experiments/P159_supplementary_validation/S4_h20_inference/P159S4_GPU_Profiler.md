# 模型性能剖析

隔离算子时间线 [E2_inference_trace](E2_inference_trace.json), [E1C_inference_trace](E1C_inference_trace.json), [BWC_inference_trace](BWC_inference_trace.json)。主循环与单独采样的 CUDA 事件日志见 [Substage_CUDA_Diagnostic.csv](Substage_CUDA_Diagnostic.csv)。C2 可达支持与抽样是 CPU 路径。GPU/CPU 活动可能交叠，不能相加换算端到端耗时。
