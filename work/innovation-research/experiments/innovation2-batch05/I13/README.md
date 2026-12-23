## Batch05-I13　潜分支最大后验分配 Latent Expert Decoder

领域为搜索解码。Yang 等（2017）[Breaking the Softmax Bottleneck: A High-Rank RNN Language Model](https://arxiv.org/pdf/1711.03953)

假设　单个输出分布难以表达竞争词。

实现　三个专家共享底座，训练内搜索目标词最优专家并加边际损失，在线精确边际化。

计算　p(t)=Σπⱼpⱼ(t)，训练用 0.8 边际与 0.2 最优联合负对数。

W41 训练分区的 192 个拟合组成，预测首个端点之后的词及 EOS，另 64 个组成做验证。使用独立读出副本，接入冻结 Transformer 后的词分布，按原 C2 逐步采样。

验证 NLL 不高于冻结和普通 MLE，至少一套种子原生和拓扑合格不降且改变路由结果，才可晋级。开发合理唯一数须同时提高 ≥5%，并满足配对、耗时和质量护栏。

与已有方案的差别　有别于手工改采样权重，无额外生成分支，加入硬分配辅助项。

风险　专家可能坍缩。

实测　生成初筛 STOP。验证 NLL 0.42749 高于冻结 0.42278，未测 B3 产出。 [源码](algorithm.py) · [记录](record.json)

在新副本运行 python -B I13/test.py 或 python -B I13/run.py cuda。推理原型的实际部署入口为 src/screen.py 与 src/live.py。完整流程见批次复现说明。
