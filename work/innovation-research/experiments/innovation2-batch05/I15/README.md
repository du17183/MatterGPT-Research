## Batch05-I15　多实例前缀危险率 Noisy-OR Prefix Risk

领域为风险。Wang 等（2018）[Comparing the Max and Noisy-Or Pooling Functions in Multiple Instance Learning for Weakly Supervised Sequence Learning Tasks](https://arxiv.org/pdf/1804.01146)

假设　能否聚合罕见失效迹象。

实现　将出现词视为危险事件，学习并联失败概率。

计算　P=1−exp(−Σsoftplus(hᵢ))。

W40–42 开发原六候选，使用声明和前两边词频，预测最终原生或拓扑未过。按组成拆分，只在拟合集更新，不改变路由。

校准集平衡准确率 >60%、失败召回 ≥70%、Brier 小于拟合阳性率常数，三项缺一不干预。

与已有方案的差别　无需后缀，与 B02 证据头不同，直接组合生存概率。

风险　词相关会重复计数。

实测　预测初筛 STOP。校准 Brier 高于常数。盲集结果仅展示。 [源码](algorithm.py) · [记录](record.json)

在新副本运行 python -B I15/test.py 或 python -B I15/run.py cuda。推理原型的实际部署入口为 src/screen.py 与 src/live.py。完整流程见批次复现说明。
