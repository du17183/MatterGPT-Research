# Batch01-I11 提示末层依赖裁剪 Last-Block Prompt Liveness

提示中间位置仅需持久 KV。非最后提示在最后层写 KV 后提前退出，最后提示正常计算。

`if d<d_prompt then exit after KV`

替换局部 Packed.forward 执行路径。区别 W19 并行预填，逐 Token 保序且删除无消费者算子。风险为删除的层只占提示小部分。计算量主要项为 少 P 次末层注意力及 FFN。

## 数据和接口

无需训练，9301 单步模型。安装到单个 DeviceLoop 实例，保持原 C2、随机带和发布逻辑。输入提示与设备缓存，输出原始序列及缓存。

## 运行

在批目录按 [复现说明](../Batch01_Reproduction_Commands.md) 构建输入。以 GPU 环境解释器执行 `python -B I11/test.py` 做 CPU 检查，`python -B I11/run.py cuda` 运行局部试验。真实生成另由 src/screen.py 和 src/live.py 进行，独立启用一个方法。关闭时直接调用冻结的 pool_decode.py。

Token、KV 相同，产出不降，吞吐较六候选和快版均至少 +5%。以 [锁定协议](../config/protocol.json) 为准。[实验记录](record.json)。
