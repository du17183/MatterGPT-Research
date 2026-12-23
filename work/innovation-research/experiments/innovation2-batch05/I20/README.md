## Batch05-I20　词面子串共享 Subword Logit Tying

领域为检索表示。Bojanowski 等（2016）[Enriching Word Vectors with Subword Information](https://arxiv.org/pdf/1607.04606)

假设　相似端点编号与图符号能否共享数据。

实现　带边界二三元组词典，归一计数矩阵映射词表残差。

计算　z=Wh+0.04·A·Uh。

W41 训练分区的 192 个拟合组成，预测首个端点之后的词及 EOS，另 64 个组成做验证。使用独立读出副本，接入冻结 Transformer 后的词分布，按原 C2 逐步采样。

验证 NLL 不高于冻结和普通 MLE，至少一套种子原生和拓扑合格不降且改变路由结果，才可晋级。开发合理唯一数须同时提高 ≥5%，并满足配对、耗时和质量护栏。

与已有方案的差别　B04 轴对只处理平移词，本项按词面共享所有输出词，不改分词。

风险　相同字符并不保证相同语义。

实测　生成初筛 STOP。验证 NLL 0.42701 高于冻结 0.42278，未测 B3 产出。 [源码](algorithm.py) · [记录](record.json)

在新副本运行 python -B I20/test.py 或 python -B I20/run.py cuda。推理原型的实际部署入口为 src/screen.py 与 src/live.py。完整流程见批次复现说明。
