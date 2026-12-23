# Batch01-I08 三轴边际似然 Axis Marginal Likelihood

平移标签整词预测丢失部分正确的信息。对完整词分布按各坐标值分别边际化。

`L=CE−0.2 mean_a log Σ_{v_a=y_a}p(v)`

固定三轴词典矩阵。按轴反传，区别 W18 首边校准。风险为非平移码映射到负向桶会偏置边际。计算量主要项为 9V。

## 数据和接口

W41 训练分区的 192 个重编码组成，64 个验证组成。首个零之后至 EOS 的单步后缀标签。固定训练好的读出头，在 C2 过滤之前计算下一词分数。输入融合态 [...,512]，输出 [...,183]。仅更新本目录定义的可训练参数，骨干停止梯度。

## 运行

在批目录按 [复现说明](../Batch01_Reproduction_Commands.md) 构建输入。以 GPU 环境解释器执行 `python -B I08/test.py` 做 CPU 检查，`python -B I08/run.py cuda` 运行局部试验。真实生成另由 src/screen.py 和 src/live.py 进行，独立启用一个方法。关闭时直接调用冻结的 pool_decode.py。

交付较原六候选及 MLE 各至少 +5%，各配对不减，吞吐≥原六候选 95%，质量护栏全过。以 [锁定协议](../config/protocol.json) 为准。[实验记录](record.json)。
