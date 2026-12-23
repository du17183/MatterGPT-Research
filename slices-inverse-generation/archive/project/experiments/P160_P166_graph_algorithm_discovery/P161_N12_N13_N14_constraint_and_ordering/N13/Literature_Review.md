# N13 可行后继计数与概率校正

访问时间 2026-12-03。这里记录最接近的机制及代码查证边界。

- Jerrum、Valiant、Vazirani，TCS 1986。自归约问题的均匀生成与计数联系是既有理论。审阅的原文未核实作者代码。 [Jerrum、Valiant、Vazirani，TCS 1986](https://doi.org/10.1016/0304-3975(86)90174-X)。[源码或核查入口](https://www2.stat.duke.edu/~scs/Courses/Stat376/Papers/ConvergeRates/RandomizedAlgs/JerrumValiantVaziraniTCS1986.pdf)。

- Chakraborty、Meel、Vardi，ApproxMC，CP 2013。XOR 哈希的近似模型计数需要显式 SAT 或投影编码，不能直接对 Transformer 节点调用。 [Chakraborty、Meel、Vardi，ApproxMC，CP 2013](https://arxiv.org/abs/1306.5726)。[源码或核查入口](https://github.com/meelgroup/approxmc)。

- Bengio 等，GFlowNet Foundations，JMLR 2023。利用训练摊销复杂集合与图的奖励比例采样，已包含多前驱状态。torchgfn 是生态实现，未认证为逐实验的作者复现工件。 [Bengio 等，GFlowNet Foundations，JMLR 2023](https://jmlr.org/papers/v24/22-0364.html)。[源码或核查入口](https://github.com/GFNOrg/torchgfn)。
