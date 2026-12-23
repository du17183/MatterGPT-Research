# Batch03-I15 前缀序列扫描风险 GRU Histogram Critic

图合法性风险可能依赖多个词的组合。循环扫描前两条边和声明的频率向量。

`σ(wᵀGRU(hist)−2)`

16 维 GRU 风险网络。预测最终拓扑准入，非 B3 或原生单标签。风险为特征次序是词典次序。计算量主要项为 16²V。

## 数据和接口

W40–42 A0 六候选，读取声明及两条边，以原生或拓扑准入拒绝为标签。离线验证两边前缀失败率，校准过关后才评估线上干预。输入前两边和声明特征 [B,V+3]，输出每行未通过准入的概率。

## 运行

在批目录按 [复现说明](../Batch03_Reproduction_Commands.md) 构建输入。以 GPU 环境解释器执行 `python -B I15/test.py` 做 CPU 检查，`python -B I15/run.py cuda` 运行局部试验。真实生成另由 src/screen.py 和 src/live.py 进行，独立启用一个方法。关闭时直接调用冻结的 pool_decode.py。

校准 Brier 低于常数且均衡准确率>60% 且召回≥70%，实际干预仍须过质量门。以 [锁定协议](../config/protocol.json) 为准。[实验记录](record.json)。
