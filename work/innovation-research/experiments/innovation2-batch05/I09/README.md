## Batch05-I09　停止梯度双视图 Stop-Gradient Siamese Head

领域为自监督。Chen 与 He（2020）[Exploring Simple Siamese Representation Learning](https://arxiv.org/pdf/2011.10566)

假设　同一结构状态受通道扰动。

实现　两个遮蔽视图经共享投影和单侧预测对齐。

计算　L=CE+0.025Σ(1−cos(p₁,sg(z₂)))。

W41 训练分区的 192 个拟合组成，预测首个端点之后的词及 EOS，另 64 个组成做验证。使用独立读出副本，接入冻结 Transformer 后的词分布，按原 C2 逐步采样。

验证 NLL 不高于冻结和普通 MLE，至少一套种子原生和拓扑合格不降且改变路由结果，才可晋级。开发合理唯一数须同时提高 ≥5%，并满足配对、耗时和质量护栏。

与已有方案的差别　B01 同角色对比包含负例，本项无负例且使用停止梯度，部署移除预测器。

风险　视图过于相似，可能忽略真实结构。

实测　生成初筛 STOP。验证 NLL 0.42682 高于冻结 0.42278，未测 B3 产出。 [源码](algorithm.py) · [记录](record.json)

在新副本运行 python -B I09/test.py 或 python -B I09/run.py cuda。推理原型的实际部署入口为 src/screen.py 与 src/live.py。完整流程见批次复现说明。
