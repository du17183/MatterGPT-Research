# RTX 4090 小规模真实推理

**READY。** 独立环境 `.venv-gpu` 使用 PyTorch 2.9.0+cu128 与 CUDA 12.8。RTX 4090 的真实 FP32、BF16 矩阵乘法均通过。

三个冻结检查点均严格加载并完成 C2 生成。9301 的同目标队列含 8 条，加上 9302 和 9303 的各 1 条，10/10 达到 EOS 并通过策略 4 原生解析。10 条采样合计约 2.42 秒，记录的 PyTorch CUDA 最高分配约 220.72 MiB。

CPU/GPU 对照的三条共同请求随机流哈希和 token 序列完全一致，首步 logits SHA256 均不同。本次 GPU 冒烟规模为 10 条，历史 H20 的正式全量生成队列状态为 **NOT_RUN**。

[硬件实算](evidence/gpu-runtime.json) · [10 条生成](evidence/gpu_generation.json) · [CPU/GPU 对照](evidence/cpu-gpu-comparison.json)
