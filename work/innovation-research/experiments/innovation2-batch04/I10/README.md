# Batch04-I10 切空间对抗增强 Tangent Adversarial Training

小扰动改变读出。沿与 h 正交的交叉熵梯度归一化扰动。

`MLE+.08 CE(h+.03 norm(P⊥∇))`

读出。局部最坏方向区别混合样本。风险为多一遍计算。计算量主要项为 TDV。

## 数据和接口

W41 训练分区的 192 个重编码组成，64 个验证组成。首个零之后至 EOS 的单步后缀标签。固定训练好的读出头，在 C2 过滤之前计算下一词分数。输入融合态 [...,512]，输出 [...,183]。仅更新本目录定义的可训练参数，骨干停止梯度。

## 运行

在批目录按 [复现说明](../Batch04_Reproduction_Commands.md) 构建输入。以 GPU 环境解释器执行 `python -B I10/test.py` 做 CPU 检查，`python -B I10/run.py cuda` 运行局部试验。真实生成另由 src/screen.py 和 src/live.py 进行，独立启用一个方法。关闭时直接调用冻结的 pool_decode.py。

交付较原六候选及 MLE 各至少 +5%，各配对不减，吞吐≥原六候选 95%，质量护栏全过。以 [锁定协议](../config/protocol.json) 为准。[实验记录](record.json)。
