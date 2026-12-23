# 原创性与先例

来源访问 2026-12-03。

| 直接来源 | 机制 | 对本项目的约束 |
|---|---|---|
| Austin 等，NeurIPS 2021，[D3PM](https://papers.nips.cc/paper/2021/hash/958c530554f78bcd8e97125b70e6973d-Abstract.html) | 离散状态转移、absorbing MASK、去噪建模 | MASK 扩散与跳步概率本身已有依据 |
| Vignac 等，[DiGress 论文](https://arxiv.org/abs/2209.14734)和[作者代码](https://github.com/cvignac/DiGress/blob/main/src/diffusion_model_discrete.py) | 无边属于端点对的离散边类别，图去噪 Transformer | 多周期像的独立边需改变表示。图扩散本身已有直接先例 |
| [WyckoffDiff](https://arxiv.org/abs/2502.06485) | 晶体离散扩散，建模 Wyckoff 位置的占据 | 晶体离散扩散有直接先例。其状态与周期多重边和整数顶点 switching 有区别 |
| Madeira 等，[ConStruct](https://arxiv.org/abs/2406.17341) | 利用边删除遗传性做吸收边扩散和去噪投影 | 在反向途中硬约束的高层设计有直接先例 |
| Zhang 等，[NSPSG 论文](https://proceedings.mlr.press/v306/zhang26fh.html)及[项目](https://github.com/zhangxuesong2000/Neuro-Symbolic-Projected-Sampling-for-Graphs) | 离散投影扩散，结合神经提议和符号约束 | 反向检查与 SMT 对照的广义框架已有直接先例 |
| Zoubritzky 与 Coudert，[CrystalNets](https://doi.org/10.21468/SciPostChem.1.2.005)，[作者代码](https://github.com/coudertlab/CrystalNets.jl) | 周期图规范化和图等价判定 | 规范图、格基与等价类本身已有充分先例 |
| [McColm 的广义电压图晶体实现](https://doi.org/10.1107/S205327332300949X) | 从晶体基本域施加群或电压标号构造晶体网 | 电压图与改变基本域代表的框架已有先例 |
| Zaslavsky，[Biased Graphs I](https://people.math.binghamton.edu/zaslav/Tpapers/bg1.jctb1989.pdf) | Gain graph、反向标签和 switching，含树边归中性元 | 树选规和不变量本身已有直接理论先例 |
| de Haan 等，[Gauge Equivariant Mesh CNNs](https://arxiv.org/abs/2003.05425) | 网格顶点局部标架和消息平行搬运 | 本文固定整数晶格基中的 Z³ 顶点位移与该神经等变性是不同对象 |
| Planken 等，[Incrementally Solving STNs](https://cdn.aaai.org/ojs/13417/13417-40-16935-1-2-20201228.pdf) | 差分约束边收紧、增量最短路与部分路径一致性 | Bellman–Ford、DBM 和增量负环维护都是已知算法 |
| Ramalingam 和 Reps，[增量最短路](https://research.cs.wisc.edu/wpis/abstracts/jalg96.abs.html) | 协同处理动态图上的增删与权重改变 | 本实现限制为事件追加，理论贡献限于具体周期约束系统 |

此次查阅范围内，未找到把 SLICES 有限周期增益标签、具体代表可达性和事务性周期事件可行域结合到同一生成对照的同式结果。这不是全球首创证明。历史 P60/P61-C 的 SLICES 编辑、P124 的规约变换、P179 的终端 GFS 均已覆盖相邻主题。新增机制的可写范围是有限域表示证据、同决策追加约束和实际端点消融，原创贡献资格仍须经过预先声明的生成质量门。
