# Batch02-I12 精确融合嵌入查表 Exact Position-Token Lookup

每个自回归步重复组合三种嵌入。冷启动预合成所有位置与词向量，步内索引访问。

`E[t,v]=(tok[v]+pos[t])+type[1]`

仅替换单步查表。区别 W19 预填，作用于每个自由生成步。风险为额外约 156 MB 表与启动时间。计算量主要项为 预处理 TVD。

## 数据和接口

无需训练，9301 单步模型。I11 在原发布后改变进程继承路径，I12 只改变嵌入执行。保持 C2、随机带和三槽。I11 的完整入口为本目录 algorithm.py，接收原共享快版流水线参数。I12 输入提示与设备缓存。两者均须保持原始序列。

## 运行

在批目录按 [复现说明](../Batch02_Reproduction_Commands.md) 构建输入。以 GPU 环境解释器执行 `python -B I12/test.py` 做 CPU 检查，`python -B I12/run.py cuda` 运行局部试验。真实生成另由 src/screen.py 和 src/live.py 进行，独立启用一个方法。关闭时直接调用冻结的 pool_decode.py。

Token、KV 相同，产出不降，吞吐较六候选和快版均至少 +5%。以 [锁定协议](../config/protocol.json) 为准。[实验记录](record.json)。
