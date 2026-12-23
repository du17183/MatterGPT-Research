## Batch05-I01　跨头双投影 Talking-Heads Readout

领域为注意力。Shazeer 等（2020）[Talking-Heads Attention](https://arxiv.org/pdf/2003.02436)

假设　不同头的亲和关系难以交流。

实现　将单步状态分为 8 个 64 维切片，在 4 个头的 softmax 前后混合。

计算　A=softmax((QKᵀ/√12)P)R。

W41 训练分区的 192 个拟合组成，预测首个端点之后的词及 EOS，另 64 个组成做验证。使用独立读出副本，接入冻结 Transformer 后的词分布，按原 C2 逐步采样。

验证 NLL 不高于冻结和普通 MLE，至少一套种子原生和拓扑合格不降且改变路由结果，才可晋级。开发合理唯一数须同时提高 ≥5%，并满足配对、耗时和质量护栏。

与已有方案的差别　区别于 B04 差分头，学习两个跨头投影，沿切片而非时间计算。

风险　切片不对应真实原子，未必可迁移。

实测　生成初筛 STOP。验证 NLL 0.42673 高于冻结 0.42278，未测 B3 产出。 [源码](algorithm.py) · [记录](record.json)

在新副本运行 python -B I01/test.py 或 python -B I01/run.py cuda。推理原型的实际部署入口为 src/screen.py 与 src/live.py。完整流程见批次复现说明。
