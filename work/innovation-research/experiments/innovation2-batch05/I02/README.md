## Batch05-I02　双轴读出 Axial Readout

领域为注意力。Ho 等（2019）[Axial Attention in Multidimensional Transformers](https://arxiv.org/pdf/1912.12180)

假设　一次全连接混合没有显式分区传播。

实现　将状态排为 4×4×32，沿两轴依次注意力并做残差。

计算　H₂=ColAttn(RowAttn(H))。

W41 训练分区的 192 个拟合组成，预测首个端点之后的词及 EOS，另 64 个组成做验证。使用独立读出副本，接入冻结 Transformer 后的词分布，按原 C2 逐步采样。

验证 NLL 不高于冻结和普通 MLE，至少一套种子原生和拓扑合格不降且改变路由结果，才可晋级。开发合理唯一数须同时提高 ≥5%，并满足配对、耗时和质量护栏。

与已有方案的差别　B02 Sinkhorn 使用双随机归一化，这里串联两次轴向通信。

风险　人为网格可能无物理意义。

实测　生成初筛 STOP。验证 NLL 0.42667 高于冻结 0.42278，未测 B3 产出。 [源码](algorithm.py) · [记录](record.json)

在新副本运行 python -B I02/test.py 或 python -B I02/run.py cuda。推理原型的实际部署入口为 src/screen.py 与 src/live.py。完整流程见批次复现说明。
