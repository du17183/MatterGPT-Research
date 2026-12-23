# 复现三维匹配预筛实验

在恢复项目根目录中执行。只用 CPU，依赖 Linux、GCC 13.3、Python 3.10.22、pymatgen 2025.6.14、NumPy 2.2.6 与 SciPy 1.15.3。使用本机编译得到的共享库，包内仅含源码。

```bash
set -eo pipefail
source slices-inverse-generation/.rebuild_local/activate-cpu.sh
work="$PWD/work/innovation-research/experiments/innovation2-e3-certificate"
cd "$work"
sha256sum --quiet -c SHA256SUMS
bash replay.sh check
bash replay.sh full
```

若已解压，将 `work` 改为解压目录。两个模式都会编译 C++ 并在全新的临时目录运行，原始记录只读。第一行打印临时位置。`check` 使用原计时文件，复核版本、行列式、结构一致性、压力测试和额外回退。`full` 重新测量原生上界、算法运行时间和置信区间，逐个核对匹配状态。不自动启动 Batch15、B3 或 GPU。重测时间会浮动，原始计时文件哈希仅在现有包内核验。重跑产生的带时间记录在临时目录独立校验。若重测可行性不达标，将如实停止。

## 数据来源及条件

- `raw/b14_*` 和 `raw/q01_*` 包括每对几何哈希、三维输入、来源位置和各池样本数。配对在同一目标内进行。B14 固定选择四个对照组，应用既有 Batch15 跨组审计协议。没有因匹配结果删去样本。只读几何文件来自项目内的历史重构，原始路径相对 `experiments`。复现用包内副本，无须原来 GPU 设备。
- [采集程序](src/collect.py)从原项目生成上面的输入，若需要重新采集，应在同级工作副本内执行。`src/history.py` 仅用于原项目源码审计，依赖已有历史目录和 Batch16 索引。二者均不参与压缩包内的计算复现。
- [初筛协议](config/plan.json)与[实际执行的基底延迟协议](config/metric_plan.json)先后记录了两个不同计算阶段的假设。前一阶段的质心筛查仅计成本上界。后一阶段通过机会筛查后实现，在计时开始前冻结代码与压力用例。SHA256 为本机记录，未作第三方登记。
- [本机环境](raw/runtime.json)与[关键库文件哈希](raw/versions.json)限定实验版本。`src/domain.py` 核实当前输入上的适用条件。不要把本原型直接用于未验证的任意结构、混占位、异常输入或不同版本。对于没有落在支持域内的任务，沿用未改动的原匹配流程。
- 运行固定在一个允许的逻辑 CPU 上。各臂重新从相同的哈希对象载入，重置 matcher 的 LRU 缓存，配对顺序采用 151225 种子，第二轮逆序，第三轮重排。原生 `fit` 只做直接校验。A–F 各三轮，每轮保存按目标用时和布尔序列摘要。Q01 重复结构的比较直接复用，不把同一对算成多次独立测量。
- 效应为每轮 $100(1-T_F/T_X)$ 的中位数。95% 区间按目标对各轮时长共同重采样 10,000 次，保留同一目标的配对关系。区间使用每目标的小计，整臂效应使用全臂计时，因此会出现少量计时边界差。它不包含跨机器、进程启动或不同数据选择的方差。

## 证据表

| 内容 | Batch14 | Q01 |
|---|---|---|
| 两方向的预期结果 | [主表](results/b14_expected.csv) | [主表](results/q01_expected.csv) |
| 第一阶段成本 | [账本](results/b14_upper.csv) | [账本](results/q01_upper.csv) |
| 度量和恢复成本 | [分结构](results/b14_metric.csv) | [分结构](results/q01_metric.csv) |
| 三轮计时 | [各方法](results/b14_trials.csv) | [各方法](results/q01_trials.csv) |
| 配对结果 | [各基线](results/b14_effects.csv) | [各基线](results/q01_effects.csv) |
| 每个组成的耗时 | [明细](results/b14_per_target.csv) | [明细](results/q01_per_target.csv) |
| 方向一致性 | [核验](results/b14_consistency.csv) | [核验](results/q01_consistency.csv) |
| 额外的回退 | [58 次](results/b14_extra.csv) | [21 次](results/q01_extra.csv) |
| 判定 | [主判定](results/pilot_gate.json) | [敏感性](results/sensitivity_gate.json) |

[单独的系统计时机会估算](results/system_context.csv) · [压力测试](results/stress.csv) · [编译筛查内核](src/filter.cpp) · [实验实现](src/paths.py) · [配对计时与统计](src/bench.py) · [SHA256](SHA256SUMS)
