# Batch14 文献与历史机制审计

2026-12-14 · 结论限定为本次检索范围。已有工作覆盖离散插值、图级流、周期多通道表示、成组遮蔽和结构化动作。此次可检验的问题是，对同一原子对的平移集合，用可计算归一化概率的联合终点分布和共同跳时，能否改善最终交付。没有检出该具体组合的直接复刻，不能据此主张首创。

## 核心论文与实现

| 工作 | 变量、路径、训练与采样 | 对本研究的约束 |
|---|---|---|
| [Discrete Flow Matching，NeurIPS 2024](https://proceedings.neurips.cc/paper_files/paper/2024/hash/f0d629a734b56a642701bba7bc8bb3ed-Abstract-Conference.html) · [Meta 路径](https://github.com/facebookresearch/flow_matching/blob/main/flow_matching/path/mixture.py) · [求解器](https://github.com/facebookresearch/flow_matching/blob/main/flow_matching/solver/discrete_solver.py) | 离散坐标按调度在源与目标之间混合，终点分类可构造后验平均跳率，数值求解离散转移。 | 把位图视作大类别是标准框架可表达的操作。线性路径和终点交叉熵没有单独新颖性。A2 采用其基本路径，自行实现有限步核。 |
| [Variational Flow Matching for Graph Generation，NeurIPS 2024](https://proceedings.neurips.cc/paper_files/paper/2024/hash/15b780350b302a1bf9a3bd273f5c15a4-Abstract-Conference.html) · [CatFlow 方法](https://arxiv.org/html/2406.04843v2) | 用平均场近似目标条件分布，以分类交叉熵学习节点和边的类别，结合连续向量场求解。 | 图上下文可以跨边传递，平均场输出未显式给出同对平移集合的联合质量函数。可核实的作者官方实现为 UNKNOWN，未将第三方实现作为原版。 |
| [DeFoG，ICML 2025](https://proceedings.mlr.press/v267/qin25d.html) · [图模型代码](https://github.com/manuelmlmadeira/DeFoG/blob/main/src/graph_discrete_flow_model.py) | 稠密节点 X 与边 E 类别，预测干净图类别，采样阶段构造跳率矩阵，训练和采样设计可分开调整。 | 标准边类别给一个节点对一个取值。可重定义复合类别，原任务没有内置 27 位周期边组或三轴混合。 |
| [SimGFM，ICML 2026](https://proceedings.mlr.press/v306/luo26s.html) · [实现](https://github.com/LUOyk1999/SimGFM/blob/main/src/graph_discrete_flow_model.py) | 节点与边分类，围绕调度与速率矩阵简化采样。 | 步数优势取决于任务。本轮固定 32 步并另测 8、16 步，不移用其分子图成绩。 |
| [CrystalFlow，Nature Communications 2025](https://www.nature.com/articles/s41467-025-64364-4) · [实现](https://github.com/ixsluo/CrystalFlow/blob/main/diffcsp/pl_modules/flow.py) | 对晶格与分数坐标等连续自由度学习条件速度，积分生成几何。 | 周期性由几何变量承载，原子近邻不对应待预测的离散平移位图。 |
| [SPFlow，Materials Today Physics 2026](https://doi.org/10.1016/j.mtphys.2026.102063) · [实现](https://github.com/SuntaoCoder/SPFlow/blob/master/spflow/pl_modules/discrete_flow_w_site_symm.py) | 按不对称单元及位点对称性处理晶体，在生成中结合连续位置、晶格与离散变量，利用对称操作得到结构。 | 位点对称类别和边平移集合语义不同，无法把晶体几何成绩直接折算成 B3 交付。 |

进一步核对了 [SLICES 原文](https://www.nature.com/articles/s41467-023-42870-7) 的带标号商图与 [PGD-VAE](https://proceedings.neurips.cc/paper_files/paper/2022/file/e89e8f84626197942b36a82e524c2529-Paper-Conference.pdf) 的周期图生成，周期图直接建模本身已有先例。[从多面体到晶体的图论框架](https://pubs.rsc.org/en/content/articlehtml/2026/ce/d5ce01176k) 说明拓扑提出与三维实现需要分别验证。另有两篇预印本，[Trajectory Matching](https://arxiv.org/abs/2610.32602) 已研究多分量结构化动作，[Context-weighted DFM](https://arxiv.org/abs/2607.21427) 研究上下文相关的训练信号。跨边注意力、同时修改多个变量或采用联合跳跃均不足以单独构成新贡献。上述对照来自论文和可见实现阅读，未声称复现各论文的原数据成绩。

## 项目查重

`src/history.py` 从 Batch13 的文件索引和存档、创新实验目录补查 Python 源码。`data/history_index.csv` 共 23,293 份文件及摘要，`data/history_hits.csv` 为各文件每类至多四个定位片段。成组相关命中 378 份、扩散 320、Flow 67、轴向 18、离散流关键词 8。命中可重叠，含引文和通用术语。已排除第三方依赖、缓存和当前目录，不覆盖无源码的外部实验。

| 历史定位 | 核心机制及处理 |
|---|---|
| P59、P60、P102/103/105/159 | 核对几何、掩码、GraphDF 引用等上下文，未定位同一离散联合端点采样器。 |
| P174–179、P180–184、P190–194 | 周期图直接去噪、规范自由度或约束、覆盖相关实验已在项目内出现。沿用其风险结论，不再研究投影、整数格修复。 |
| P185–189 的 `src/pmd189.py`、`data189.py`、`sample189.py` | 同一对 27 通道、随机组、周期组与隐藏位 BCE 已实现。另有基数条件集合与精确动态规划代码。P189 原报告为 INCONCLUSIVE，C2_random 417/512，C3_periodic 412/512，C1 405/512，B1_historical 409/512。A1 复用最高产出随机组规则。历史 C2_random 是臂名，与冻结语法器 C2 不同。已有集合概率算法也阻止了泛称“首次联合建模”。 |
| P195–199 的 `src/conditional.py`、`generation.py`、`reports/P197_Comparison_Readout.md` | P197 任务 A 的 D2 以 D1 为底座，独立遮蔽、双属性和 CFG=2，16 步，合理唯一率 70.31%。A1g 移植遮蔽和引导机制到本轮同容量、单属性、32 步条件。原权重训练经历与任务条件不同。P200–210 等下游评测不充当本次重跑结果。 |
| Q01、Q07–09、W40–42、Batch01–13 | 已有路由、局部编辑、采样调整、表示审计和自回归网络搜索。Batch11-I17 轴向特征不定义边组转移核。Batch12 的序列边缘似然与本轮对一个位图的隐轴求和具有不同样本空间。Batch13 仅提供隔离清单。 |

历史项目路径以 `../../archive/project/experiments` 和 `..` 为根。与 P189 最接近的区别是无吸收复位路径、节点对级速率和三个轴分解共享的显式位图密度。A3m 检查保持一阶边缘与跳时后，真正使用组内依赖的增量。未另跑历史预训练权重或不同原任务，故无法判断是否超过其最优原始配置。历史 STOP、INCONCLUSIVE 和未运行状态全部保留。
