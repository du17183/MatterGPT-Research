# Batch01-I07 尾部组成风险 Tail Composition Risk

短序列困难组成的贡献偏低。每批按序列平均损失选最差四分之一。

`L=0.75 CE+0.25 mean_top25%(mean_t ℓ)`

仅优化读出。按组成风险优化，不引入 Q09 图标签。风险为高难样本梯度方差。计算量主要项为 B log B。

## 数据和接口

W41 训练分区的 192 个重编码组成，64 个验证组成。首个零之后至 EOS 的单步后缀标签。固定训练好的读出头，在 C2 过滤之前计算下一词分数。输入融合态 [...,512]，输出 [...,183]。仅更新本目录定义的可训练参数，骨干停止梯度。

## 运行

在批目录按 [复现说明](../Batch01_Reproduction_Commands.md) 构建输入。以 GPU 环境解释器执行 `python -B I07/test.py` 做 CPU 检查，`python -B I07/run.py cuda` 运行局部试验。真实生成另由 src/screen.py 和 src/live.py 进行，独立启用一个方法。关闭时直接调用冻结的 pool_decode.py。

交付较原六候选及 MLE 各至少 +5%，各配对不减，吞吐≥原六候选 95%，质量护栏全过。以 [锁定协议](../config/protocol.json) 为准。[实验记录](record.json)。
