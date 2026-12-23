# 既有 MatterGen 学位论文 PDF 核查

在 MatterGen 主项目、mattergen_v1_thesis_final/thesis/latex 及附件目录下检索 ustb*mattergen*.pdf。找到 [ustb_mattergen_polished.pdf](@WORKSPACE@/mattergen_v1_thesis_final/thesis/latex/ustb_2026_polished_preview/ustb_mattergen_polished.pdf)，并与其他同名 preview 和 integrated 构建区分。Polished SHA256 为 5454a56dd9c3f5c261de817fa1107bbd7ef66e6ae9a21f433cb0468a40a04e16。用 Ghostscript 提取全部 PDF 文本，得到 3596 行；部分嵌入中文字符映射乱码。章节释义用同目录 LaTeX 正文交叉核对，英文摘要、表号和数值从 PDF 核对。

| PDF 位置 | 与冻结记录对照 | 定稿修订 |
|---|---|---|
| 英文摘要 III–IV，Tab.3-5（印刷页40） | C1-128 的 0.034796→0.026332、24.32%、2.2×、75/128 回退一致 | 加入 Novelty、Search128 独立 Best-of-2 与第二代理复评 |
| Tab.4-4（印刷页56），Tab.4-5（约印刷页60） | Formal256 力、RMSD、MAE 与两势方向点估计一致 | 区分绝对与相对 CI。CHGNet 以冻结绝对配对差为稳妥主证 |
| 第四章阶段诊断及力反馈 | 离线校准得到固定晚期窗，未动态估计单样本可靠性 | 加入 Timing-32 实测及预算混杂 |
| 第五、六章独立干预 | 已写无联合协同和无 DFT 限制 | 披露 C1 与 Search128 的不同队列，不引用 A0 或 AR 迁移作联合实验 |
| 封面 | 本地模板为“计算机技术、专业型硕士”且含占位 | 用户称“计算机科学与技术”，待学籍与适用版本核对 |

较旧 [全项目最终状态](@WORKSPACE@/mattergen_v1/experiments/final_thesis_results/final_status.md) 将多字段在线自适应 CFG 写作旧 Innovation1，在其 Formal256 中主要区间跨零。Fixed-K2 的正式数字使用 C1-128。RC-NFGD Formal256 是另一组正式配对。

[正文第3章](@WORKSPACE@/mattergen_v1_thesis_final/thesis/latex/ustb_2026_polished_preview/contents/chap3.tex) · [正文第4章](@WORKSPACE@/mattergen_v1_thesis_final/thesis/latex/ustb_2026_polished_preview/contents/chap4.tex) · [哈希清单](P220_Numeric_Source_SHA256.json)
