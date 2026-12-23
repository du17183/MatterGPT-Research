# Batch01-I17 声明二阶风险分解 Prompt Factorized Interactions

单元素风险遗漏共现关系。显式减去二阶自交互，只保留声明间成对作用。

`logit p=b+wᵀx+0.5Σ[(Ax)²−(A²)(x²)]`

秩 8 因子分解。输入仅头声明，无 Q10 双属性标签。风险为稀有组合缺乏支持。计算量主要项为 16V。

## 数据和接口

历史开发六候选中入槽记录，输入限声明，标签为 E3 不合理。离线验证声明失败率，校准过关后才评估线上干预。输入声明特征 [B,V+3]，输出每行不合理概率。

## 运行

在批目录按 [复现说明](../Batch01_Reproduction_Commands.md) 构建输入。以 GPU 环境解释器执行 `python -B I17/test.py` 做 CPU 检查，`python -B I17/run.py cuda` 运行局部试验。真实生成另由 src/screen.py 和 src/live.py 进行，独立启用一个方法。关闭时直接调用冻结的 pool_decode.py。

校准 Brier 低于常数且均衡准确率>55%，实际干预仍须过质量门。以 [锁定协议](../config/protocol.json) 为准。[实验记录](record.json)。
