# W48 复算与复跑

所有命令从 work/innovation-research/experiments/innovation2-wave48 运行。预注册提交为 32b332090f348cf639d65a852c1b0c637219bff1。提交锁定了运行与计时、名册、顺序、配置、预算和 CPU 先导记录的散列。后续分析程序、敏感性复核与文字是运行期和运行后的产物。未改变已封存的执行代码。

## 原始证据验证

```bash
sha256sum --quiet -c SHA256SUMS
sha256sum --quiet -c config/pre.sha256
sha256sum --quiet -c config/inputs.sha256
(cd ../innovation2-i11-factorial && sha256sum --quiet -c SHA256SUMS)
(cd ../../../../outputs/thesis-r2 && sha256sum -c RELEASE_SHA256SUMS)
```

首行检查本包普通文件，符号链接的路径和目标列于 [references.tsv](references.tsv)。其余需要原工程、模型和解释器。外部受限资产只保留引用，未打入模型权重、网站数据源或其他项目副本。各批输入与结论来自本机历史文件及本批实测记录。

## 无 GPU 复算

压缩包内使用 Python 3 标准库可直接运行下面命令。该程序从原始队列、生成提议和 D4 的 selected_unique、delivered 字段重新核对所有运行的目标、采样种子、预算、冷启动起点、交付总量和时钟无交叠。程序会重写派生副本 raw/independent_check.json，原始运行目录不变。

```bash
python3 -B src/crosscheck.py
```

下列完整复算命令需同层历史工程和本机冻结环境，写入派生表，建议在实验副本中执行。不会运行生成、重构或训练。

```bash
bash src/replay.sh
```

|程序|核对内容|
|---|---|
|[history.py](../src/history.py)|原有 132 次时钟、两轮正式分组、D 的二选一代价与 54 条 C 校准输入|
|[audit.py](../src/audit.py)、[metrics.py](../src/metrics.py)|逐臂设备与权重散列、工作进程、筛查、物理轨迹、CIF、E3、代理值和 D4|
|[crosscheck.py](../src/crosscheck.py)|独立统计时钟、分母、组成和采样记录|
|[analysis48.py](../src/analysis48.py)|新组合对照、配对收益、跨负载共享位置、整面板重抽样|
|[bounds.py](../src/bounds.py)|末槽时间与条件上界|
|[robustness.py](../src/robustness.py)|事后检查运行顺序、去掉单一组成面板及符号翻转|
|[report48.py](../src/report48.py)、[explore.py](../src/explore.py)|从表格生成 W48-D 和本地交互页|

## 同一名单重新测量

以下为真实复跑方案，仅留作复现实验记录。复跑使用新的同级目录，不覆盖原回执。完整保留名册、策略和两张先导表。[初始抽样](../src/seal48.py) 和 [独立性检查](../src/independence.py) 会受到后来新增历史清单影响，复跑不再抽样。重复使用同一名单的计时不能当作新的独立持出实验。

```bash
set -eu
dst=../innovation2-wave48-replication
mkdir "$dst"
cp -a src config "$dst/"
mkdir "$dst/raw" "$dst/report" "$dst/logs"
cp raw/p0-control.json raw/independence.json "$dst/raw/"
cd "$dst"
source ../../../../slices-inverse-generation/.rebuild_local/activate-cpu.sh
sha256sum --quiet -c config/pre.sha256
python -Bu src/run.py >>logs/series.log 2>&1
bash src/replay.sh
```

[封存计划](../config/protocol.json) 指定串行 90 次冷启动，每臂超时 180 秒。已记录的运行不重试。ARM 名称和五条路径见 [强基线说明](W48C_Strong_Baselines.md)。[运行日志](../logs/series.log) 同时保留 shell 墙钟和流水线时间，后者用于正式分母。主机需要 RTX 4090、三个原有虚拟环境及指定 CPU 核。复制目录时须保留相对层级和配置内的本机绝对源路径。

先导 CPU 微测可单独在新的同级实验副本运行。将覆盖该副本 raw/p0-control.json 的计时字段，所以应与封存 GPU 计划的复跑目录分开。样本取自旧开发日志，只有评分，无新重构。

```bash
source ../../../../slices-inverse-generation/.rebuild_local/activate-cpu.sh
export MPLCONFIGDIR="$PWD/raw/mpl"
python -Bu src/energy_audit.py >logs/energy.log 2>&1
```

验收依据只取观察到的端到端数据和配对结果。历史复算、CPU 预测诊断、跨负载验证三类数据互不拼接。
