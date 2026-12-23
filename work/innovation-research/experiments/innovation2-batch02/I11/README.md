# Batch02-I11 跨阶段导入复用决策 Cross-Stage Import Sharing

独立 D4 冷进程重复载入几何库。估计共享导入的节省及派生成本，选择独立或从只读几何祖先进程派生的 D4 执行计划。

`min_x max(last_B3,release_x+load_x)+0.1load_x`

解码器保持原样，重组依赖启动路径。原 359 只在同类 B3 进程间共享，W06 裁剪原生校验依赖。此处跨阶段且保留 D4 代码。风险为启动估计受 CPU 争用影响，论文独立性有限。计算量主要项为 导入表线性扫描及两计划比较。

## 数据和接口

无需训练，9301 单步模型。I11 在原发布后改变进程继承路径，I12 只改变嵌入执行。保持 C2、随机带和三槽。I11 的完整入口为本目录 algorithm.py，接收原共享快版流水线参数。I12 输入提示与设备缓存。两者均须保持原始序列。

## 运行

在批目录按 [复现说明](../Batch02_Reproduction_Commands.md) 构建输入。以 GPU 环境解释器执行 `python -B I11/test.py` 做 CPU 检查，`python -B I11/run.py cuda` 运行局部试验。真实生成另由 src/screen.py 和 src/live.py 进行，独立启用一个方法。关闭时直接调用冻结的 pool_decode.py。

Token、KV 相同，产出不降，吞吐较六候选和快版均至少 +5%。以 [锁定协议](../config/protocol.json) 为准。[实验记录](record.json)。
