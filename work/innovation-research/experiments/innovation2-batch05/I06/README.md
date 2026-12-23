## Batch05-I06　语法角色梯度投影 Role PCGrad

领域为优化。Yu 等（2020）[Gradient Surgery for Multi-Task Learning](https://arxiv.org/pdf/2001.06782)

假设　边起点、终点、平移的更新可能抵消。

实现　在共享读出参数空间计算三类梯度，按固定环序去除负投影。

计算　gᵢ←gᵢ−min(gᵢ·gⱼ,0)gⱼ/∥gⱼ∥²。

W41 训练分区的 192 个拟合组成，预测首个端点之后的词及 EOS，另 64 个组成做验证。使用独立读出副本，接入冻结 Transformer 后的词分布，按原 C2 逐步采样。

验证 NLL 不高于冻结和普通 MLE，至少一套种子原生和拓扑合格不降且改变路由结果，才可晋级。开发合理唯一数须同时提高 ≥5%，并满足配对、耗时和质量护栏。

与已有方案的差别　B04 是词类概率矩，这里直接改变反传方向，含终止位所属相位。

风险　冲突可能本来就有用。

实测　生成初筛 STOP。验证 NLL 0.42656 高于冻结 0.42278，未测 B3 产出。 [源码](algorithm.py) · [记录](record.json)

在新副本运行 python -B I06/test.py 或 python -B I06/run.py cuda。推理原型的实际部署入口为 src/screen.py 与 src/live.py。完整流程见批次复现说明。
