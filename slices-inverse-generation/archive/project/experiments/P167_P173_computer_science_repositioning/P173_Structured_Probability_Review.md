# 结构化概率结果

S01 的 48 个一位点周期图小模型各有 39 条合法路径与 7 个边集合，合法局部重归一和全局条件后推向同一图空间，二者平均 TV 0.313，最大 0.502。随机均匀提议抽 4 个视图的相对绝对误差中位 42.9%，就在已知全支持的有限控制上。P105 的相同 238 结构每 seed 两视图是真实序列质量的有限求和，不能认作全 E2 概率，也不能据此声称多路径总质量与路径数的因果关系。P63 复验条件与 REVA 也与该训练目标有直接重叠。

S02 的 128 条独立 Validation 图的端点、方向、平行边和平移标签都已逐词回环。编码包含 5,096 条边、1,248 个存在多重边的端点对统计和 53 条自镜像边。保留排序与方向辅助变量才可精确逐词回环。当前阶段没有训练一个可独立改变 p(G) 的结构生成器。

S03 读取 P110 同一 checkpoint 的 96 个 Pilot 晶体、237 个独立 Test 晶体。Pilot 有 192 个视图与 RNG 请求，Test 有 1,422 个，共 711 个共享 RNG 的 A/B 对。一一核对前缀 SHA、合法掩码、采样掩码并重算相同 U 检查首步 EOS。实际采样以温度 0.9 和日志记载 top-k/top-p 支持为准。首步测试成功的实际事件率 67.93%。Pilot 拟合的温度在固定采样支持上没有改善强校准基线。简单频率在 ECE 上可更低，Brier 和 NLL 却明显更差，所以不会仅用 ECE 判断。

| 事件 | 方法 | N | Brier | NLL | ECE |
|---|---|---|---|---|---|
| individual_first_EOS | unmasked_.9 | 1422 | 0.06756 | 0.22172 | 0.03658 |
| individual_first_EOS | mask_only_.9 | 1422 | 0.06703 | 0.21829 | 0.03760 |
| individual_first_EOS | mask_temperature_pilot | 1422 | 0.06697 | 0.21100 | 0.02285 |
| individual_first_EOS | actual_policy_logit_.9 | 1422 | 0.06633 | 0.20451 | 0.02369 |
| individual_first_EOS | fixed_support_temperature_pilot | 1422 | 0.06642 | 0.20453 | 0.02385 |
| individual_first_EOS | pilot_frequency | 1422 | 0.21791 | 0.62753 | 0.00818 |
| A_misses_and_B_closes_first_EOS | prob_B | 711 | 0.48111 | 9.21516 | 0.55075 |
| A_misses_and_B_closes_first_EOS | prob_shared | 711 | 0.01636 | 0.05106 | 0.00841 |
| A_misses_and_B_closes_first_EOS | prob_independent | 711 | 0.01948 | 0.07376 | 0.02810 |
| A_misses_and_B_closes_first_EOS | pilot_frequency | 711 | 0.02694 | 0.14008 | 0.04760 |

配对事件“仅 B 首步关闭”在 Test 出现 18/711。相对错误的独立性近似，共享 RNG 精确区间的 Brier 差 -0.00312，按晶体配对的 95% CI [-0.00464, -0.00165]，NLL 差 -0.02270。固定 177 个 B 槽时，区间法捕获 18，边缘 p(B) 6，按 hash 3，独立性联合排序 18。与边缘排序的差为每对 +1.69pp，晶体聚类 95% CI +0.70 至 +2.95pp。同预算强基线和本算法均取完 18 个事件。两视图 logits 已经物化，该回放未减少访问冻结模型的次数。该置信区间描述固定模型条件下的 237 个晶体，不是训练 Seed 的方差，后验试验也不能当作材料系统护栏。全 E2 事件、自由长路径的实际效用和端到端成本保持未核查。

[P170_Probability_Correctness.md](@PROJECT_ROOT@/experiments/P167_P173_computer_science_repositioning/P170_structured_probabilistic_generation/P170_Probability_Correctness.md)
