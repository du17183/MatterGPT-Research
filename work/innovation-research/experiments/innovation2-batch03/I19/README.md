# Batch03-I19 符号哈希记忆 Hyperplane Hash Memory

隐态全距离检索开销高。七个随机超平面将训练态分到 128 个桶并检索平滑频率。

`b=sgn(Rh), z=Wh+0.25log(1+p_b)`

离散检索表。不聚类，按二进制地址固定访问。风险为哈希碰撞。计算量主要项为 7D+V。

## 数据和接口

W41 训练分区的 192 个重编码组成，64 个验证组成。首个零之后至 EOS 的单步后缀标签。固定训练好的读出头，在 C2 过滤之前计算下一词分数。输入融合态 [...,512]，输出 [...,183]。仅更新本目录定义的可训练参数，骨干停止梯度。

## 运行

在批目录按 [复现说明](../Batch03_Reproduction_Commands.md) 构建输入。以 GPU 环境解释器执行 `python -B I19/test.py` 做 CPU 检查，`python -B I19/run.py cuda` 运行局部试验。真实生成另由 src/screen.py 和 src/live.py 进行，独立启用一个方法。关闭时直接调用冻结的 pool_decode.py。

交付较原六候选及 MLE 各至少 +5%，各配对不减，吞吐≥原六候选 95%，质量护栏全过。以 [锁定协议](../config/protocol.json) 为准。[实验记录](record.json)。
