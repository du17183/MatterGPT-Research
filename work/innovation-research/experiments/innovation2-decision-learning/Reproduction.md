# CPU 复现与证据范围

## 本机运行

在项目根目录执行以下命令。若已解压独立归档，激活相同环境后切换到解压出的 `innovation2-decision-learning`。

```bash
source slices-inverse-generation/.rebuild_local/activate-cpu.sh
cd work/innovation-research/experiments/innovation2-decision-learning
sha256sum --quiet -c SHA256SUMS
bash replay.sh
```

需要从参照样本重新拟合基础树模型并检查行动是否改变时，在同一实验目录另行运行以下命令。

```bash
bash replay.sh --refit
```

[原环境](config/env.json)使用 Python 3.10.22、NumPy 2.2.6、SciPy 1.15.3、scikit-learn 1.7.2 和 pymatgen 2025.6.14。脚本屏蔽 GPU，限制数值库线程，在临时目录计算并打印其位置。归档包含本次使用的数值输入，复现统计无须下载或重新生成晶体。

## 复核顺序

1. 用 `src/bound.py` 检查上一轮输入清单并重算两批历史上界。`raw/dev*` 的 432 条与 `raw/confirm*` 的 1,296 条已经用于历史诊断。本轮只有 `test` 是新测试。
2. 只有 968 条 `reference` 数据用于拟合。可选的 `--refit` 在工作临时目录尚无测试复核值时重建基础预测器和折外特征，检查各数值数组最大误差小于 10⁻¹⁰，并重新拟合决策模型，核对主要方法的实际选择。
3. 正式回放统一使用已封存的折外矩阵、测试预测和分折记录。重新拟合七种目标、每种三个种子，计入三个种子先平均分数再分配的结果以及历史对照。运行 `src/commit.py blind` 后，在复制测试复核值之前检查 [31 项锁定文件](config/sealed.sha256)，其中包括逐条分配、模型权重和分析代码。
4. 随后才把 `raw/test_labels.csv` 复制到临时工作目录。重算查询命中、历史反馈对照、配对重采样、梯度及分配核验和并列敏感性。除了与机器负载有关的 `cost.csv`，逐文件按字节比对 `results` 目录。成功行是 `All non-timing results match`。
5. 查看[决策](Decision.md)、[方法](Method.md)、[测试汇总](results/test_scores.csv)和[各批净变化](results/increment.csv)。本轮已有 [从头拟合记录](logs/replay.log)和[补充并列检查后的回放记录](logs/recheck.log)。

## 可重复性限制

基础树重新拟合产生微小浮点差异。主方法、普通回归、全部排列、随机排列及原混合基线的配对和三元组不变。弱对照 `own_residual` 在测试中改变 8 个选择。对每批固定每条边的三元组，枚举全部 720 个指派，将距最优分数不超过 10⁻¹⁰ 的解均计为并列。该对照 26 批中 22 批有并列，按封存选择命中 130 份，最不利及最有利的并列结果为 117 和 134 份。[敏感性明细](results/tie_sensitivity.csv)

`config/screen.sha256`、`config/design.sha256` 和 `config/sealed.sha256` 是分阶段本地存证，无法替代外部可信时间戳。首次解封时用过 `src/commit.py release`，归档已经含有复核值，回放不需要再次解封。独立测试的 936 条材料自本次起属于已使用样本。历史源码扫描需完整项目目录，归档中已保留[检索记录](raw/history.json)与[命中片段](raw/history_hits.csv)。

[冻结源码核验](logs/frozen.log)和 [R2 核验](logs/release2.log)涉及原项目文件。归档 SHA256 只覆盖包内文件，不涵盖外部网页、环境及完整项目。本轮未变更原有验收标准。
