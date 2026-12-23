# 全 20 项实测汇总

{'STOP': 11, 'ENGINEERING_ONLY': 7, 'INCONCLUSIVE': 1, 'IMPLEMENTATION_BLOCKED': 1}。各方向的局部计时和未执行的端点范围分开。

- [N01 Metric 射线 Euler 消元](../P346_twenty_direction_pilots/N01/GO_STOP_Decision.md) · **STOP**。局部 12/12 通过。D01+Euler 与 D01 完整耗时降 -0.45%（95% CI -5.50% 至 1.76%），对 P6 路径 -4.58%（95% CI -14.41% 至 2.58%）。严格身份有 5/6 条不等价，纯 Euler 有 5/6 条不等价。实际 F 评价 13,844 对 D01 13,026，每梯度减少一次扰动会被不同迭代路径抵消。P6 joint 也有 5/6 条严格不等价。
- [N02 逐残差消差](../P346_twenty_direction_pilots/N02/GO_STOP_Decision.md) · **ENGINEERING_ONLY**。逐项差分在原始目标的光滑支局部可比。P6 直接解析更便宜，且已知两者 FP 累加轨迹不同；没有独立端到端增量。
- [N03 历史割线梯度预测](../P346_twenty_direction_pilots/N03/GO_STOP_Decision.md) · **STOP**。同一请求历史割线未能预测下一真实梯度；无收缩或继续替换理由。
- [N04 有界轴符号筛选](../P346_twenty_direction_pilots/N04/GO_STOP_Decision.md) · **ENGINEERING_ONLY**。边界符号探针给出可筛选轴，但其验证需已经付费的高精度参考。不可用本次经验界跳过真实梯度，完整投影梯度护栏沿旧。
- [N05 成组随机方向梯度](../P346_twenty_direction_pilots/N05/GO_STOP_Decision.md) · **STOP**。6 个随机方向、3 个状态种子未达到梯度精度，保留全部失败。
- [N06 分支裕量约束自适应步长](../P346_twenty_direction_pilots/N06/GO_STOP_Decision.md) · **STOP**。已有前向尺度法与曲率参照相比，本方法要额外执行梯度，原始差分成本没有下降。
- [N07 导数求和消差](../P346_twenty_direction_pilots/N07/GO_STOP_Decision.md) · **ENGINEERING_ONLY**。补偿求和在相同物理导数下达到误差门，已有 P6 的强解析与 CPU AD 仍是强对照。没有便宜求值执行优势。
- [N08 固定分支复步](../P346_twenty_direction_pilots/N08/GO_STOP_Decision.md) · **STOP**。固定支内 complex-step 可测，但要逐轴复数调用，比 P6 一次解析明显昂贵。原目标的 abs、边筛选不可整体复步。
- [N09 切点分支定向修正](../P346_twenty_direction_pilots/N09/GO_STOP_Decision.md) · **ENGINEERING_ONLY**。现实首检需修正的轴 0，此处与 P6 joint 完全重叠。另在实际 segment 上合成 4 个 cutoff 根诊断，只检验分支，不作出现率。
- [N10 误差区间下的投影停机](../P346_twenty_direction_pilots/N10/GO_STOP_Decision.md) · **ENGINEERING_ONLY**。区间诊断守住原投影停止，但区间依赖离线参考，未证明可省下一次实际工作。
- [N11 非负残差 Armijo 下界](../P346_twenty_direction_pilots/N11/GO_STOP_Decision.md) · **STOP**。根据正部分和判断 Armijo，在真实轨迹的试探构造中误拒 1 次。原目标与 P6 重写的比较边界不能互换。
- [N12 距离阈值事件根](../P346_twenty_direction_pilots/N12/GO_STOP_Decision.md) · **ENGINEERING_ONLY**。同一参数家族的 LJ 切点能用二次式定位，端点曲线的证书不自动缩短任一数值迭代。
- [N13 耦合 Schur 盒内步](../P346_twenty_direction_pilots/N13/GO_STOP_Decision.md) · **STOP**。带 Schur 的有界试探未普遍改善对角强对照，且要完整局部 Hessian。已有 P6/SCIPY 结果单列。
- [N14 割线误差拒收](../P346_twenty_direction_pilots/N14/GO_STOP_Decision.md) · **STOP**。实际测试没有新的不可靠曲率条目可过滤。新增梯度核对成本，无硬证据支持替代 secant 更新。
- [N15 原生目标试探点二次预测](../P346_twenty_direction_pilots/N15/GO_STOP_Decision.md) · **INCONCLUSIVE**。少量真实过渡允许测试二次 trial，不能以若干不更差 F 带过总步数和 CIF 效果。现有 strong-Wolfe 不可直接换入口。
- [N16 目标平移的终止映射](../P346_twenty_direction_pilots/N16/GO_STOP_Decision.md) · **STOP**。目标平移没有改变有限差分的基本信息量，且不能不经转换直接使用原相对 f 停止分母。
- [N17 方向先验的延迟全梯度](../P346_twenty_direction_pilots/N17/GO_STOP_Decision.md) · **STOP**。局部方向差超过门。还需嵌入真正的 SciPy 線搜索源码，这点未实现。开发病例名义最大 F 降幅 19.64%，上界不含开销。
- [N18 残差支撑度压缩门](../P346_twenty_direction_pilots/N18/GO_STOP_Decision.md) · **STOP**。残差支撑的重叠让贪婪分色所用颜色数等于实际维度；未执行缺少机制依据的彩色梯度或优化。
- [N19 可逆二次幂变量变换](../P346_twenty_direction_pilots/N19/GO_STOP_Decision.md) · **ENGINEERING_ONLY**。二次幂坐标往返核对，保持原像时没有改变差分原工作量。完整二进制阻尼求解没有独立收益证据。
- [N20 周期变量基的整数剪切](../P346_twenty_direction_pilots/N20/GO_STOP_Decision.md) · **IMPLEMENTATION_BLOCKED**。实际盒生成出剪切后反映射越界的见证。通用剪切需要耦合线性不等式，冻结 L-BFGS-B 盒不能直接表达。
