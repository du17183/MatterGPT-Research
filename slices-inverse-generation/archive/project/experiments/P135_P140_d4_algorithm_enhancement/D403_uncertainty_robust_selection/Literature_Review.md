# D403 相关工作

核查日期 2026-12-02。

| 方向 | 文献 | 算法 | 对照 | 源码 |
| --- | --- | --- | --- | --- |
| D403 | Krause、McMahan、Guestrin、Gupta，*Robust Submodular Observation Selection*，JMLR 2008 9:2761–2801。[原文](https://www.jmlr.org/papers/v9/krause08b.html) | 多情景的次模观测价值，SATURATE 在给定预算下控制最坏情景。 | 这里需要校准重构、弛豫和材料性质的风险。稀疏终态数据尚不足以验证鲁棒集合优化。 | 未核查 |
| D403、D404 | Yang 等，*Scalable crystal structure relaxation using an iteration-free deep generative model with uncertainty quantification*，Nature Communications 2024。[原文 DOI](https://www.nature.com/articles/s41467-024-52378-3) | 输入周期晶体，等变模型直接预测弛豫几何并提供不确定性。目标包含几何与不确定性建模。 | 本轮想用独立弛豫结果监督同组成结构距离或失效风险，重叠在物理误差校准。 | [DeepRelax](https://github.com/Shen-Group/DeepRelax) |

[全量原创性核查](../P140_Literature_Novelty_Audit.md)
