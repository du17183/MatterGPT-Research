# Batch16-B　已有工作、源码和重复机制

## 研究边界

C2 在生成前缀上判定合法动作。Q01 在 B3 之前选 6 条中的 3 条做重构，按真实组合结果统计结构数，历史 161 → 165。这里的输入是已有 8 个三维评价端点，求固定 3 个输出槽的结构距离，提交预算和目标均不相同。若线上只有 3 个已重构端点且要交付 3 个，只有一个三元组，本轮空间无法移植到那条链路。

## 历史源码普查

[索引](raw/source_index.csv) 对研究工作区的 archive、experiments、scripts、tests、src 做文件级散列与内容扫描，总计 51,151 个文件，其中代码及脚本 18,950 个、去重后 17,639 个。包含 P、Q、W 及 Batch01–15。按机制抽取 [行号与片段](raw/source_hits.csv)，对最接近的实现沿输入、可行域、评分、平局、输出和评价时点核查。命中包含引用、外部副本和误报，文件数不能折算成算法数。排除依赖环境、第三方仓库、临时复放副本、链接及本轮目录，详见 [检索程序](src/history.py)。这是一轮全范围源码扫描与重点复核，无法证明未归档内容或异名实现不存在。

|历史位置|实际机制及结果|去重处理|
|---|---|---|
|P28 mbr28.py、P31 [select31](raw/references/select31.py)|结构共识、相似度惩罚和局部交换。P31 从固定核计算 k 子集行列式概率，Top-10 的独立距离较 Best-of-N 高 0.00753，较贪心低 0.00402，较 k-Medoids 低 0.00243。[原判定](raw/references/P31_decision.md)|DPP 路线 STOP，旧 D 编号不能套用在 P111 上|
|P69 [rank69](raw/references/rank69.py) 与 P70–72|在共享候选上用质量与距离做 MMR，或从距离核做 DPP。C2 全局均距 0.4389、0.4448，[组成数](raw/references/P69_diversity_analysis.md) 分别 481、488。原覆盖门未过|跨组成重排序不能充当同组成固定池确认|
|P111–119|D1 随机、D2 排序、D3 MMR、D4 过滤后最远点。P111 的 Pareto 比较预算与方法层的联合命中、均距和成本。P118 有 16 次同排列消融|基线、归因和历史外部证据，均不计新机制|
|P135–P140 [static.py](raw/references/static.py)|4,160 个历史池，232,960 个三元组。B02 带锚精确 MaxMin，B03 带锚 Max-Sum，B04 质量加权核投影后 logdet，B05 设施选址，B06 固定均值与尾部误差限制。还包含去锚点和事后 E3 搜索|本轮复放 P115/P116 子集，早期统一上界和准确性证据均保留|
|D401–D405|MAD 自适应误差限额、覆盖/离群惩罚、风险校准、弛豫一致性、多视图距离。D402 的距离上升不伴随 P116 唯一率改善。D403/D404 缺全池数据|全部保持 STOP，不能再把改权重作为创新|
|D406–D410|集合网络、结构事件解码、条件反事实、集合偏好、边际信用。D406 在训练前止步，其余机制未获得完整强对照支持|[十项裁决](raw/references/P140_All_10_Directions_Results.md) 保留，不加学习模块|
|P157、P163 N17 [search_repair166](raw/references/search_repair166.py)|延迟价值搜索曾做等预算上界。N17 已穷举 56 组三元组，用 P0 总误差和距离构造前沿。其事后主目标是同时过 P0 与独立双属性的 E3 类数，逐池还保护原距离|[N17](raw/references/N17_Equal_Pool_Comparisons.csv) 的合格唯一数量 D4→前沿为 439→430、1,012→1,007，事后最优 440、1,022。保留 STOP|
|P411–415|由历史服务成本选重构子集并重放 D4。96 个开发池有 91 个事后可节约，29 个新增策略未过多样性门|[决策](raw/references/P415_GO_STOP_Decision.md) 保留，成本约束不同|
|Q01、routing-diverse-select、后续波次和 I11|Q01 A5 先按拓扑合格数、原生数、不同周期键数，再按边多重集 Jaccard 距离和选三元组。I11 改变执行与依赖，未替换 D4 决策函数|用已有三维指纹做 Max-Sum 是对照。Q01 结果不构成本轮上界|

