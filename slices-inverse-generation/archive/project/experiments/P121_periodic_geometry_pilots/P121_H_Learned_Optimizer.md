# P121-H 学习型预条件与解析 L-BFGS-B

**STOP。** CPU 墙钟 3.449 秒，GPU 0。

## 算法与对照

在非测试组成上按原尺度拟合晶格变量和循环空间变量的两组正对角比例。两臂同原生初值、边界、解析目标和最大调用量，正对角臂改变优化坐标。随机顺序由预定交替平衡。配对报告 solver 秒、解析函数调用、原坐标 projected gradient、残差值、最短 PBC 距和 Stage 2 双向 StructureMatcher。

## 先定判据

至少 10% 配对提速，且残差、短距、原坐标投影梯度、阶段构型护栏维持。未增加 Stage 3 并不构成最终质量证明。

## 数据与结果

测试完成 33/33 对，残差或距离恶化 1，原坐标投影梯度恶化 14，双向终点匹配 32。时间中位比（小于 1 更快）为 0.96766，平均比的描述性 95% CI [0.937, 1.1864]，中位调用 {'LBFGSB': 48.0, 'LearnedDiag': 47.0}。失败运行 0，未进行 Stage 3 复核。

[逐对求解日志](data/H_optimizer.csv) · [机器记录](data/H_decision.json) · [Pilot 合同](manifests/pilot_contract.md)。

历史上下文合计 184、可用 182，33 个按组成持出。困难上下文是既有筛选结果，不能当作随机生产样本。[输入账本](data/CH_scope.csv) · [原 8 对结果](attempt_003/data/H_decision.json)。
