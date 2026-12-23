# Batch02-I16 前缀证据强度预测 Evidence Prefix Critic

少量失败使分类器置信度不稳。输出 Beta 两个形状参数，以期望负对数和证据惩罚学习。

`p=α₁/(α₀+α₁)`

Beta 证据头。相对上批集成，直接预测分布浓度。风险为先验过强。计算量主要项为 2V。

## 数据和接口

W40–42 A0 六候选，读取声明及两条边，以原生解析拒绝为标签。离线验证两边前缀失败率，校准过关后才评估线上干预。输入前两边和声明特征 [B,V+3]，输出每行不合理概率。

## 运行

在批目录按 [复现说明](../Batch02_Reproduction_Commands.md) 构建输入。以 GPU 环境解释器执行 `python -B I16/test.py` 做 CPU 检查，`python -B I16/run.py cuda` 运行局部试验。真实生成另由 src/screen.py 和 src/live.py 进行，独立启用一个方法。关闭时直接调用冻结的 pool_decode.py。

校准 Brier 低于常数且均衡准确率>60% 且召回≥70%，实际干预仍须过质量门。以 [锁定协议](../config/protocol.json) 为准。[实验记录](record.json)。
