# Batch01-I15 声明径向风险核 Prompt RBF Critic

稀有组成可能出现局部失败热点。由元素与头声明直方图到四个可学习中心的距离估计失败概率。

`p=σ(b+wᵀexp(−‖Ax−c‖²))`

独立径向基网络。只用生成前信息，区别事后结构去重。风险为罕见失败中心不稳定。计算量主要项为 24V。

## 数据和接口

历史开发六候选中入槽记录，输入限声明，标签为 E3 不合理。离线验证声明失败率，校准过关后才评估线上干预。输入声明特征 [B,V+3]，输出每行不合理概率。

## 运行

在批目录按 [复现说明](../Batch01_Reproduction_Commands.md) 构建输入。以 GPU 环境解释器执行 `python -B I15/test.py` 做 CPU 检查，`python -B I15/run.py cuda` 运行局部试验。真实生成另由 src/screen.py 和 src/live.py 进行，独立启用一个方法。关闭时直接调用冻结的 pool_decode.py。

校准 Brier 低于常数且均衡准确率>55%，实际干预仍须过质量门。以 [锁定协议](../config/protocol.json) 为准。[实验记录](record.json)。
