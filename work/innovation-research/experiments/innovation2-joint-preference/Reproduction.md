# 复现与核对

在本机原项目目录运行下列命令。使用压缩包时，解压后在同等 CPU 环境中进入 innovation2-joint-preference 目录执行后两行即可。[依赖版本](config/environment.json)

```bash
source slices-inverse-generation/.rebuild_local/activate-cpu.sh
cd work/innovation-research/experiments/innovation2-joint-preference
sha256sum --quiet -c SHA256SUMS
bash replay.sh
```

快速复核在新临时目录使用三元组记录重算动作、从预存的折外分数重新选取每池三条、复核选择摘要、重新算所有区间和误换。独立检查器用原始集合结果另行核对 41 个方法或种子版本、共 2,624 次决策，计算固定换池对象下的随机净收益分布。默认复核对预测和打乱实验使用校验过的已存结果。

```bash
bash replay.sh --refit
```

完整复现另从提议正文、头部编码和源表重算特征与 A5，执行三种子八块 CPU 分组拟合、仅 Q07 开发数据拟合、公开库双属性对照和 256 次组内标签打乱。每次检查输入、预测和选择摘要，最后逐个比较 results 下的全部文件。交付前完整模式已通过，见 [复现日志](logs/full_replay.log)。没有重建 CIF、下载或加载生成模型权重。拟合树在预测后释放，保留全部折、参数、逐动作分数和结果。

## 留档与数据来源

- config/plan.json 为建模前的筛查方案。pre、fit、locked 三个摘要阶段分别保留方案与基线代码、输入与训练代码、预测与选择。它们是本地记录，不提供第三方盲测证明。诊断打乱对照另见 config/diagnosis.json。
- raw/pre.json 仅给出任务目标和重构前记录。raw/outcomes.json 为既有 136 池真实标签。raw/route.json 为按生成图重算的 A5 和可行动作。raw/actions.csv 六个计数为相对原 A5 的有符号差。零起始编号用 024 表示第 0、2、4 条。实际组合评价顺序在 outcomes 的 order 内，不能用新编号重建三维等价类。
- results/positive_26.csv 中 jointSwap_score 为正表示被标记，rank 是同一池内的可行动作排名，chosen=1 才执行。results/wrong_switches.csv 是联合模型、公开库对照或单候选双命中对照实际选中的有害动作，用相应 chosen 列区分。results/changed_slots.csv 是有任一指标变动的换入、换出及保留候选，e3 编号仅在同一个历史六条池内比较。
- results/comparison.csv 中 harm 包括任何下降，lost_joint 只数双命中唯一损失，flat 表示双命中唯一数不变且其他指标未降。uniform 为精确均匀期望。s 和 ds 单位为秒。results/by_target.csv 的指标列为差值，base、final 为双命中唯一数。confidence 信息保存在 results/uncertainty.json。
- 便携包包含计算所需的行级派生记录，不包含外部原始库压缩文件、原冻结模型或历史结构文件。完整工程内可另运行 `python src/check_source.py`，核验 7,805 个上游文件和外部来源。提取工具 src/collect.py 读 Q01 和 Q07 原始生成、B3 收据及所有组合的 E3/D4 结果，src/paired_sources.py 读取同级上一轮目录与公开材料库。若重新提取，请在 experiments 下的新同级目录复制 src、config、raw 后运行，以保持本次归档。SLICES 的空间群头查表已存 raw/sg_header.json。
- 初次对输入做检查时发现 Q07 开发有四条长度到限，已改为核对其未通过原生入口并按原记录计入，见 logs/status_audit.log。前置可用性检查和实验均未启用 GPU。冻结 C2、B3、E3/D4 及论文校验见 logs/frozen_ref.log、logs/q01_code.log 与 logs/thesis.log。
