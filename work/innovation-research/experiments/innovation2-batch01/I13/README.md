# Batch01-I13 读出子网分布搜索 Cross-Entropy Subnetwork Search

继续训练可能损伤某些通道。在 16 个不重叠通道组上采样保留掩码，以训练集似然扣稀疏代价作反馈。

`r=−NLL−0.005 mean(a), p←0.4p+0.6 mean(elite)`

MLE 残差组选择。优化参数动作，不操作 W31 的随机带。风险为小规模精英样本偏差。计算量主要项为 6×4 次读出评价。

## 数据和接口

W41 训练分区的 192 个重编码组成，64 个验证组成。首个零之后至 EOS 的单步后缀标签。固定训练好的读出头，在 C2 过滤之前计算下一词分数。输入融合态 [...,512]，输出 [...,183]。仅更新本目录定义的可训练参数，骨干停止梯度。

## 运行

在批目录按 [复现说明](../Batch01_Reproduction_Commands.md) 构建输入。以 GPU 环境解释器执行 `python -B I13/test.py` 做 CPU 检查，`python -B I13/run.py cuda` 运行局部试验。真实生成另由 src/screen.py 和 src/live.py 进行，独立启用一个方法。关闭时直接调用冻结的 pool_decode.py。

交付较原六候选及 MLE 各至少 +5%，各配对不减，吞吐≥原六候选 95%，质量护栏全过。以 [锁定协议](../config/protocol.json) 为准。[实验记录](record.json)。
