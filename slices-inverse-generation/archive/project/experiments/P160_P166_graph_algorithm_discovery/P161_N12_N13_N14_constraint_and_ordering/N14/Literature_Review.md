# N14 学习型周期图构造顺序

访问时间 2026-12-03。这里记录最接近的机制及代码查证边界。

- You 等，GraphRNN，ICML 2018。通过顺序分解自回归生成图并用 BFS 改善表示，图构造顺序本身已有先例。当前代理附加了 SLICES 周期标签与 C2。 [You 等，GraphRNN，ICML 2018](https://proceedings.mlr.press/v80/you18a.html)。[源码或核查入口](https://github.com/snap-stanford/GraphRNN)。

- Régin 等，GenCP，CP 2024。约束搜索中的候选排序有实证先例，代码状态见 N12。 [Régin 等，GenCP，CP 2024](https://arxiv.org/abs/2407.13490)。[源码或核查入口](https://drops.dagstuhl.de/entities/document/10.4230/LIPIcs.CP.2024.25)。
