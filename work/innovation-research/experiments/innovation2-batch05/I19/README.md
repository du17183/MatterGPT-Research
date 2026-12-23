## Batch05-I19　三值残差编码 Ternary Residual

领域为检索表示。Ma 等（2024）[The Era of 1-bit LLMs: All Large Language Models are in 1.58 Bits](https://arxiv.org/pdf/2402.17764)

假设　小样本读出是否需要连续权重。

实现　两个投影按均值绝对值做三值投影，以直通梯度训练。

计算　Q(W)=s·clip(round(W/s),−1,1)。

W41 训练分区的 192 个拟合组成，预测首个端点之后的词及 EOS，另 64 个组成做验证。使用独立读出副本，接入冻结 Transformer 后的词分布，按原 C2 逐步采样。

验证 NLL 不高于冻结和普通 MLE，至少一套种子原生和拓扑合格不降且改变路由结果，才可晋级。开发合理唯一数须同时提高 ≥5%，并满足配对、耗时和质量护栏。

与已有方案的差别　B03 搜索量化码本，此处在训练中量化新增投影，无专用整型核。

风险　FP32 模拟不意味着加速。

实测　生成初筛 STOP。验证 NLL 0.42681 高于冻结 0.42278，未测 B3 产出。 [源码](algorithm.py) · [记录](record.json)

在新副本运行 python -B I19/test.py 或 python -B I19/run.py cuda。推理原型的实际部署入口为 src/screen.py 与 src/live.py。完整流程见批次复现说明。
