# Batch03-I12 基于支持上限的排序消除 Support-Bounded Top-K Elision

强制组成后合法集小于 Top-k。证明各阶段合法数最多 27，直接省去第 50 大值查询和二次掩码。

`max(20+1,27)<50`

仅跳过恒等算子，Top-p 与 C2 不变。不更改采样分布或合规集。风险为单个算子未必可测。计算量主要项为 每步省一次 topk。

## 数据和接口

无需训练，9301 单步模型。I11 在 P0 只求能量，并复用前批 D4 进程继承，I12 消除无效 Top-k。保持 C2、随机带和三槽。I11 的完整入口为本目录 algorithm.py，前置 joint、energy 或 ancestor 参数再接原共享快版流水线参数。I12 输入提示与设备缓存。两者均须保持原始序列。

## 运行

在批目录按 [复现说明](../Batch03_Reproduction_Commands.md) 构建输入。以 GPU 环境解释器执行 `python -B I12/test.py` 做 CPU 检查，`python -B I12/run.py cuda` 运行局部试验。真实生成另由 src/screen.py 和 src/live.py 进行，独立启用一个方法。关闭时直接调用冻结的 pool_decode.py。

Token、KV 相同，产出不降，吞吐较六候选和快版均至少 +5%。以 [锁定协议](../config/protocol.json) 为准。[实验记录](record.json)。