## 原始研究和近期进展

|方向|论文中的机制|对本任务的限制|
|---|---|---|
|约束次模最大化|[Nemhauser、Wolsey、Fisher，1978](https://www.cs.cmu.edu/~aarti/Class/10704_Spring15/submod-max.pdf) 研究基数约束下非减次模函数的近似。几何簇覆盖属于这类目标|带锚点、属性与 E3 下限后不能直接套用简单贪心保证|
|Max-Sum|[Borodin 等](https://www.cs.toronto.edu/~bor/Papers/RD-TKDE.pdf) 研究度量距离和、次模质量与约束的组合|固定三槽的均距和距离和同序，56 个集合可直接精确解|
|Max-Min 与 MMR|[Ravi 等，Operations Research 1994](https://pubsonline.informs.org/doi/abs/10.1287/opre.42.2.299) 区分总分离和最小分离。[Carbonell 与 Goldstein，SIGIR 1998](https://www.cs.cmu.edu/afs/cs/Web/People/jgc/publication/MMR_DiversityBased_Reranking_SIGIR_1998.pdf) 用相关性与冗余逐项重排|质量锚点和最远点属于成熟设计。现有距离实测违反三角不等式|
|DPP|[Kulesza 与 Taskar，ICML 2011](https://icml.cc/2011/papers/611_icmlpaper.pdf) 把核行列式诱导的分布限制在固定集合大小|P31 的抽样分布与 P135 的最大 logdet 要分开。两类已有先例|
|鲁棒选择|[Krause 等，JMLR 2008](https://www.jmlr.org/papers/v9/krause08b.html) 的饱和算法考虑多评价函数的最差情形。[AISTATS 2024 的次模极小极大研究](https://proceedings.mlr.press/v238/raed-mualem24a.html) 讨论集合决策之间的对抗性|需可信场景或明确扰动集合，单份代理分数未提供物理误差分布|
|多目标组合优化|[Papadimitriou 与 Yannakakis，FOCS 2000](https://www.cs.purdue.edu/homes/yexiang/courses/18fall-cs590/papers/papadimitriou2000.pdf) 研究近似 Pareto 曲线的可计算性|本例可直接输出完整非支配集合。前沿本身不决定部署偏好|
|不确定性感知|[BatchBALD，NeurIPS 2019](https://proceedings.neurips.cc/paper_files/paper/2019/file/95323660ed2124450caaac2c46b5ed90-Paper.pdf) 用批联合信息量处理相关预测|不同训练种子生成了不同候选，不能把它们当成同一候选的物理后验样本|
|可微子集选择|[Xie 与 Ermon，IJCAI 2019](https://ijcai.org/proceedings/2019/544) 用连续松弛获得重参数化梯度|当前无可用全池物理监督，精确枚举无须学习近似器|

2024 年的[晶体质量多样性搜索](https://pubs.rsc.org/en/content/articlehtml/2024/dd/d4dd00054d)已研究多种性质区域的晶体局部极小值，所用的是探索新结构的任务。2025 年 NeurIPS 的 [GIST](https://proceedings.neurips.cc/paper_files/paper/2025/hash/41febbd2bd4bd1f268ada869cee28e44-Abstract-Conference.html)联合研究最小分离与次模效用，[个体公平多样性最大化](https://papers.neurips.cc/paper_files/paper/2025/hash/ead8e195df586b9e7c10fcd114a6b9d1-Abstract-Conference.html)要求兼顾点的代表性。2026 年的[公平 Max-Min 局部搜索预印本](https://arxiv.org/abs/2609.36513)考虑分区约束。它们都提醒我们需要明确距离假设和可行域。不能用给晶体添加组标签来论证新颖性。

A5 的阈值计数与经典[累计偏好支配思想](https://kylewoodward.com/blog-data/pdfs/references/bogomolnaia%2Bmoulin-journal-of-economic-theory-2001A.pdf)相关。本轮专门检验按 E3 类取最佳分后再保护每个阈值是否改变选集。未发现可以据此主张原创性的证据。文献检索只支持以上机制对照，不能证明全球首创。
