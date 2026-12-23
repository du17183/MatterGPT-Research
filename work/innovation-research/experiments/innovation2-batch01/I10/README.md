# Batch01-I10 同语法位置对比 Role-Matched Contrast

合法平移步骤的读出方向混淆。同一位置的两次 dropout 为正，同角色异位置为负。

`L=CE+0.12 InfoNCE(z₁,z₂,0.08)`

读出共享两视图。在活跃角色内选对比项，区别 Q09 完整图类别。风险为同值平移可能互为假负。计算量主要项为 M²V, M≤128。

## 数据和接口

W41 训练分区的 192 个重编码组成，64 个验证组成。首个零之后至 EOS 的单步后缀标签。固定训练好的读出头，在 C2 过滤之前计算下一词分数。输入融合态 [...,512]，输出 [...,183]。仅更新本目录定义的可训练参数，骨干停止梯度。

## 运行

在批目录按 [复现说明](../Batch01_Reproduction_Commands.md) 构建输入。以 GPU 环境解释器执行 `python -B I10/test.py` 做 CPU 检查，`python -B I10/run.py cuda` 运行局部试验。真实生成另由 src/screen.py 和 src/live.py 进行，独立启用一个方法。关闭时直接调用冻结的 pool_decode.py。

交付较原六候选及 MLE 各至少 +5%，各配对不减，吞吐≥原六候选 95%，质量护栏全过。以 [锁定协议](../config/protocol.json) 为准。[实验记录](record.json)。
