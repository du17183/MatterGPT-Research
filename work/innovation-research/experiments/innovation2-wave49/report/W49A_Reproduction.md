# W49-A　复查与复现

预注册提交 dfca929a3939653c9916858a8d843f8dc7c8a7b9。请从 work/innovation-research/experiments/innovation2-wave49 执行。初始封存包含运行器、名册、设计、外部冻结组件清单。后续新增分析、事故记录及归档脚本，以最终 SHA256SUMS 为准。实验只验证两因素归因。未训练、未开发在线优化器，未更改正式系统门槛。

## 从归档独立复核

```bash
sha256sum --quiet -c SHA256SUMS
python3 -B src/crosscheck.py
python3 -B src/verify49.py
```

这两段 Python 代码只需标准库，不执行 GPU 生成或重构。它们直接读取启动时钟、原始队列、各池决策和记录，独立检查提议数、计费槽、逐条选择与完整吞吐，并用第二份纯 Python 实现从原始时钟重算效应和双侧检验。派生 CSV 可在副本内重写。运行记录内保留本机外部资源引用，归档不重新分发权重、环境或数据集。[引用路径](references.tsv)

## 工程内完整复算

```bash
sha256sum --quiet -c config/pre.sha256
sha256sum --quiet -c config/inputs.sha256
(cd ../innovation2-wave48 && sha256sum --quiet -c SHA256SUMS)
(cd ../../../../outputs/thesis-r2 && sha256sum -c RELEASE_SHA256SUMS)
bash src/replay49.sh
```

包含历史校准、求解摘要、一致性、统计区间、敏感性和报告表格，需兄弟目录及冻结 CPU 环境。主脚本为 [replay49.sh](../src/replay49.sh)。W49-A 归档由 release49.sh 生成。src/package.sh 是预注册时保留的 W48 旧模板，本轮未使用。

|数据或程序|用途|
|---|---|
|[protocol.json](../config/protocol.json)、[原始预注册](../src/preregister.md)|执行顺序、预算、计时、统计与后续决策|
|[roster.csv](../raw/roster.csv)、[live-seal.json](../config/live-seal.json)|组成、种子、权重、样本独立性|
|[series.log](../logs/series.log)、[中断记录](../logs/controller.log)|原始串行运行日志、两处中断说明|
|[independent.csv](../raw/independent.csv)、[独立复算](../src/crosscheck.py)|原始时钟、提议数、各臂实际 B3 与交付|
|[audit.py](../src/audit.py)、[slots.csv](../raw/slots.csv)|槽级轨迹、评价预算和 CIF 散列|
|[effects49.py](../src/effects49.py)、[effects.json](../raw/effects.json)|分层重抽样、符号翻转、Holm 校正及归因|
|[sensitivity.py](../src/sensitivity.py)、[剔除中断](../raw/incident_sensitivity.json)|顺序、面板、窗口诊断|

## 完整硬件复跑

仅在确需新测时执行。必须另建同层空目录，不覆盖已有名册和结果。下列示例严格复用名册和原权重，复跑属于重测。初次抽样代码 seal.py 会随历史名单变化，不用于重测。运行需要本机 RTX 4090、原三套环境和原绝对源路径。

```bash
set -eu
dst=../innovation2-wave49-replication
mkdir "$dst"
mkdir "$dst/raw" "$dst/logs" "$dst/report"
cp -a src config "$dst/"
cp raw/independence.json "$dst/raw/"
cd "$dst"
source ../../../../slices-inverse-generation/.rebuild_local/activate-cpu.sh
sha256sum --quiet -c config/pre.sha256
set -o pipefail
python -Bu src/run.py 2>&1 | tee -a logs/series.log
python -B src/audit.py --full
python -B src/crosscheck.py
python -B src/effects49.py
```

中断标签和评审文字只适用于原实测，不能挪用到一轮全新运行。每臂单独超时 180 秒，计时包含冷启动至最后交付，任务间隔不计。每次实际计算只启动一次。启动脚本和父进程各有记录，控制进程两次收到终止信号，第二份独立时钟不依赖缺失的外壳耗时行。
