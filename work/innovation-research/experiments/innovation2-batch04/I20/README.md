# Batch04-I20 周期平移轴对词表 Axis-Pair Codebook

三轴联合偏差。每个周期词映射三个相邻轴对码。

`Wh+M27Ah`

固定码本和学习映射。轴对交互不改损失或图。风险为低阶编码不够。计算量主要项为 27(D+V)。

## 数据和接口

W41 训练分区的 192 个重编码组成，64 个验证组成。首个零之后至 EOS 的单步后缀标签。固定训练好的读出头，在 C2 过滤之前计算下一词分数。输入融合态 [...,512]，输出 [...,183]。仅更新本目录定义的可训练参数，骨干停止梯度。

## 运行

在批目录按 [复现说明](../Batch04_Reproduction_Commands.md) 构建输入。以 GPU 环境解释器执行 `python -B I20/test.py` 做 CPU 检查，`python -B I20/run.py cuda` 运行局部试验。真实生成另由 src/screen.py 和 src/live.py 进行，独立启用一个方法。关闭时直接调用冻结的 pool_decode.py。

交付较原六候选及 MLE 各至少 +5%，各配对不减，吞吐≥原六候选 95%，质量护栏全过。以 [锁定协议](../config/protocol.json) 为准。[实验记录](record.json)。
