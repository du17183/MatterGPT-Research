# N11 周期图无同构增量生成

访问时间 2026-12-03。这里记录最接近的机制及代码查证边界。

- McKay, Isomorph-Free Exhaustive Generation, Journal of Algorithms 1998。规范父映射与轨道枚举是已知原理。查阅作者实现项目 nauty/Traces，有限图枚举和冻结 LM 的序列分布是不同问题。 [McKay, Isomorph-Free Exhaustive Generation, Journal of Algorithms 1998](https://users.cecs.anu.edu.au/~bdm/papers/orderly.pdf)。[源码或核查入口](https://users.cecs.anu.edu.au/~bdm/nauty/)。

- Zoubritzky、Coudert，CrystalNets.jl: Identification of Crystal Topologies，SciPost Chemistry 2022。周期图拓扑签名已有成熟实现。其库提供带周期网络的拓扑比较，需核对基与晶胞契约才能作为本试验 E2 的等价验证器。 [Zoubritzky、Coudert，CrystalNets.jl: Identification of Crystal Topologies，SciPost Chemistry 2022](https://www.coudert.name/papers/10.21468_SciPostChem.1.2.005.pdf)。[作者代码](https://github.com/coudertlab/CrystalNets.jl)。
