# 性质引导 SMC原始文献

核查时间 2026-12-02（中国标准时间）。作者实现页面与无法核实的代码单独标注。

- **FUDGE: Controlled Text Generation With Future Discriminators**，Kevin Yang, Dan Klein，2021，NAACL，arXiv:2104.05218。以未来属性判别器调整文本 next-token 概率。FUDGE 已有前缀价值机制，改变输入为周期图不足以证明新搜索。 [论文](https://arxiv.org/abs/2104.05218) · [代码](https://github.com/yangkevin2/naacl-2021-fudge-controlled-generation)
- **Probabilistic Inference in Language Models via Twisted Sequential Monte Carlo**，Stephen Zhao, Rob Brekelmans, Alireza Makhzani, Roger Grosse，2024，ICML，arXiv:2404.17546。训练 twist 并以粒子方法估计奖励修正分布。若做启发式复采样须分开，不声称严格无偏。 [论文](https://arxiv.org/abs/2404.17546) · [代码](https://github.com/Silent-Zebra/twisted-smc-lm)
