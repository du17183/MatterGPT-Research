# Batch01-I12 联合缓存写入 Joint KV Scatter

双流每层分别索引写回 K 和 V。沿现有 KV 维打包散写。

`cache.index_copy_(4,i+1,stack(K,V))`

替换单步写回。区别 W24 跨分支移植，不交换任何路径状态。风险为临时栈复制多于节省的启动。计算量主要项为 每层两次写变一次加一次堆叠。

## 数据和接口

无需训练，9301 单步模型。安装到单个 DeviceLoop 实例，保持原 C2、随机带和发布逻辑。输入提示与设备缓存，输出原始序列及缓存。

## 运行

在批目录按 [复现说明](../Batch01_Reproduction_Commands.md) 构建输入。以 GPU 环境解释器执行 `python -B I12/test.py` 做 CPU 检查，`python -B I12/run.py cuda` 运行局部试验。真实生成另由 src/screen.py 和 src/live.py 进行，独立启用一个方法。关闭时直接调用冻结的 pool_decode.py。

Token、KV 相同，产出不降，吞吐较六候选和快版均至少 +5%。以 [锁定协议](../config/protocol.json) 为准。[实验记录](record.json)。
