# RC-NFGD 原创性审计

**结论。** RC-NFGD 有独立的采样器算法内容。关键在预测干净周期坐标上的实时力反馈怎样映射到原生预测器。阶段可靠性属于离线标定，固定窗口效果存在，同力预算下的最优时机尚未识别。

## 可复现的技术增量

诊断在 32 个冻结 seed 的 `t={.10,.05,.02,.01}` 读出 `x̂0`，以同轨迹终态 MatterSim MaxF 作 Spearman 对照。t=.02 全样本 ρ=0.925587，验证半集 ρ=0.982353；相同时点预测能量与终态 E-hull 的 ρ=0.269428。阶段读取支持 MaxF 排序，未支持泛化到能量。参考尺度是校准 16 seed 在该时点的 MaxF 中位数 0.07795149 eV/Å。冻结之后不逐样本估计可靠性、调窗口或更改 CFG。原稿第 4 章与 [冻结配置:272](@WORKSPACE@/mattergen_v1_thesis_final/thesis_release/innovation2/configs/formal256_config.yaml:272) 对得上。

只在 predictor 且 (t\le .02) 触发。构造原生预测干净晶体 (\hat f_0,\hat H_0,\hat a_0)，`atomic_numbers` 的 argmax 只构造势的读入结构。评分原链的原子与晶胞字段保持原位；算法没有在连续梯度中更新离散原子类别，也不改变 corrector。若 (F_i=-\nabla_{r_i}E_{MS})，(F'_i=F_i-\bar F)，(q=\max_i\|F'_i\|_2)，则 (\Delta r_i=0.005 F'_i/\max(q,0.07795149)) Å。外层硬 cap 为 0.01 Å，冻结公式正常已把最大步约束到 0.005 Å。行向量约定为 (r=fH)，故 (\Delta f=\Delta r\hat H_0^{-1})，位置 score 加 (\Delta f/c_t)，其中 (c_t) 是 native predictor 的 score 系数。在其他项固定的该步，预测器均值增量为 (c_t(\Delta f/c_t)=\Delta f)。晶胞检查是行列式为正且有限，另检查势输出、映射系数与有限性及 wrap 后最短周期距离 ≥0.5 Å，失败依旧返回该步原 score。无需对 MatterGen 反向传播。此推导不建立新采样分布或能量乘积的精确性。[源码:34](@WORKSPACE@/mattergen_v1_thesis_final/thesis_release/innovation2/method/late_force_sampler.py:34) · [注入与回退:155](@WORKSPACE@/mattergen_v1_thesis_final/thesis_release/innovation2/method/late_force_sampler.py:155)

## 已有方法与差异

- Bansal 的 Universal Guidance §3 和 Algorithm 1 已用预测干净样本求辅助损失，以 forward/backward 引导和 self-recurrence 修改采样。DPS 将 (x̂_0) 似然读出用于近似后验 score。clean x0 和梯度引导都有明确先例。[Universal Guidance 正文](https://openaccess.thecvf.com/content/CVPR2023W/GCV/papers/Bansal_Universal_Guidance_for_Diffusion_Models_CVPRW_2023_paper.pdf) · [DPS 正文](https://openreview.net/pdf/dd7f2e1f5581d91eb4c1ff34fec78b93d3dfa599.pdf)
- SCOUT 在同一个 MatterGen 路线已有通用描述符约束、分阶段系数、梯度归一化和在线干净状态引导，§2.2–2.3 对比最直接。本方法具体采用冻结代理力及 predictor coefficient 反解位移，且只作用位置，另有独立阶段排序诊断和异常回退。窗口、归一化、神经势的通用使用都不能单独主张原创。[SCOUT 正文](https://arxiv.org/html/2604.13354v1) · [作者源码](https://github.com/link-lab3629/scout-matter) · [本地代码核查](@WORKSPACE@/mattergen_v1/research/scout_matter_adaptive_guidance_20261111/scout_matter_analysis.md)
- MatterGen 原生 CFG 与默认评价可用 MatterSim 松弛。一条路径在反向扩散中改 score，POST 则从 C0 的生成终点开始修正，不再经过剩余逆扩散。A6 公平计 20 次力调用下 POST 终态 MaxF 更低，这个问题已有实证答案，不能靠“在线”标签消解。[MatterGen 代码与评估](https://github.com/microsoft/mattergen) · [A6 原报告](@WORKSPACE@/mattergen_v1_thesis_final/thesis_release/innovation2/results/ablations/mattersim_equal_budget_post_generation/final_report.md)

## 消融与代理限制

方向反例支持在线真实力方向。G4 反转的是配对 F0 参考方向，没有在自己的扰动轨迹上重新评价反力。A4 中移除饱和及 hard-cap 的臂在同源 MaxF 上更优，信赖域必要性未获支持。时间窗四臂已完成，Late 相对 C0 −0.051225 eV/Å，95% CI [−0.068340,−0.037698]，对 Early/Middle 的区间跨零，调用数 20 对 931.5/500；不能称晚期最优、不能称各阶段同算力。若只写“先离线诊断，再冻结晚期反馈”，现有证据足够。若要写“可靠性校准具有同力预算的独立增量”，必须补等调用数窗口对照。[时间窗最终报告](@WORKSPACE@/mattergen_v1_thesis_final/docs/rcnfgd_timing_analysis_final.md)

Formal256 CHGNet 复评是另一势的方向检查，可能训练数据重叠。CHGNet 同时参与磁性代理护栏。其力点估计降低 14.36%，没有提供真实 DFT 力或材料稳定性证据。Formal256 同源 MatterSim 受力指标成立与否不由缺少 DFT 改写。文献访问 2026-12-05。
