# Batch03-I17 非对称风险预测 Asymmetric Eligibility Loss

可通过样本占多数。为正负类使用不同的难度指数。

`L=BCE × (y(1−p)^1.5+(1−y)p^2.5)`

双层软加网络。按标签非对称抑制易负例，无事后重排。风险为概率可能偏高。计算量主要项为 32V。

## 数据和接口

W40–42 A0 六候选，读取声明及两条边，以原生或拓扑准入拒绝为标签。离线验证两边前缀失败率，校准过关后才评估线上干预。输入前两边和声明特征 [B,V+3]，输出每行未通过准入的概率。

## 运行

在批目录按 [复现说明](../Batch03_Reproduction_Commands.md) 构建输入。以 GPU 环境解释器执行 `python -B I17/test.py` 做 CPU 检查，`python -B I17/run.py cuda` 运行局部试验。真实生成另由 src/screen.py 和 src/live.py 进行，独立启用一个方法。关闭时直接调用冻结的 pool_decode.py。

校准 Brier 低于常数且均衡准确率>60% 且召回≥70%，实际干预仍须过质量门。以 [锁定协议](../config/protocol.json) 为准。[实验记录](record.json)。
