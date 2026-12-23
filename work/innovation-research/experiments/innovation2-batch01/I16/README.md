# Batch01-I16 声明共享权重集成 Prompt Shared Ensemble

单个风险头可能过拟合少量失败。共享隐藏投影，五个成员的输入输出尺度及投票向量独立。

`p=mean_k σ(wₖᵀSiLU((W(x⊙rₖ))⊙sₖ)−3.5)`

五头共享 MLP。借鉴 TabM，在生成前声明上处理稀有事件，不用成品图。风险为多个成员相关错误。计算量主要项为 5×24V。

## 数据和接口

历史开发六候选中入槽记录，输入限声明，标签为 E3 不合理。离线验证声明失败率，校准过关后才评估线上干预。输入声明特征 [B,V+3]，输出每行不合理概率。

## 运行

在批目录按 [复现说明](../Batch01_Reproduction_Commands.md) 构建输入。以 GPU 环境解释器执行 `python -B I16/test.py` 做 CPU 检查，`python -B I16/run.py cuda` 运行局部试验。真实生成另由 src/screen.py 和 src/live.py 进行，独立启用一个方法。关闭时直接调用冻结的 pool_decode.py。

校准 Brier 低于常数且均衡准确率>55%，实际干预仍须过质量门。以 [锁定协议](../config/protocol.json) 为准。[实验记录](record.json)。
