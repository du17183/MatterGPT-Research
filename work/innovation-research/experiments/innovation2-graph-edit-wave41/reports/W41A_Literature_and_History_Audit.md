# W41-A 文献与历史审计

检索编辑式 Transformer、图掩码、图补全、离散图生成与周期晶体表示，优先核对原出版方和项目代码。下列工作支撑算法设计，它们的指标与 W41 的冻结 B3/E3/D4 指标口径不同。

| 论文与发表状态 | 网络、训练和推理 | 对 W41 的影响 |
|---|---|---|
| Insertion Transformer，ICML 2019 | 全上下文注意力解码器预测插入位置和内容，训练可规定插入顺序，推理可并行插入。 | 采用双向上下文，限定单个已存在的周期边替换。[论文](https://proceedings.mlr.press/v97/stern19a.html) · 作者独立实现链接未核实 |
| Levenshtein Transformer，NeurIPS 2019 | 插入与删除两个互补操作互供训练监督，推理迭代编辑序列。 | 保留编辑与从头生成的系统对照，首版无插删或迭代。[论文](https://proceedings.neurips.cc/paper_files/paper/2019/file/675f9820626f5bc0afb47b57890b466e-Paper.pdf) · [实现](https://github.com/facebookresearch/fairseq/blob/main/fairseq/models/nat/levenshtein_transformer.py) |
| Mask-Predict，EMNLP-IJCNLP 2019 | 条件掩码编解码器随机遮盖训练，推理反复重掩低置信位置。 | T1 完整掩掉单个边元组，报告一次预测的完整边恢复。[论文](https://aclanthology.org/D19-1633/) · [实现](https://github.com/facebookresearch/Mask-Predict) |
| Self-Refine，NeurIPS 2023 | 用同一个冻结语言模型经提示生成、给反馈与迭代改写，无额外监督训练。 | 提供先生成再编辑的对照思路，W41 监督学习离散边，无文本反馈。[论文](https://proceedings.neurips.cc/paper_files/paper/2023/hash/91edff07232fb1b55a505a9e9f6c0ff3-Abstract-Conference.html) · [实现](https://github.com/madaan/self-refine) |
| Graphormer，NeurIPS 2021 | 图 Transformer 把中心性、距离、路径边特征注入嵌入或注意力，训练预测图属性。 | 采用可见图结构输入，无使用被掩边的全图距离特征。[论文](https://proceedings.neurips.cc/paper_files/paper/2021/file/f1c1592588411002af340cbaedd6fc33-Paper.pdf) · [实现](https://github.com/microsoft/Graphormer) |
| GRAN，NeurIPS 2019 | 图递归注意网络学习分块邻接分布，推理按块扩展图。 | 保留预算对照，定长元组保留多重边，无节点扩展。[论文](https://proceedings.neurips.cc/paper/2019/hash/d0921d442ee91b896ad95059d13df618-Abstract.html) · [实现](https://github.com/lrjconan/GRAN) |
| TokenGT，NeurIPS 2022 | 将节点和边作为独立 Token，用端点标识输入标准 Transformer，训练图属性，推理读取图级输出。 | 采纳节点/边分开组织和端点标识，增加周期平移和编辑查询。[论文](https://proceedings.neurips.cc/paper_files/paper/2022/hash/5d84236751fe6d25dc06db055a3180b0-Abstract.html) · [实现](https://github.com/jw9730/tokengt) |
| Hierarchical Generation of Molecular Graphs using Structural Motifs，ICML 2020 | 图编码器和粗到细解码器学习分子模体和连接，推理逐次附着。 | 支持将多边模式作为后续假设，首版维持单边协议。[论文](https://proceedings.mlr.press/v119/jin20a.html) · [实现](https://github.com/wengong-jin/hgraph2graph) |
| MaskGAE，KDD 2023 | 掩码边/路径，以图编码器和重构解码器学习，用于链接与表征。 | 最接近的 T1 先例。W41 同时预测完整的周期平移，最终用冻结流水线评估结构交付。[原稿](https://arxiv.org/abs/2205.10053) · [实现](https://github.com/EdisonLeeeee/MaskGAE) |
| Graph2Edits，Nature Communications 2023 | 用反应物—产物差分监督消息传递网络，推理自回归地产生分子图编辑。 | 区分真实配对差分和 W41 人工扰动监督，线上真实生成图缺正确替代边标签。[论文](https://www.nature.com/articles/s41467-023-38851-5) · [实现](https://github.com/Jamson-Zhong/Graph2Edits) |
| DiGress，ICLR 2023 | 扩散类别噪声增删或修改节点与边，图 Transformer 预测去噪目标，推理走反向链。 | 采用离散扰动和恢复。首轮仅 T3 单步，无扩散时间及边类型假设。[原稿](https://arxiv.org/abs/2209.14734) · [实现](https://github.com/cvignac/DiGress) |
| Discrete Flow Matching，NeurIPS 2024 | 学习离散概率路径的后验，用调度器采样从源到目标的流。 | 用作复杂生成分布的设计对照。首轮无时间条件和流路径。[论文](https://papers.neurips.cc/paper_files/paper/2024/file/f0d629a734b56a642701bba7bc8bb3ed-Paper-Conference.pdf) · [实现](https://github.com/facebookresearch/flow_matching) |
| SGDM，ICML 2024 | 采样子图训练扩散，逆向条件生成完成网络补全、纠错和局部重生。 | 直接局部补全先例。W41 做固定节点的带平移多重边替换，单次预测后 C2 重放。公开代码未确认。[论文](https://proceedings.mlr.press/v235/trivedi24a.html) |
| DisCo，NeurIPS 2024 | 连续时间、离散图状态扩散，训练去噪，采样时可权衡质量与速度。 | 保留单步成本基线，首轮不引入连续时间采样。[论文](https://proceedings.neurips.cc/paper_files/paper/2024/hash/91813e5ddd9658b99be4c532e274b49c-Abstract-Conference.html) · [实现](https://github.com/pricexu/DisCo) |
| Graph DiT，NeurIPS 2024 | 图扩散 Transformer 学习条件分子图去噪，以多条件编码采样整图。 | 采用条件嵌入的思路。W41 使用线上形成能和晶系，带隙仅留数据收据。[论文](https://proceedings.neurips.cc/paper_files/paper/2024/hash/0f6931a9e339a012a9909306d7c758b4-Abstract-Conference.html) · [实现](https://github.com/liugangcode/Graph-DiT) |
| Block Diffusion，ICLR 2025 Oral | 块间自回归、块内扩散，训练块噪声目标，推理结合块采样和 KV 复用。 | 支持比较纯自回归与部分替代的预算。W41 不改主干或 KV，也没有块扩散。[原稿](https://arxiv.org/abs/2503.09573) · [实现](https://github.com/kuleshov-group/bd3lms) |
| LLaDA，NeurIPS 2025 | 通过不同掩码率的双向掩码扩散预训练与监督微调，推理多步解除掩码。 | 支持双向补全。W41 是约 0.5M 参数的独立单边编辑模型。[论文](https://proceedings.neurips.cc/paper_files/paper/2025/file/48b383b24230e0e6e649d9c98dae4d8c-Paper-Conference.pdf) · [实现](https://github.com/ML-GSAI/LLaDA) |
| G2PT，ICML 2025 | 节点和边序列上训练自回归图模型，可用于条件图生成。 | 图 Token 生成训练的对照。W41 保留双向可见边输入和 T1/T3，冻结自回归模型。[论文](https://proceedings.mlr.press/v267/chen25bl.html) · [实现](https://github.com/tufts-ml/G2PT) |
| CGTransformer，2026 arXiv 预印本 | ESG 以周期商图和重心嵌入引导站点排序，保留晶格及分数坐标，建模完整晶体序列。 | 近期最接近的拓扑感知晶体 Transformer。W41 从已有 SLICES 图做单边编辑，保留原站点编号，无坐标生成或重训练主干。[原稿](https://arxiv.org/abs/2611.18303) · [实现](https://github.com/Ky0Price/CGTransformer) |

实际采用 Mask-Predict 的遮盖补全、TokenGT 的边 Token/端点标识，以及 MaskGAE 的图边留出。待验证的贡献是多重周期边与冻结 C2 重放的结合，以及两次学习式图编辑能否替代两次全序列生成。上述组成机制本身已有先例。

## 历史实验边界

- W01–W40 的 94 份报告留有哈希与候选相关行索引。W30 的真实 Top-p 支持改写、W32 的已有 CDF 顺序改写，以及 W37/W40 的活跃分支四边交换都保留原判定。W41 不使用 donor 分支匹配、CDF 改写或冻结掩码改动。W40 的 A1 从 334 到 367，吞吐 +4.80%，完整 A3 从 334 到 363，吞吐 +3.45%，最终 STOP。[历史索引](../raw/history-index.json) · [W40 判定](../../innovation2-cross-wave40/reports/W40D_GO_STOP_Decision.md)
- Q01 的固定池 Oracle 只有 161→165 的剩余交付空间。Q02–Q06 因门控无独立报告。Q07 试推理期采样和生成状态干预。Q08/Q09 审计生成前输入周期图模式。Q10 研究属性条件训练。W41 的单边标签来自局部掩码训练，部署可用信息是当前已生成的剩余图。[Q09 决定](../../innovation2-q09/reports/Q09_Final_GO_STOP_Decision.md)
- P120–P124 核查周期图信息、规约、表示碰撞及多重边。P125 学习重构几何，完整多重边相对摘要的 RMS 收益仅 +0.041%，同时出现下游退化。W41 复用多重边和规约范围，预测离散边并提交冻结 B3。[P125 决定](../../../archive/project/experiments/P125_i02_multiedge_neural_learning/P125_GO_STOP_Decision.md)
- W01 已跑非学习周期位移编辑。它在六条候选都生成之后，仅对重复类内部交换两条边的平移、保留多重集。正式组六组只过 3/6，判定 STOP。W41 从四条候选补两个槽，独立模型可替换端点和位移，两条边之间不交换。[W01 正式判定](../../innovation2-cross-wave1/reports/Formal_Decision.md)
- P44 的 D3 完整事件恢复是最接近的历史训练目标，D3 相对跨度掩码改善恢复 NLL，C2 下游为 104 对原 MLE 103，最终 STOP。它把去噪用于生成主干的阶段训练。P61C 已实现冻结 MDLM 的局部条件补全和修复，同轮在预算对齐后新增结构输给独立 C2，最终 STOP。W41 保留原 MatterGPT，自监督训练独立图编辑器，推理一批一次预测后进入真实系统对照。共同教训是恢复指标与 C2 合法率不能替代三维交付。[P44 判定](../../../archive/project/experiments/P44_grammar_aware_event_denoising/reports/P44_decision.md) · [P61C 判定](../../../archive/project/experiments/P61C_structure_constrained_joint_denoising/reports/P61C_decision.md)
