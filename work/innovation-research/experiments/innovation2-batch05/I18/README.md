## Batch05-I18　乘积键专家检索 Product-Key Experts

领域为检索表示。He（2024）[Mixture of A Million Experts](https://arxiv.org/pdf/2407.04153)

假设　单一记忆查询容量有限。

实现　两个 12 键表联合索引 144 个单神经元专家，保留 8 个响应。

计算　sᵢⱼ=q₁kᵢ+q₂kⱼ。

W41 训练分区的 192 个拟合组成，预测首个端点之后的词及 EOS，另 64 个组成做验证。使用独立读出副本，接入冻结 Transformer 后的词分布，按原 C2 逐步采样。

验证 NLL 不高于冻结和普通 MLE，至少一套种子原生和拓扑合格不降且改变路由结果，才可晋级。开发合理唯一数须同时提高 ≥5%，并满足配对、耗时和质量护栏。

与已有方案的差别　B04 近邻读训练样本，此处学习组合键和值。小规模稠密算后门控。

风险　不能推断大规模稀疏加速。

实测　生成初筛 STOP。验证 NLL 0.42670 高于冻结 0.42278，未测 B3 产出。 [源码](algorithm.py) · [记录](record.json)

在新副本运行 python -B I18/test.py 或 python -B I18/run.py cuda。推理原型的实际部署入口为 src/screen.py 与 src/live.py。完整流程见批次复现说明。
