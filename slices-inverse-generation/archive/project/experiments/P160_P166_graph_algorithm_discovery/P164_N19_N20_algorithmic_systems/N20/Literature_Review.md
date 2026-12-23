# N20 C2 状态感知前缀 DAG

访问时间 2026-12-03。这里记录最接近的机制及代码查证边界。

- Kwon 等，vLLM/PagedAttention，SOSP 2023。分块 KV及跨请求共享已有强先例。 [Kwon 等，vLLM/PagedAttention，SOSP 2023](https://arxiv.org/abs/2309.06180)。[源码或核查入口](https://github.com/vllm-project/vllm)。

- Juravsky 等，Hydragen，2024 预印本。将共享前缀与私有后缀的注意力拆开，作者已演示树状共享。 [Juravsky 等，Hydragen，2024 预印本](https://arxiv.org/abs/2402.05099)。[源码或核查入口](https://github.com/ScalingIntelligence/hydragen)。

- Zheng 等，BatchLLM，arXiv 2024，v3 2026。离线批量模式全局分组前缀和面向吞吐的调度。未核实论文专属代码链接。 [Zheng 等，BatchLLM，arXiv 2024，v3 2026](https://arxiv.org/abs/2412.03594)。[源码或核查入口](https://arxiv.org/abs/2412.03594)。

- Zheng 等，SGLang，arXiv 2023，v2 2024。RadixAttention 重用精确 token 前缀，已有多调用工作负载证据。 [Zheng 等，SGLang，arXiv 2023，v2 2024](https://arxiv.org/abs/2312.07104)。[源码或核查入口](https://github.com/sgl-project/sglang)。
