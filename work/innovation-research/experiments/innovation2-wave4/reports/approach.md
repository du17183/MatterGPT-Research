# 第 153–202 项实验空间

本批评估批内协同解码。普通随机采样保持单条序列的边际分布，但同一提示下可能反复生成相同或等价的结构。对于冻结 C2 后的候选分布，对单条序列继续使用原来的概率；在同一批内部改变随机数的耦合关系。算法可以用于任何具有离散输出和状态约束的自回归解码器。

## 对照来源

- 系统分层和独立层内随机扰动来自粒子滤波的 systematic、stratified resampling。当前算法在条件概率不同而且组成员动态变化的解码过程中使用它们。公开论述还指出了系统分层对顺序的敏感性。 [Douc 等](https://arxiv.org/abs/cs/0507025) · [Gerber 等](https://arxiv.org/abs/1707.01845)
- DAST 用冻结词元嵌入的巡游顺序和整序列的算术样本点增加多样性。这里实现了同机制的词元 ID 版，并用冻结词元嵌入的最近邻和 2-opt 构造巡游。两组均沿用相同 C2、温度、Top-K/Top-P 和请求预算。 [Sato 2026](https://arxiv.org/abs/2609.33038)
- Gumbel-Top-k 和增量无放回采样保证完整字符串的无放回性质。PoolDPP 对生成池做联合子集分布建模。它们作为候选 169、170、201、202 的文献对照登记，本批强实测基线采用两个算术采样臂。 [Kool 等](https://www.jmlr.org/beta/papers/v21/19-985.html) · [Shi 等](https://proceedings.mlr.press/v119/shi20a.html) · [PoolDPP](https://arxiv.org/abs/2611.25003)
- 同分布的反变量分类采样已有直接先例；本批推导适用于两条轨迹在当前步有**不同**概率分布、但共享动作类别顺序的情形。公式的优化目标是最小化同类动作概率。 [Antithetic inverse CDF categorical sampling](https://proceedings.neurips.cc/paper/2021/file/6e16656a6ee1de7232164767ccfa7920-Paper.pdf) · [闭式公式与证明](pairwise_optimality.md)

## 冻结公共条件与统计口径

- 开发集为 8 个目标，每臂 10 次请求，共 80 次。RTX 4090 实际执行冻结权重 9303。
- 独立集根据去重组成过滤，从恢复的测试分片抽取 16 个目标，每臂 8 次，共 128 次。主要变体在生成前锁定，算术 ID 和嵌入巡游同时保留。冻结权重为 9302。
- 主指标为每个目标组内 E3 去重后的合理 CIF 数占所有已提交请求的比例。跨算法按目标和采样种子配对，以目标为 bootstrap 单位。也登记原生有效率、ALIGNN 联合代理命中和 D4 最终选择。
- 合理结构、E3 和代理命中沿用原 P96/B3 和 D4 评价入口。各算法的底层随机源 tape 可复核。耦合方法使用该 tape 派生新的联合随机变量，生成字符串通常不同。

[50 项候选](../config/153-202.tsv) · [验证台账](../config/assessment.tsv) · [独立复验设置](../config/161-confirm-protocol.json)
