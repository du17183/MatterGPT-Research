## Batch05-I17　缺席词证据 Bernoulli Absence Critic

领域为风险。McCallum 与 Nigam（1998）[A Comparison of Event Models for Naive Bayes Text Classification](https://cdn.aaai.org/Workshops/1998/WS-98-05/WS98-05-007.pdf)

假设　缺席事件可能提供信息。

实现　按训练类别估计平滑的出现和缺席概率，学习似然比温度与偏置。

计算　logit=log先验比+τΣlog似然比+b。

W40–42 开发原六候选，使用声明和前两边词频，预测最终原生或拓扑未过。按组成拆分，只在拟合集更新，不改变路由。

校准集平衡准确率 >60%、失败召回 ≥70%、Brier 小于拟合阳性率常数，三项缺一不干预。

与已有方案的差别　B04 收缩密度基于连续二阶统计，本项二元生成模型显式处理缺席。

风险　独立性不成立时失准。

实测　预测初筛 STOP。校准 Brier 高于常数。盲集结果仅展示。 [源码](algorithm.py) · [记录](record.json)

在新副本运行 python -B I17/test.py 或 python -B I17/run.py cuda。推理原型的实际部署入口为 src/screen.py 与 src/live.py。完整流程见批次复现说明。
