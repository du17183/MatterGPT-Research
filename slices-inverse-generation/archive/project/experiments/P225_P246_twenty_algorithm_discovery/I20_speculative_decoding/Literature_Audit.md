# I20 原论文与代码

- [Leviathan 等：Speculative Decoding](https://arxiv.org/abs/2211.17192)。接受/拒绝与修正分布保持目标序列分布。 代码 未核实。 访问日期 2026-12-06。
- [Chen 等：Speculative Sampling](https://arxiv.org/abs/2302.01318)。并行验证草稿，概率修正后近似数值误差之外保持分布。 代码 未核实。 访问日期 2026-12-06。
- [SGLang](https://arxiv.org/abs/2312.07104)。结构化解码与高效共享缓存，用于公平系统比较。 作者代码入口 https://github.com/sgl-project/sglang 已核查。 访问日期 2026-12-06。

P33 已通过精确性但端到端低于同引擎，P107 的 B2 为生产推理基线。局部合法集和精确接受非原创。

历史裁决。**算法精确性 PASS。推理工程 CONDITIONAL GO。论文独立核心算法 STOP。** 〔@PROJECT_ROOT@/experiments/P33_exact_speculative_decoding/reports/P33_decision.md:3〕

有界查新用于确认直接近邻。不能据此声称领域首次。
