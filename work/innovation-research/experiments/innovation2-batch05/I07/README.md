## Batch05-I07　双扰动一致性 Dual-Pass R-Drop

领域为优化。Liang 等（2021）[R-Drop: Regularized Dropout for Neural Networks](https://arxiv.org/pdf/2106.14448)

假设　微调读出对状态缺失不稳。

实现　对同一状态独立丢弃两次，最小化对称 KL 和平均交叉熵。

计算　L=mean(CE)+0.1·symKL。

W41 训练分区的 192 个拟合组成，预测首个端点之后的词及 EOS，另 64 个组成做验证。使用独立读出副本，接入冻结 Transformer 后的词分布，按原 C2 逐步采样。

验证 NLL 不高于冻结和普通 MLE，至少一套种子原生和拓扑合格不降且改变路由结果，才可晋级。开发合理唯一数须同时提高 ≥5%，并满足配对、耗时和质量护栏。

与已有方案的差别　B01 恢复隐态，本项约束输出分布；仅训练读出。

风险　增加训练成本，分布偏平。

实测　生成初筛 STOP。验证 NLL 0.42646 高于冻结 0.42278，未测 B3 产出。 [源码](algorithm.py) · [记录](record.json)

在新副本运行 python -B I07/test.py 或 python -B I07/run.py cuda。推理原型的实际部署入口为 src/screen.py 与 src/live.py。完整流程见批次复现说明。
