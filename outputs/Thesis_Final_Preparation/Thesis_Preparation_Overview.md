# 《材料逆向生成研究》定稿准备总览

2026 年 12 月 18 日，第一阶段。C2 的外部目标收益足以支持第一项方法研究。B3 建议按应用改进型数值算法提交导师评估，重点论证保序和局部求值效率。第二项的正式学术认定仍待确认。

[最终判断](Thesis_Final_Decision.md) · [导师摘要](Thesis_Supervisor_Report.pdf) · [汇报演示](Thesis_Supervisor_Presentation.pptx) · [第四章草稿](Thesis_03_B3_Chapter_Standalone.pdf) · [数据主表](Thesis_Master_Evidence_Table.csv) · [答辩问答](Thesis_Defense_Questions_and_Answers.md) · [复现方法](Thesis_Reproduction_Commands.md)

|结果|主数值|解释边界|
|---|---|---|
|C2 外部验证|2,130 至 2,765|每臂 3,072 条未筛提议，合理率提升 20.67 个百分点。|
|B3 机制消融|局部降时 28.07%|几何机制的完整降时仅 1.57% 和 1.79%，区间跨零。|
|同核强基线|−0.19% 和 1.12%|新增 12 组成，专用驱动没有已证实的稳定整程优势。|
|新机复现|576 条词元一致|共同合理的 391 对中 298 对三维匹配，字节一致为零。|
|I11 系统|两轮均为 6/6|固定版之外的同预算比较为 +16.77%，强对照增量更小。|

## 01　研究资产与编译环境

- [研究资产及冻结范围](Thesis_01_Asset_Audit.md)
- [Code Data Map.csv](Thesis_01_Code_Data_Map.csv)
- [运行环境](Thesis_01_Environment_Manifest.md)
- [R2 构建与版面复核](Thesis_01_R2_Compilation_Report.md)

## 02　C2 约束解码

- [C2 Ablation.csv](Thesis_02_C2_Ablation.csv)
- [动态端点引用与闭合预算约束解码](Thesis_02_C2_Algorithm.md)
- [C2 证据裁定](Thesis_02_C2_Experiment_Audit.md)
- [LaTeX 源文件](Thesis_02_C2_Mathematics.tex)
- [C2 的可辩护范围](Thesis_02_C2_Novelty_Assessment.md)
- [数学定义与伪代码](Thesis_02_C2_Mathematics.pdf)

## 03　B3 保序批量有限差分

- [方法章独立修订](Thesis_03_B3_Chapter_Revision_Plan.md)
- [独立方法章](Thesis_03_B3_Chapter_Standalone.pdf)
- [LaTeX 源文件](Thesis_03_B3_Chapter_Standalone.tex)
- [B3 Claim Evidence.csv](Thesis_03_B3_Claim_Evidence.csv)
- [B3 关键实验与反例](Thesis_03_B3_Experiment_Audit.md)
- [B3 作为第二项应用改进型算法的建议](Thesis_03_B3_Final_Assessment.md)

## 04　新机关键复现

- [B3 Reproduction.csv](Thesis_04_B3_Reproduction.csv)
- [C2 Reproduction.csv](Thesis_04_C2_Reproduction.csv)
- [复现验收](Thesis_04_New_Machine_Reproduction.md)
- [复现命令](Thesis_04_Reproduction_Commands.md)
- [跨机差异定位](Thesis_04_Reproduction_Differences.md)

## 05　系统评价与验收

- [各自的验收口径](Thesis_05_Acceptance_Status.md)
- [系统评价证据](Thesis_05_D4_E3_I11_Assessment.md)
- [System Performance.csv](Thesis_05_System_Performance.csv)

## 06　R2 审计与 R3 规划

- [R2 全文与证据审计](Thesis_06_R2_Full_Audit.md)
- [R2 to R3 Mapping.csv](Thesis_06_R2_to_R3_Mapping.csv)
- [R3 目录建议稿](Thesis_06_R3_Outline.md)
- [六章的最小修订顺序](Thesis_06_R3_Revision_Plan.md)

## 07　证据表与学术风险

- [答辩风险与禁止表述](Thesis_07_Academic_Risk_Audit.md)
- [统一判据](Thesis_07_Experimental_Consistency.md)
- [Master Evidence Table.csv](Thesis_07_Master_Evidence_Table.csv)
- [统计复核说明](Thesis_07_Statistics_Reproduction.md)

## 08　图表制作

- [论文图表与建议引用位置](Thesis_08_Figure_Plan.md)
- [图表预览](results/figure_proof.png)

## 09　导师汇报与答辩

- [计算机硕士答辩问答](Thesis_09_Defense_Questions_and_Answers.md)
- [十二页汇报稿](Thesis_09_Supervisor_Presentation.pptx)
- [导师摘要可编辑版](Thesis_09_Supervisor_Report.docx)
- [四页导师汇报](Thesis_09_Supervisor_Report.pdf)
- [老师您好，我想请您确认《材料逆向生成研究》的两项方法定位。第一项是在 Transformer 解码时动态限制原子引用和剩余闭合长度，128 个外部目标的合理结构率从 69.34% 提高到 90.01%。第二项是晶体几何重构的保序批量有限差分，在同一批求解点上降时 28.07%，并保持参考数值路径。与调用同一计算核的 SciPy 接口相比，完整重构没有稳定速度优势。我想把第二项定位为应用改进型数值算法，将去重、多样化选择和系统加速放在系统章。请问这样的双方法结构是否合适，第二项还需要哪类补证？我整理了四页摘要和独立方法章，供您审阅。](Thesis_09_WeChat_Message.md)

## 10　定稿准备度

- [《材料逆向生成研究》第一阶段裁决](Thesis_10_Final_Decision.md)
- [定稿前准备度](Thesis_10_Readiness_Assessment.md)
- [剩余任务按依赖排序](Thesis_10_Remaining_Tasks.md)

内部研究资料。含旧实验的本地路径与原始收据，请勿将整包直接对外发布。论文与汇报材料需由作者确认。
