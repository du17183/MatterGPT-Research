"""Direction-specific rationale and checked first-party references for the archive."""
CARDS = {
5: (
"局部—全局层次 Transformer",
"第一层读局部周期配位并让晶胞 token 汇聚节点。第二层将全局晶胞表示回传，保留节点近邻和角度摘要。普通密集、仅局部、仅星型全局和混合使用完全一致的权重维度，普通臂同时承担等参数控制。",
"对比 I04 的仅硬拓扑域，这一臂含双向的晶胞中介；仍接近现有晶胞周期编码和局部/全局图注意力，不单独主张原创。",
[("Matformer", "https://proceedings.neurips.cc/paper_files/paper/2022/hash/6145c70a4a4bf353a31ac5496a72a72d-Abstract-Conference.html"),
 ("ComFormer", "https://proceedings.iclr.cc/paper_files/paper/2024/file/0ab51646ca369140c3c3ece011b66587-Paper-Conference.pdf")]),
6: (
"标量与等变向量双流",
"径向/角度给标量注意力与元素通道。以不变系数加权 Cartesian 周期方向，再乘 H⁻¹ 转回分数坐标。晶胞在正定度量图表更新并跟随输入旋转。等变 GNN 控制使用邻接内的标量边聚合和相同的向量更新。",
"先例已覆盖等变标量权重、向量相对坐标和周期 Transformer；P125 的数据规约仍用来避免错误镜像，数值测试只支持置换、平移、旋转、节点整数切换及反边，不证明任意晶胞基变换等变。",
[("EGNN", "https://arxiv.org/abs/2102.09844"), ("Equiformer", "https://openreview.net/references/pdf?id=SoDcW0WCRd"),
 ("ComFormer", "https://proceedings.iclr.cc/paper_files/paper/2024/file/0ab51646ca369140c3c3ece011b66587-Paper-Conference.pdf")]),
7: (
"周期迭代精化 Transformer",
"迭代重建边向量和晶胞度量，递推 F←F+ΔF、C←C+ΔC。两步或四步共享、独立两步、等两步深度的单步、逐步监督与每步超额误差惩罚均纳入。逐步评审严格匹配、原本正确区域和实际算术。推理无真值反馈。",
"AlphaFold 已有 recycling 和中间监督。增量假设须来自周期几何更新及同算术实际收益。整段迭代和第一次更新分别保留，后者的追加独立协议不翻转原始主比较。",
[("AlphaFold", "https://doi.org/10.1038/s41586-021-03819-2"), ("DeepRelax", "https://www.nature.com/articles/s41467-024-52378-3")]),
8: (
"掩码几何预训练",
"数目匹配的随机/拓扑邻域遮蔽。仅由可见节点确定坐标原点，隐藏坐标的所有入射/出射几何清零。联合臂预测这些边以及缺失 log-Cholesky 分量，边向量仅按已遮蔽替代晶胞构造。比较无预训练、等额额外监督、两类 Mask、联合 Mask；下游配对比例 10/25/50/100%。",
"已有图掩码和结构引导掩码，容易将额外数据收益误归因给拓扑。与 P104 的序列视图学习任务和特征不同，本文需要在周期图、晶胞图表和较低监督量上发现独立几何改善。",
[("GraphMAE", "https://arxiv.org/abs/2205.10803"),("Where to Mask", "https://ijcai.org/proceedings/2024/241"),
 ("GraphMVP", "https://arxiv.org/abs/2110.07728")]),
9: (
"多任务周期几何关系",
"共同坐标/度量残差，加真实规约下边长、同源角和向量。角损失只加入原始有向列表中共享端点的相邻记录。先训练固定权重，并用 24 个锁定训练批的余弦冲突和梯度范数调入条件性自适应臂，另测 .02/.04/.08 权重。",
"DeepRelax 已联合距离、位移、晶胞。P6 本身也优化键/角，具体差别为仅在训练添加辅助监督且几何测试沿主口径。缺少可靠梯度冲突时不启动自适应。",
[("DeepRelax", "https://www.nature.com/articles/s41467-024-52378-3"),
 ("Kendall 等多任务加权", "https://openaccess.thecvf.com/content_cvpr_2018/html/Kendall_Multi-Task_Learning_Using_CVPR_2018_paper.html")]),
10: (
"量化几何 Token",
"训练折分别建坐标和晶胞的 128 档码本。比较均匀/随机网格、VQ 自编码解码字典、局部残差 K-means 以及 16×8 的逐层残差码本。校准真值仅用于 Oracle 精度上限，后续预测只读原生输入，量化头与连续回归主干分离。",
"离散码本是标准 VQ 方法。Oracle 假设已见真值，只判断离散瓶颈可否保留足够精度，不能作为下游预测收益。几何先验和等算术对照仍必要。",
[("VQ-VAE", "https://proceedings.neurips.cc/paper/2017/hash/7a98af17e63a0ac09ce2e96d03992fbc-Abstract.html")]),
11: (
"不确定性感知残差",
"共享主干预测坐标、晶胞和不确定性。对比 MSE、带异方差 Gaussian NLL、环面边缘 von Mises 辅助及两种已有模型的集成。报告风险覆盖和回到零残差策略的 RMS，覆盖网格是描述性，不从发现集拟合部署阈值。",
"DeepRelax 已有周期弛豫置信度，Kendall–Gal 有异方差损失。P121 的路由不能直接搬用。相对简单机制只有在实际回退路径提高重建质量或省时后才可能贡献。",
[("DeepRelax", "https://www.nature.com/articles/s41467-024-52378-3"),("Kendall–Gal", "https://proceedings.neurips.cc/paper_files/paper/2017/file/2650d6089a6d640c5e85b2b88265dc2b-Paper.pdf")]),
12: (
"拓扑—几何循环一致性",
"用所有带整数偏移的边长和向量构造可微循环代理，再加入非边距离残差和近碰撞惩罚。推理后使用 EconNN 独立重新建图和 E2 验证；连续代理损失不等于离散 EconNN。保留全部判断所需结构几何护栏。",
"P120 已知保持拓扑仍可使最近距离变差。SLICES 原生已有明确的图—几何映射。此方向的差别为对神经重建附加边和非边梯度并查最终独立归约。",
[("SLICES", "https://www.nature.com/articles/s41467-023-42870-7"),("Matformer", "https://proceedings.neurips.cc/paper_files/paper/2022/hash/6145c70a4a4bf353a31ac5496a72a72d-Abstract-Conference.html")]),
13: (
"对称商空间目标",
"训练、校准检验同元素置换、同一固定晶胞基下周期边 bundle 的整数切换和原点平移。运行有限个精确图见证，以更贴近输入的对齐版本做理论机会测算，达不到预定覆盖不训练。评估口径固定。跨 GL(3,Z) 扩展以外的全轨道没有枚举。",
"P124 已经纠正原始规约。PIT 展示最小化匹配损失的已有框架。方法必须利用仍有实际误配的标签而不是用改变评价口径制造收益。",
[("PIT", "https://arxiv.org/abs/1607.00325"),("SLICES", "https://www.nature.com/articles/s41467-023-42870-7")]),
14: (
"独立边头的周期闭合监督",
"先核实同一 F/H 导出的 C[(DF+T)H]=(CT)H 恒等式。对独立反对称逐边头才加入最多四个固定基环的非恒等一致性损失，比较仅主目标、边头、边头加闭环。恢复原生镜像数量。",
"I03 把循环投影当输入，本方法在预测边头监督。CycleNet 已处理图环结构，恒等的周期闭合放在几何头不提供额外监督。",
[("CycleNet", "https://proceedings.mlr.press/v231/yan24b.html"),("SLICES", "https://www.nature.com/articles/s41467-023-42870-7")]),
15: (
"力、能量和应力条件修正",
"缓存筛查之后按新成对面板在原生 F0/H0 调固定 NequIP CPU 单点。无势、力+能量、再加应力共享参数维度，对比同一次势调用的固定力步。能量归一按原子，ASE 应力以六分量 eV/Å³ 口径。比较真实参考结构的几何。",
"NequIP 提供预测值，P124 已用同势做汇总单点。这里是作为输入条件与普通单步优化比较。没有独立物理势或 DFT 时仅能写几何结果。",
[("NequIP", "https://www.nature.com/articles/s41467-022-29939-5"),("DeepRelax", "https://www.nature.com/articles/s41467-024-52378-3")]),
16: (
"局部选择性几何修复",
"量化误差头 10/25% 与邻接成团。原生零残差、固定全局残差和真标签 Oracle 共同界定门控空间。如果候选残差的 25% Oracle 本身不达门槛则不训练。过门后比较固定数量随机、可学习稀疏门控和 Oracle。随机时使用节点冻结伪随机排序。",
"PointRend 中已有选择性细化思想。这里要解决“原生几何正确部分被统一残差破坏”，需要独立论证误差可预测且系统质量有增益。",
[("PointRend", "https://openaccess.thecvf.com/content_CVPR_2020/html/Kirillov_PointRend_Image_Segmentation_As_Rendering_CVPR_2020_paper.html"),
 ("DeepRelax", "https://www.nature.com/articles/s41467-024-52378-3")]),
17: (
"Conformal 几何验证",
"只有稳定的快速几何候选和实际节省路线才校准风险和覆盖。P121 的 P120后续研究中最佳可执行节省为 0%。若快速候选不存在，保留校准设计和 NOT_RUN 哨兵，不伪造风险覆盖率。",
"Conformal 保证依赖交换性和所选风险；边际风险不等同于逐个晶体的保证。论文位置最多为已有校准框架的部署。",
[("Conformal 导论", "https://arxiv.org/abs/2107.07511"),("Conformal Risk Control", "https://arxiv.org/abs/2208.02814")]),
18: (
"带单调保护的学习优化器",
"逐变量学习归一化梯度步长，通过实际原生 Stage 2 目标的下降接受，失败时同预算内缩步回退。控制含原生有限差分、P6 解析 L-BFGS-B、固定投影梯度和无保护学习更新。",
"学习优化器和回退线搜索已有充足先例。原生 Stage 2 使用 GFN-FF 构建目标且实际目标是几何代理，函数值下降不等同于材料势能下降。计的是目标调用与实际端到端时间，物理势调用为零。",
[("Learning to Learn", "https://proceedings.neurips.cc/paper/2016/hash/fb87582825f9d28a8d42c5e5e8b23d-Abstract.html"),
 ("SLICES", "https://www.nature.com/articles/s41467-023-42870-7")]),
19: (
"可微展开原生几何优化",
"同原生目标及盒约束参数，检验解析梯度、自动微分和中心差分 HVP。在满足前置正确性后比较学习初值、初值+三固定步，以及以三步展开做端到端反传。局部隐式梯度需同目标驻点、分支和正定条件。",
"OptNet 针对内嵌优化层并使用隐式微分。P6 已有分段解析梯度；本方向只能主张新增初值优化监督实益，不能把分支固定点的平滑条件外推到全原生算法。",
[("OptNet", "https://proceedings.mlr.press/v70/amos17a.html"),
 ("SLICES", "https://www.nature.com/articles/s41467-023-42870-7")]),
20: (
"周期刚性约简",
"核查原生已经去除原点并按晶胞索引组限制自由度。在当前优化目标的三处确定性扰动构造精确残差 Jacobian，检测共连续零空间并用有限扰动保真。先排除只有局部平坦或表示等价的情况。",
"Borcea–Streinu 已研究周期框架刚性。P6 用原生 cocycle 表示已固定规约。只有进一步可安全去维且实际时间收益成立，才谈可归因的新算法。",
[("Minimally rigid periodic graphs", "https://doi.org/10.1112/blms/bdr044"),("SLICES", "https://www.nature.com/articles/s41467-023-42870-7")]),
}
