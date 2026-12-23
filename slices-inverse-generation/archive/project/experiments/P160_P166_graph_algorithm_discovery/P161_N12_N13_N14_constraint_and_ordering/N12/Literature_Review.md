# N12 Transformer 引导约束回溯

访问时间 2026-12-03。这里记录最接近的机制及代码查证边界。

- Régin、De Maria、Bonlarron，GenCP，CP 2024。以语言模型形成候选域，CP 传播与回溯，并在长度、关键词、禁字符文本约束上对比 Beam。这里的依赖是周期图拓扑和冻结 C2。该论文作者代码未确认。 [Régin、De Maria、Bonlarron，GenCP，CP 2024](https://drops.dagstuhl.de/entities/document/10.4230/LIPIcs.CP.2024.25)。[源码或核查入口](https://arxiv.org/abs/2407.13490)。

- Scholak、Schucher、Bahdanau，PICARD，EMNLP 2021。在 Spider/CoSQL 使用增量解析约束 SQL，前缀合法掩码本身已有先例。 [Scholak、Schucher、Bahdanau，PICARD，EMNLP 2021](https://arxiv.org/abs/2109.05093)。[源码或核查入口](https://github.com/ElementAI/picard)。
