# 方法、证据与复现

## 复现步骤

在原项目根目录执行。Python 3.10.22，NumPy 2.2.6，SciPy 1.15.3，scikit-learn 1.7.2，pymatgen 2025.6.14。脚本使用 Linux 的 fork 进程模式，BLAS 单线程，未请求 GPU。

```bash
set -eo pipefail
source slices-inverse-generation/.rebuild_local/activate-cpu.sh
exp="$PWD/work/innovation-research/experiments"
work="$exp/innovation2-transfer-risk"
(cd "$work" && sha256sum --quiet -c SHA256SUMS && python -B src/check.py)
bash "$work/replay.sh" "$exp"
```

归档解压后可把 `work` 指向解压位置。校验已存表格时，可复制到临时目录后运行 `src/check.py`，它会根据已存结果重建相同的 Cases.md 与两份阈值诊断表。完整重跑由 `replay.sh` 在临时目录进行，结果与原始表逐个字节比较，时间日志不纳入比较。完整三维复算需要本机已有的 `innovation2-q01-oracle/data/jarvis-dft-3d-2021.zip`，SHA256 为 `03e5af365067117d97c73b83fc74b86f79cdba4cc592b346f5aa2209a24c3925`。数据库按原使用条件保留在项目内。归档内含本次所用的来源模板、公式、历史分配、匹配与原始账本的哈希。日志见 [完整复跑记录](logs/replay.log)。

## 核验顺序

1. [原计划](config/plan.json)锁定生成前可用信息、比较对象及独立面板开门条件。项目历史已有 13/48 和主池总数，属于开发性复核。每项配置均为本地留痕，未作外部预注册。原项目 `innovation2-generalization-audit` 的相关只读快照保存在 `raw/parent`，每个文件与其 [原始清单](raw/parent/original.sha256)核对。清单中未复制的部分与本轮无关。
2. [账本](src/ledger.py)逐目标重新构造 First 的 C 与 U，逐位检查来源、元素分配和候选身份，再对两个方向独立执行 StructureMatcher。设置为 ltol 0.2，stol 0.3，角差 5°，primitive_cell 与 scale 开启，attempt_supercell 关闭。单向通过、空位都判失败。其余参考库和 MP20 直接用历史记录复算，不称为全新测试。随机库为此前固定的 PCG64 171215 至 171222，目标不变。
3. [特征](src/features.py)只接收公式、静态参考库和元素代价表。预测输入清单是 [X.csv](results/X.csv) 中第四列之后的列，前四列只用于对齐及分组。Q 共 19 项，来自约分计量、元素种类和成对化学特征。D 共 10 项，涉及兼容模板数、相似度、最佳与第六个来源的代价差等。P 共 18 项，使用已知来源的轨道大小和元素计算最低代价、支持度和竞争强度。不构造目标坐标、三维候选、签名排序或匹配。P 确实需要额外求解轨道容量分配，不能视为零成本。历史特征提取按来源复用，各库的特征聚合只读取本库索引。候选不足的连续代价统一填 10，代码保留相应可用数量。
4. [精确上界](src/upper.py)使用配对差 $d_i=U_i-C_i$，只对 $d_i\ne 0$ 的行枚举分割，平局仍留在整体分母。若某个分区为 $A$，叶子的最佳净收益为 $\max(0,\sum_{i\in A}d_i)$。一层节点遍历每个特征所有相邻不同值之间的切分，两侧取最佳叶子。再把根节点两侧分别换为最优一层节点，就得到最多两层的精确最优值。任一可行阈值在有差异行上都有等价切点，包含常数策略。若 $N$ 是非零行数，$L$ 是去重切分数，矩阵实现上界耗时 $O(L^2N)$，分块临时空间 $O(LN+128L)$。已用 60 组小实例的完全枚举和另一份树学习实现交叉核验三个特征族。对 47 项，主池共有 1,607 种根划分含常数。拟合上限不是折外成绩。
5. [预测器配置](config/probes.json)于精确上界计算后、所有折外预测运行前锁定。没有用折外结果搜超参数。MP 直接迁移在 256 个 MP20 历史目标上拟合，包含 254 种元素集合。五折交叉验证按元素集合的 SHA256 确定，五折目标数依次为 105、91、103、109、104。每个目标在九份 1,000 库上所有副本同折，4,000 库完全排除。相同元素组合不会进入另一折。开发数据不是未使用过的确认集。
6. [策略](src/policy.py)只在训练折差异行上拟合正负方向。平局无论怎么选净收益都为零，测试时对所有目标预测，绝不以是否有差异作为输入。处理包括最佳单阈值、最多两层的精确决策树、标准化后 L2 逻辑回归和 256 树的 ExtraTrees。概率输出严格大于 0.5 才切换 U。另有两个预指明的化学代价单阈值。风险筛查保留一个独立于模型拟合及测试的折校准，使用该折的 First 结果。在固定阈值 0.50、0.65、0.80 上，对被选的差异目标计算单侧二项检验，零假设为有利概率不高于二分之一，按 0.05/3 筛查，未通过则保留 C。最小观察 p 为 0.25。这里只能说明校准未给出切换证据，不能保证跨域风险。未对全部研究尝试做族错误率保证。
7. [评分](src/score.py)用 20,000 次全目标配对 Bootstrap，种子 151226。八库汇总先对同目标取平均，再重采样目标。区间以已拟合模型、固定参考库和已有预测为条件，不覆盖重训练波动。AUC 和平均精确率仅在 13/48 个得失目标上解释。每个预测的实际得失在全 512 个目标上统计。[核查](src/check.py)在所有预测分数上按同分同决策回扫，给出能救回至少 10、11、12、13 份时最低会损失多少。事后挑阈值不得用于放行。

## 独立数据条件与贡献边界

预锁定的要求是主库事后二选一至少达到 197，且两层可见规则的拟合上限或预定预测器留出命中至少有一项达到 197。前者成立，后者分别为 196、187，故未开启新面板。见 [gate.json](results/gate.json)。这是本次选择的 CPU 筛查规则，不影响用户保留的正式验收条件。34 行策略来自 2 种数据协议乘以 17 组特征与方法的组合，没有把它们称作 34 项创新。

浅层策略学习有现成研究，可参见 [Offline Multi-Action Policy Learning](https://pubsonline.informs.org/doi/10.1287/opre.2022.2271)。风险校准参考 [Learn then Test](https://arxiv.org/abs/2110.01052)。本项目 P121-B 与 I17 已做过重构短路径的风险筛查。本轮评价量为跨组成整套结构预测的配对差，并未证明新的理论保证。直接采用树分类器或多重检验不足以单列为原创贡献。

## 主要文件

| 证据 | 位置 |
|---|---|
| 全目标原始标签 | [JARVIS](results/jv_outcomes.csv)、[MP20](results/mp_outcomes.csv) |
| 三维匹配与归因 | [匹配回放](results/reverified.csv)、[命中位置](results/winning_assignments.csv)、[61 个目标](Cases.md) |
| 规则上界与评分限制 | [所有库](results/ceilings.csv)、[切分上界](results/oracle_rules.csv)、[误切代价](results/score_frontier.csv) |
| 决策与校准 | [每折规则](results/fit_rules.csv)、[风险校准](results/risk_calibration.csv)、[逐项预测](results/held_predictions.csv) |
| 成绩 | [主池](results/held_summary.csv)、[各参考库](results/held_by_bank.csv)、[配对区间](results/held_CI.csv) |
| 完整性 | [全文件 SHA256](SHA256SUMS)、[复核日志](logs/check.log) |
