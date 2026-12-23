# Batch04-I12 因果掩码块查表 Causal Tile Bank

单步反复生成因果掩码。按缓存深度和列号预构造三角表。

`Mij=1[j≤i+1]`

SDPA 输入准备。不改语法表和嵌入。风险为访存大于算术。计算量主要项为 417² 位点。

## 数据和接口

无需训练，9301 单步模型。I11 在第三批 I11 上延迟跨进程可选导入，还须快于第三批。I12 以掩码表取行。保持 C2、随机带和三槽。I11 的完整入口为本目录 algorithm.py，前置 joint 或 lazy 参数再接原共享快版流水线参数。I12 输入提示与设备缓存。两者均须保持原始序列。

## 运行

在批目录按 [复现说明](../Batch04_Reproduction_Commands.md) 构建输入。以 GPU 环境解释器执行 `python -B I12/test.py` 做 CPU 检查，`python -B I12/run.py cuda` 运行局部试验。真实生成另由 src/screen.py 和 src/live.py 进行，独立启用一个方法。关闭时直接调用冻结的 pool_decode.py。

Token、KV 相同，产出不降，吞吐较六候选和快版均至少 +5%。以 [锁定协议](../config/protocol.json) 为准。[实验记录](record.json)。
