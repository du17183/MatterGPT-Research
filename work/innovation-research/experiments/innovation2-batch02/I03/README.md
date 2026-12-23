# Batch02-I03 保内积读出旋转 Isometric Paired Readout

直接继续训练破坏词典相对几何。三个间距的共享二维 Givens 因子作用于输出矩阵。

`W′=W R₁R₈R₆₄`

768 个角参数。相对 Batch01-I05 严格约束全部行内积，区别 BOFT 的一般块参数。风险为可表达空间不足。计算量主要项为 3VD。

## 数据和接口

W41 训练分区的 192 个重编码组成，64 个验证组成。首个零之后至 EOS 的单步后缀标签。固定训练好的读出头，在 C2 过滤之前计算下一词分数。输入融合态 [...,512]，输出 [...,183]。仅更新本目录定义的可训练参数，骨干停止梯度。

## 运行

在批目录按 [复现说明](../Batch02_Reproduction_Commands.md) 构建输入。以 GPU 环境解释器执行 `python -B I03/test.py` 做 CPU 检查，`python -B I03/run.py cuda` 运行局部试验。真实生成另由 src/screen.py 和 src/live.py 进行，独立启用一个方法。关闭时直接调用冻结的 pool_decode.py。

交付较原六候选及 MLE 各至少 +5%，各配对不减，吞吐≥原六候选 95%，质量护栏全过。以 [锁定协议](../config/protocol.json) 为准。[实验记录](record.json)。
