## Batch05-I08　符号动量更新 Sign Momentum

领域为优化。Chen 等（2023）[Symbolic Discovery of Optimization Algorithms](https://arxiv.org/pdf/2302.06675)

假设　短程更新是否被梯度幅值支配。

实现　用独立快慢动量权重计算参数步长符号并衰减参数。

计算　Δw∝−sign(0.9m+0.1g)，m←0.99m+0.01g。

W41 训练分区的 192 个拟合组成，预测首个端点之后的词及 EOS，另 64 个组成做验证。使用独立读出副本，接入冻结 Transformer 后的词分布，按原 C2 逐步采样。

验证 NLL 不高于冻结和普通 MLE，至少一套种子原生和拓扑合格不降且改变路由结果，才可晋级。开发合理唯一数须同时提高 ≥5%，并满足配对、耗时和质量护栏。

与已有方案的差别　替代自适应二阶更新，属于优化器迁移对照，无新网络。

风险　同一学习率可能不适合符号步长。

实测　生成初筛 STOP。验证 NLL 0.43425 高于冻结 0.42278，未测 B3 产出。 [源码](algorithm.py) · [记录](record.json)

在新副本运行 python -B I08/test.py 或 python -B I08/run.py cuda。推理原型的实际部署入口为 src/screen.py 与 src/live.py。完整流程见批次复现说明。
