# 层次周期事件 Tokenizer实现

一份事件单位 (u,v,translation) 共享主干状态，局部条件头按 p(u|h)p(v|u,h)p(t|u,v,h) 预测。字元级原始与 384 词 BPE 共享 4×192 小模型、等样本曝光和同采样温度。BPE 词边界需递归展开完整 C2 状态。

[新实验源码](../src/) · [实际模型与依赖锁](../manifests/frozen_dependencies.json)
