# 实验总表

[逐项记录](../Experiment_Inventory.csv) · [方法目录](algorithm_catalog.md) · [失败与提前终止](failed_experiments.md) · [完整清单](../Complete_Algorithm_Catalog.csv)

|范围|入口|解读|
|---|---|---|
|早期与诊断|[原始试验](../slices-inverse-generation/archive/early) · [诊断分支](../slices-inverse-generation/archive/diagnostic)|同号按项目和日期区分|
|P 主线|[全部目录](../slices-inverse-generation/archive/project/experiments/) · [旧阶段决定](../slices-inverse-generation/manifests/DECISION_INDEX.csv)|保留每个实际目录。P20 对比、P29 增强、P62/63 轨道似然、P74/96 图验证、P102/104/105、P107、P115–117、P135–140、P164/168/175、P251–255、P400–442 均按现存分组追溯，区间不等于连续执行记录。|
|Q 系列|[Q01](../work/innovation-research/experiments/innovation2-q01-oracle) · [Q07](../work/innovation-research/experiments/innovation2-q07) · [Q08](../work/innovation-research/experiments/innovation2-q08) · [Q09](../work/innovation-research/experiments/innovation2-q09) · [Q10](../work/innovation-research/experiments/innovation2-q10)|Q02–06 仅计划。Q01 上界不外推到新候选池。|
|W01–49|[所有工作目录](../work/innovation-research/experiments/) · [W37](../work/innovation-research/experiments/innovation2-cross-wave37) · [W40](../work/innovation-research/experiments/innovation2-cross-wave40) · [W41](../work/innovation-research/experiments/innovation2-graph-edit-wave41) · [W42](../work/innovation-research/experiments/innovation2-pretrained-edit-wave42)|cross-wave1…40 与单独的 wave2…8 分列，W43–47 复核 B3，W48–49 为 I11。|
|Batch01–11|[原进度](../outputs/Innovation2_Progress.csv) · [实现映射](../results/Batch01_11_220.csv) · [更正](../work/innovation-research/experiments/innovation2-batch09/Correction.md)|11×20，另有 Batch09-fix，未重复计数。实现、配置、测试和实测记录分别映射。|
|Batch12–16|[等价类](../work/innovation-research/experiments/innovation2-batch12) · [格验证](../work/innovation-research/experiments/innovation2-batch13) · [流匹配训练](../work/innovation-research/experiments/innovation2-batch14/src/train.py) · [独立复验](../work/innovation-research/experiments/innovation2-batch15) · [集合优化](../work/innovation-research/experiments/innovation2-batch16)|保留 STOP。Batch14 的训练记录不能替代 Batch15 的独立判定。|
|后续研究|[风险迁移](../work/innovation-research/experiments/innovation2-transfer-risk) · [HNF](../work/innovation-research/experiments/innovation2-hnf-audit) · [轨迹](../work/innovation-research/experiments/innovation2-trace-geometry) · [联合偏好](../work/innovation-research/experiments/innovation2-joint-preference) · [其他分析](../outputs)|另有原胞预检、形变、带隙匹配、跨精度、短环、电荷、反演与数值强基线。|

同一阶段可能含多种算法，也可能只有排除诊断。阶段数量、不同实现文件数、通过训练数和研究创新点数量不能互换。历史报告中提到的本机路径和 HTML 展示页可在私有备份中找回。
