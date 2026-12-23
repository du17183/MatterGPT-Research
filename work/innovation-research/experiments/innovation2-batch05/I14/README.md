## Batch05-I14　最短加权码树解码 Huffman Mass Decoder

领域为搜索解码。Mikolov 等（2013）[Distributed Representations of Words and Phrases and their Compositionality](https://arxiv.org/pdf/1310.4546)

假设　稀有词缺少共享决策。

实现　仅用拟合集频率贪心合并最小两节点；修正子树概率比并沿路径还原全词表。

计算　Δz=Σ路径 log(p′分支/p分支)。

W41 训练分区的 192 个拟合组成，预测首个端点之后的词及 EOS，另 64 个组成做验证。使用独立读出副本，接入冻结 Transformer 后的词分布，按原 C2 逐步采样。

验证 NLL 不高于冻结和普通 MLE，至少一套种子原生和拓扑合格不降且改变路由结果，才可晋级。开发合理唯一数须同时提高 ≥5%，并满足配对、耗时和质量护栏。

与已有方案的差别　B02 词表树仅剪更新，本项改变分支概率并解码所有叶，仍执行原 C2 掩码。

风险　频率相近不代表结构相近。

实测　生成初筛 STOP。验证 NLL 0.42683 高于冻结 0.42278，未测 B3 产出。 [源码](algorithm.py) · [记录](record.json)

在新副本运行 python -B I14/test.py 或 python -B I14/run.py cuda。推理原型的实际部署入口为 src/screen.py 与 src/live.py。完整流程见批次复现说明。
