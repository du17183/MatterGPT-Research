# N19 增量验证与 CIF 重建流水线

访问时间 2026-12-03。这里记录最接近的机制及代码查证边界。

- Hammer、Khoo、Hicks、Foster，Adapton，PLDI 2014。用依赖图记录被需求的子计算并增量重求。保留精确身份和失效管理是已知原理。作者页面链接论文及 OCaml/Python 实现。 [Hammer、Khoo、Hicks、Foster，Adapton，PLDI 2014](https://matthewhammer.org/adapton/)。[源码或核查入口](https://matthewhammer.org/adapton/)。

- Xiao 等，SLICES，Nature Communications 2023。重建原语及其源码是物理计算依赖，论文未为本实验的 P96 作性能背书。 [Xiao 等，SLICES，Nature Communications 2023](https://www.nature.com/articles/s41467-023-42870-7)。[源码或核查入口](https://github.com/xiaohang007/SLICES)。
