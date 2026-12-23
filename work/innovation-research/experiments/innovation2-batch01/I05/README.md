# Batch01-I05 词类共享尺度的方向适配 Type-Tied Directional Readout

小样本 MLE 的方向和幅值可能一起漂移。冻结原权重，用类别共享的四个增益，独立低秩方向修正。

`W′ᵢ=exp(g_class)‖Wᵢ‖ normalize(Wᵢ+uᵢV)`

秩 8 和 4 个尺度。区别逐向量 DoRA，按 SLICES 词类共享范数增量，不用 Q08 图模式。风险为增益共享可能限制端点细调。计算量主要项为 8VD 可离线折叠，本轮在线。

## 数据和接口

W41 训练分区的 192 个重编码组成，64 个验证组成。首个零之后至 EOS 的单步后缀标签。固定训练好的读出头，在 C2 过滤之前计算下一词分数。输入融合态 [...,512]，输出 [...,183]。仅更新本目录定义的可训练参数，骨干停止梯度。

## 运行

在批目录按 [复现说明](../Batch01_Reproduction_Commands.md) 构建输入。以 GPU 环境解释器执行 `python -B I05/test.py` 做 CPU 检查，`python -B I05/run.py cuda` 运行局部试验。真实生成另由 src/screen.py 和 src/live.py 进行，独立启用一个方法。关闭时直接调用冻结的 pool_decode.py。

交付较原六候选及 MLE 各至少 +5%，各配对不减，吞吐≥原六候选 95%，质量护栏全过。以 [锁定协议](../config/protocol.json) 为准。[实验记录](record.json)。
