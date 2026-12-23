# P220–P224 论文路线收敛

**首选 ROUTE_A。推荐题目《面向晶体材料逆向设计的扩散模型推理优化方法研究》。** 英文题目 **Inference-Time Optimization of Diffusion Models for Inverse Design of Crystalline Materials**。建议停止算法搜索，按这条主线写作并送导师首审。

| 核心方法 | 证据与结论 | 摘要必须保留的限制 |
|---|---|---|
| Fixed-K2 · 参考保留的预算约束多分支引导 | B。C1-128 相对 C0，CHGNet MAE 0.034796→0.026332（−24.32%）；ALIGNN 第二代理 −14.80% | 2.2× score；Novelty 71.09%→65.63%；相对严格等预算重抽的收益未证 |
| RC-NFGD · 离线定标的晚期神经力反馈 | B。Formal256 MatterSim MaxF −29.81%，CHGNet −14.36% | 属性 MAE +1.14%；等力调用 POST 终态力更低；无 DFT 验证 |
| C2 · 动态周期拓扑约束解码 | A。外部 128 组成条件、三个训练权重，合理 CIF 69.34%→90.01%，+20.67pp [16.93,24.61] | 最强的备选算法证据。限固定已知组成和完整策略。D4 作为同池选择组件 |

A 79/100，B 76，C 68。P218 的当前 AR-Fixed-K2 版关闭，P219 未跑。Fixed-K2 的 MatterGen 结果保留。写作先补全各项权衡。严格匹配重抽和等力窗口比较均为条件性实验，只有要保留对应强因果主张时才申请，均未运行。旧稿和证据目录未修改，**本轮 GPU·h 为零**。

| 交付 | 文件 |
|---|---|
| 统一证据 | [逐项证据表](P220_All_Algorithms_Evidence_Audit.csv) · [独立性判定](P220_Independent_Contribution_Comparison.md) · [实际 PDF 核查](P220_Thesis_PDF_Crosscheck.md) · [可复算统计](P220_Recomputed_Evidence.json) |
| 研究收口 | [AR 关闭报告](P220_AR_Fixed_K2_Closure.md) · [历史探索处置](P220_Exploration_Status.md) |
| 路线与规范 | [评分表](P221_Thesis_Route_Comparison.csv) · [评分与叙事](P221_Research_Story_Comparison.md) · [学位核查](P221_Computer_Science_Contribution_Audit.md) · [风险](P221_Risk_Assessment.md) |
| 近邻工作 | [文献对照](P222_Prior_Work_Comparison.csv) · [Fixed-K2](P222_Fixed_K2_Novelty_Audit.md) · [RC-NFGD](P222_RC_NFGD_Novelty_Audit.md) · [C2](P222_C2_Novelty_Audit.md) |
| 写作材料 | [中英文题名](P223_Final_Thesis_Title.md) · [研究框架](P223_Research_Framework.md) · [四种贡献表述](P223_Contribution_Statements.md) · [六章及图表](P223_Thesis_Outline.md) · [中文摘要](P223_Abstract_CN.md) · [英文摘要](P223_Abstract_EN.md) · [16项答辩问答](P223_Defense_QA.md) |
| 导师首审 | [最终裁决](P224_Final_Route_Decision.md) · [必要项与成本](P224_Required_Experiments.csv) · [补证边界](P224_Experiment_Gap_Analysis.md) · [可写主张](P224_Claim_Evidence_Matrix.md) |
| 复核 | [数字与源 SHA](P220_Numeric_Source_SHA256.json) · [报告源码 SHA](P220_Claim_Source_SHA256.json) · [本次冻结清单](SHA256SUMS) |

当前学位风险主要来自最弱主张的认定，以及实际学籍和院系规则的确认。公开学院规则入口可核实，适用附件正文受验证码限制。已定位本地 PDF，部分中文字形提取乱码，使用同目录 LaTeX 正文交叉查核，不替代学院正式文件。
