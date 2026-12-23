## Batch05-I04　收缩平衡层 Contractive Refinement

领域为混合模块。Bai 等（2019）[Deep Equilibrium Models](https://arxiv.org/pdf/1909.01377)

假设　能否反复修正读出而限制放大。

实现　对列绝对和做上界约束，共享参数展开十次。

计算　hᵢ₊₁=tanh(b+hᵢA)，∥A∥₁≤0.65。

W41 训练分区的 192 个拟合组成，预测首个端点之后的词及 EOS，另 64 个组成做验证。使用独立读出副本，接入冻结 Transformer 后的词分布，按原 C2 逐步采样。

验证 NLL 不高于冻结和普通 MLE，至少一套种子原生和拓扑合格不降且改变路由结果，才可晋级。开发合理唯一数须同时提高 ≥5%，并满足配对、耗时和质量护栏。

与已有方案的差别　不同于 B03 联想寻址。借用固定点思想，显式反传，无隐式求根。

风险　多重小算子增加时延。

实测　生成初筛 STOP。验证 NLL 0.42710 高于冻结 0.42278，未测 B3 产出。 [源码](algorithm.py) · [记录](record.json)

在新副本运行 python -B I04/test.py 或 python -B I04/run.py cuda。推理原型的实际部署入口为 src/screen.py 与 src/live.py。完整流程见批次复现说明。
