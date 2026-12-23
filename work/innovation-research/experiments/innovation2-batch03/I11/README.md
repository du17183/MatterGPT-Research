# Batch03-I11 按输出需求裁剪能量求导 Output-Selective Energy Execution

P0 仅读取能量，却计算应力和力。只在 P0 的单结构路径执行原权重的能量子图，与现有共享选择器构成四臂实验。

`E=F_θ(G), omit ∂E/∂r and ∂E/∂ε when unused`

保留 B3 原求导，P0 只调用 TorchScript 能量部分。贡献候选是输出需求的精确特化，原共享不计新方法。风险为省下的求导可能被几何尾部覆盖。计算量主要项为 原前向加一次模型装载。

## 数据和接口

无需训练，9301 单步模型。I11 在 P0 只求能量，并复用前批 D4 进程继承，I12 消除无效 Top-k。保持 C2、随机带和三槽。I11 的完整入口为本目录 algorithm.py，前置 joint、energy 或 ancestor 参数再接原共享快版流水线参数。I12 输入提示与设备缓存。两者均须保持原始序列。

## 运行

在批目录按 [复现说明](../Batch03_Reproduction_Commands.md) 构建输入。以 GPU 环境解释器执行 `python -B I11/test.py` 做 CPU 检查，`python -B I11/run.py cuda` 运行局部试验。真实生成另由 src/screen.py 和 src/live.py 进行，独立启用一个方法。关闭时直接调用冻结的 pool_decode.py。

Token、KV 相同，产出不降，吞吐较六候选和快版均至少 +5%。以 [锁定协议](../config/protocol.json) 为准。[实验记录](record.json)。
