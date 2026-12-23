# Batch01-I20 冗余奇偶码词典 Parity-Coded Vocabulary

整词分类器缺少冗余监督。Gray 编号及 31 个校验位投票，位预测与词预测联合拟合。

`z=Wh+0.1 tanh(Ah)Cᵀ/√41, L=CE+0.2 BCE`

41 位并联读出。预测冗余码，保持原 SLICES 分词及 C2。风险为词编号的邻域可能无意义。计算量主要项为 41(D+V)。

## 数据和接口

W41 训练分区的 192 个重编码组成，64 个验证组成。首个零之后至 EOS 的单步后缀标签。固定训练好的读出头，在 C2 过滤之前计算下一词分数。输入融合态 [...,512]，输出 [...,183]。仅更新本目录定义的可训练参数，骨干停止梯度。

## 运行

在批目录按 [复现说明](../Batch01_Reproduction_Commands.md) 构建输入。以 GPU 环境解释器执行 `python -B I20/test.py` 做 CPU 检查，`python -B I20/run.py cuda` 运行局部试验。真实生成另由 src/screen.py 和 src/live.py 进行，独立启用一个方法。关闭时直接调用冻结的 pool_decode.py。

交付较原六候选及 MLE 各至少 +5%，各配对不减，吞吐≥原六候选 95%，质量护栏全过。以 [锁定协议](../config/protocol.json) 为准。[实验记录](record.json)。
