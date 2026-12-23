# Batch02-I17 失效风险排序训练 Pairwise Failure Ranking

不平衡导致高准确率低召回。训练内正负配对，二元似然与排序损失联合优化。

`L=BCE+0.08 mean softplus(s_neg−s_pos)`

线性风险头。学习原生判退风险，不重排六候选。风险为分值未校准。计算量主要项为 正例数×负例数。

## 数据和接口

W40–42 A0 六候选，读取声明及两条边，以原生解析拒绝为标签。离线验证两边前缀失败率，校准过关后才评估线上干预。输入前两边和声明特征 [B,V+3]，输出每行不合理概率。

## 运行

在批目录按 [复现说明](../Batch02_Reproduction_Commands.md) 构建输入。以 GPU 环境解释器执行 `python -B I17/test.py` 做 CPU 检查，`python -B I17/run.py cuda` 运行局部试验。真实生成另由 src/screen.py 和 src/live.py 进行，独立启用一个方法。关闭时直接调用冻结的 pool_decode.py。

校准 Brier 低于常数且均衡准确率>60% 且召回≥70%，实际干预仍须过质量门。以 [锁定协议](../config/protocol.json) 为准。[实验记录](record.json)。
