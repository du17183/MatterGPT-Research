# 原始文献与机制边界

访问日期 2026-12-03。论文的基准结果不迁移为 MatterGPT 结论。下列链接区分已检查的公共项目和未认证作者实现的证据入口。

## N11 周期图无同构增量生成

- McKay, Isomorph-Free Exhaustive Generation, Journal of Algorithms 1998。规范父映射与轨道枚举是已知原理。查阅作者实现项目 nauty/Traces，有限图枚举和冻结 LM 的序列分布是不同问题。 [原文](https://users.cecs.anu.edu.au/~bdm/papers/orderly.pdf)。[实现或审计入口](https://users.cecs.anu.edu.au/~bdm/nauty/)。

- Zoubritzky、Coudert，CrystalNets.jl: Identification of Crystal Topologies，SciPost Chemistry 2022。周期图拓扑签名已有成熟实现。其库提供带周期网络的拓扑比较，需核对基与晶胞契约才能作为本试验 E2 的等价验证器。 [原文](https://www.coudert.name/papers/10.21468_SciPostChem.1.2.005.pdf)。[作者代码](https://github.com/coudertlab/CrystalNets.jl)。

## N12 Transformer 引导约束回溯

- Régin、De Maria、Bonlarron，GenCP，CP 2024。以语言模型形成候选域，CP 传播与回溯，并在长度、关键词、禁字符文本约束上对比 Beam。这里的依赖是周期图拓扑和冻结 C2。该论文作者代码未确认。 [原文](https://drops.dagstuhl.de/entities/document/10.4230/LIPIcs.CP.2024.25)。[实现或审计入口](https://arxiv.org/abs/2407.13490)。

- Scholak、Schucher、Bahdanau，PICARD，EMNLP 2021。在 Spider/CoSQL 使用增量解析约束 SQL，前缀合法掩码本身已有先例。 [原文](https://arxiv.org/abs/2109.05093)。[实现或审计入口](https://github.com/ElementAI/picard)。

## N13 可行后继计数与概率校正

- Jerrum、Valiant、Vazirani，TCS 1986。自归约问题的均匀生成与计数联系是既有理论。审阅的原文未核实作者代码。 [原文](https://doi.org/10.1016/0304-3975(86)90174-X)。[实现或审计入口](https://www2.stat.duke.edu/~scs/Courses/Stat376/Papers/ConvergeRates/RandomizedAlgs/JerrumValiantVaziraniTCS1986.pdf)。

- Chakraborty、Meel、Vardi，ApproxMC，CP 2013。XOR 哈希的近似模型计数需要显式 SAT 或投影编码，不能直接对 Transformer 节点调用。 [原文](https://arxiv.org/abs/1306.5726)。[实现或审计入口](https://github.com/meelgroup/approxmc)。

- Bengio 等，GFlowNet Foundations，JMLR 2023。利用训练摊销复杂集合与图的奖励比例采样，已包含多前驱状态。torchgfn 是生态实现，未认证为逐实验的作者复现工件。 [原文](https://jmlr.org/papers/v24/22-0364.html)。[实现或审计入口](https://github.com/GFNOrg/torchgfn)。

## N14 学习型周期图构造顺序

- You 等，GraphRNN，ICML 2018。通过顺序分解自回归生成图并用 BFS 改善表示，图构造顺序本身已有先例。当前代理附加了 SLICES 周期标签与 C2。 [原文](https://proceedings.mlr.press/v80/you18a.html)。[实现或审计入口](https://github.com/snap-stanford/GraphRNN)。

- Régin 等，GenCP，CP 2024。约束搜索中的候选排序有实证先例，代码状态见 N12。 [原文](https://arxiv.org/abs/2407.13490)。[实现或审计入口](https://drops.dagstuhl.de/entities/document/10.4230/LIPIcs.CP.2024.25)。

## N15 周期图文法自动归纳

- Aguiñaga、Palacios、Chiang、Weninger，Hyperedge Replacement Graph Grammars，CIKM 2016。从 clique tree 抽取超边替换文法，在现实网络上验证结构统计。周期 chart 下的整数绕行和类型接口是本试点增量。作者代码地址尚未验证。 [原文](https://arxiv.org/abs/1608.03192)。[实现或审计入口](https://doi.org/10.1145/2983323.2983826)。

- Xiao 等，SLICES，Nature Communications 2023。已有周期商图与周期边文字表示，原论文评估四万多晶体重建。此次使用冻结 v4.0.2，不沿用其 v1.4 的数字。 [原文](https://www.nature.com/articles/s41467-023-42870-7)。[实现或审计入口](https://github.com/xiaohang007/SLICES)。

## N16 周期图小接口分解

- Karypis、Kumar，METIS multilevel k-way partitioning，JPDC 1998。通用图分割以缩并和细化减小切边，目标与生成时保留周期接口结合后不同。附官方源码。 [原文](https://www.cs.albany.edu/~petko/classes/FALL14/csi660/papers/3_metis.pdf)。[实现或审计入口](https://github.com/KarypisLab/METIS)。

- Gildea、Satta、Peng，Ordered Tree Decomposition for HRG Rule Extraction，Computational Linguistics 2019。分解与层次化文法已有直接先例，应用为 AMR 等文本语义图。现有周期接口覆盖是增量检验。代码状态未核实。 [原文](https://aclanthology.org/J19-2005/)。[实现或审计入口](https://aclanthology.org/J19-2005/)。

## N17 Pareto 前沿约束搜索

- Mandow、Pérez-de-la-Cruz，A New Approach to Multiobjective A* Search，IJCAI 2005。多目标非支配路径与搜索剪枝已有算法。我们的 D4 固定池限制和属性护栏并非该论文设置。作者代码未核实。 [原文](https://ijcai.org/proceedings/2005/96)。[实现或审计入口](https://ijcai.org/proceedings/2011/483)。

- Scholak 等，PICARD，EMNLP 2021。受限自回归 Beam 的 SQL 先例，验证前缀解析而非合格唯一晶体。 [原文](https://arxiv.org/abs/2109.05093)。[实现或审计入口](https://github.com/ElementAI/picard)。

## N18 最小编辑周期图纠错

- Hart、Nilsson、Raphael，A Formal Basis for the Heuristic Determination of Minimum Cost Paths，1968。最优启发式搜索框架已知。当前半径 1 的启发排序未认证为一般 A* 实现。作者代码未核实。 [原文](https://doi.org/10.1109/TSSC.1968.300136)。[实现或审计入口](https://networkx.org/documentation/stable/reference/algorithms/generated/networkx.algorithms.similarity.graph_edit_distance.html)。

- Xiao 等，SLICES，Nature Communications 2023。原生周期字符串检查及后台重建公开。修复需要显式证明 E2 变化和重新计算性质。 [原文](https://www.nature.com/articles/s41467-023-42870-7)。[实现或审计入口](https://github.com/xiaohang007/SLICES)。

## N19 增量验证与 CIF 重建流水线

- Hammer、Khoo、Hicks、Foster，Adapton，PLDI 2014。用依赖图记录被需求的子计算并增量重求。保留精确身份和失效管理是已知原理。作者页面链接论文及 OCaml/Python 实现。 [原文](https://matthewhammer.org/adapton/)。[实现或审计入口](https://matthewhammer.org/adapton/)。

- Xiao 等，SLICES，Nature Communications 2023。重建原语及其源码是物理计算依赖，论文未为本实验的 P96 作性能背书。 [原文](https://www.nature.com/articles/s41467-023-42870-7)。[实现或审计入口](https://github.com/xiaohang007/SLICES)。

## N20 C2 状态感知前缀 DAG

- Kwon 等，vLLM/PagedAttention，SOSP 2023。分块 KV及跨请求共享已有强先例。 [原文](https://arxiv.org/abs/2309.06180)。[实现或审计入口](https://github.com/vllm-project/vllm)。

- Juravsky 等，Hydragen，2024 预印本。将共享前缀与私有后缀的注意力拆开，作者已演示树状共享。 [原文](https://arxiv.org/abs/2402.05099)。[实现或审计入口](https://github.com/ScalingIntelligence/hydragen)。

- Zheng 等，BatchLLM，arXiv 2024，v3 2026。离线批量模式全局分组前缀和面向吞吐的调度。未核实论文专属代码链接。 [原文](https://arxiv.org/abs/2412.03594)。[实现或审计入口](https://arxiv.org/abs/2412.03594)。

- Zheng 等，SGLang，arXiv 2023，v2 2024。RadixAttention 重用精确 token 前缀，已有多调用工作负载证据。 [原文](https://arxiv.org/abs/2312.07104)。[实现或审计入口](https://github.com/sgl-project/sglang)。
