## Batch05-I16　逐词形状函数 Neural Additive Risk

领域为风险。Agarwal 等（2020）[Neural Additive Models: Interpretable Machine Learning with Neural Nets](https://arxiv.org/pdf/2004.13912)

假设　不同词频影响曲线可能非线性。

实现　逐特征用独立 6 通道非线性后减去零点，汇总为风险。

计算　logit=b+Σ(fᵢ(xᵢ)−fᵢ(0))。

W40–42 开发原六候选，使用声明和前两边词频，预测最终原生或拓扑未过。按组成拆分，只在拟合集更新，不改变路由。

校准集平衡准确率 >60%、失败召回 ≥70%、Brier 小于拟合阳性率常数，三项缺一不干预。

与已有方案的差别　B03 卷积共享权重学习邻域，本项独立单变量函数。

风险　不能表示联合结构。

实测　预测初筛 STOP。校准 Brier 高于常数。盲集结果仅展示。 [源码](algorithm.py) · [记录](record.json)

在新副本运行 python -B I16/test.py 或 python -B I16/run.py cuda。推理原型的实际部署入口为 src/screen.py 与 src/live.py。完整流程见批次复现说明。
