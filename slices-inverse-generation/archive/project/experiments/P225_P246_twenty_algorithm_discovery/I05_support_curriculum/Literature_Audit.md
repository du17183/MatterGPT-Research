# I05 原论文与代码

- [Curriculum Learning](https://doi.org/10.1145/1553374.1553380)。从易到难课程的基础。出版社直读未核实，用下两条原文核对邻近算法。 代码 未核实。 访问日期 2026-12-06。
- [Self-Paced Learning](https://papers.nips.cc/paper/2010/hash/e57c6b956a6521b28495f2886ca0977a-Abstract.html)。选择当前可解样本并逐步调整。 代码 未核实。 访问日期 2026-12-06。
- [Competence-based Curriculum Learning for NMT](https://aclanthology.org/N19-1119/)。难度与模型能力联合定义采样课程。 代码 未核实。 访问日期 2026-12-06。

P21/P22 已测条件和 EOS 课程。二维支持不是 EOS 本身，但无曝光匹配时只改变训练经验分布。

历史裁决。1. **非零带隙的局部连续条件。** 保留原线性前缀，首先比较常数预算的 RBF 残差、非线性 MLP 和原线性。只在有标签覆盖的真值邻域和三种子上检查 NLL 与真假区分，并保留零值和远值护栏。Fourier 在当前冻结响应和未训练特征证据下不值得直接投入正式训练。区间宽度的第一项工程验证可先用形成能，保持宽度零的原接口。A 暂不进入完整模型 GPU Pilot，独立小模块结果仍缺。 〔@PROJECT_ROOT@/experiments/P21_condition_curriculum/reports/P21_decision.md:12〕

有界查新用于确认直接近邻。不能据此声称领域首次。
