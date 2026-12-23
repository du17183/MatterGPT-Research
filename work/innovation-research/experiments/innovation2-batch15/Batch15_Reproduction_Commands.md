# Batch15 复现、依赖与完整性

## 离线结果校验

从项目根目录进入 outputs，或直接在本轮目录执行最后两行。需 Python 3.10 以上，禁止 -O。

```bash
cd outputs
sha256sum -c Innovation2_Batch15.tar.gz.sha256
dest=$(mktemp -d)
tar -xzf Innovation2_Batch15.tar.gz -C "$dest"
cd "$dest/innovation2-batch15"
sha256sum --quiet -c Batch15_SHA256SUMS
python3 -B src/validate.py
```

`validate.py` 仅用标准库，从 60 次冷时、原始池、B3 回执、E3、D4 与代理属性逐项复算，不调用 GPU。末行 PASS 指文件与裁决一致。根清单包含本批除清单自身以外的全部普通文件。工作者运行时对外部模型和存储库的符号链接以 `results/external_links.csv` 清点，压缩包不跟随链接。原始日志中保留了研究机路径，离线复算使用相对路径。

## 工作区原始证据

原研究位置为 `work/innovation-research/experiments/innovation2-batch15`。同级 `innovation2-batch14` 中的代码、数据和八份冻结权重是本批的直接依赖。联合存档需保留 Batch14 原包。原项目还提供已恢复的外部权重、R2、CPU/GPU 环境、旧评估器、P65、P111、W48、W41、Q01、Q09、Batch12 和 Batch13 等。未再分发这些外部资产。

```bash
cd work/innovation-research/experiments/innovation2-batch15
(cd ../innovation2-batch14 && sha256sum --quiet -c Batch14_SHA256SUMS config/*.sha256)
sha256sum --quiet -c config/prepanel.sha256 config/before_live.sha256
```

## 不训练、不生成的复算

推荐在项目中创建同级副本，避免覆盖原测量。以下复算使用旧轨迹和本轮日志，不读取真实目标几何选择组成，不启动 B3。

```bash
set -eo pipefail
base=$PWD
scratch=$(mktemp -d ../replay-b15-XXXXXXXX)
cp -r src config data results "$scratch/"
mkdir -p "$scratch/logs"
cp logs/schedule.log "$scratch/logs/"
ln -s "$base/raw" "$scratch/raw"
cd "$scratch"
source ../../../../slices-inverse-generation/.rebuild_local/activate-cpu.sh
export MPLCONFIGDIR="$PWD/logs/cpu-mpl" PYTHONDONTWRITEBYTECODE=1
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
python -Bu src/audit.py
python -Bu src/nll.py
python -Bu src/coverage.py
python -Bu src/sensitivity.py
bash src/analysis.sh
python -B src/tables.py
```

`src/audit.py` 核对训练记录与输入，`nll.py` 评分，`coverage.py` 读已复现的 33 帧图状态，`sensitivity.py` 汇总旧校准和末步度数。`analysis.sh` 依次执行冷时审计、跨臂 E3 双向比较、组成配对 bootstrap、损失分解、原始语法器重放和独立裁决。归档的外部链接位置与新机器不同，不影响统计。精确字节比较需同版本运行时，软件或平台数值差应单列。

## 原始研究执行命令

下列为实验记录，**没有安排再次执行**。完整重建应在保留原目录层次的独立工作区执行，保证 2026-12-14 的历史清单快照和本批目录名相同。历史目录发生变化可能改变排除结果。保留已封存的 config、src、data 清单和基准结果以供比对。若重建原始采样，目标副本的 raw 下不应有本轮新面板记录，logs 下不应有旧 schedule.log。不得为得到更好结果重复抽样。

```bash
set -eo pipefail
source ../../../../slices-inverse-generation/.rebuild_local/activate-cpu.sh
export PYTHONDONTWRITEBYTECODE=1 MPLCONFIGDIR="$PWD/logs/cpu-mpl"
python -Bu src/audit.py
python -Bu src/nll.py
python -Bu src/history15.py
bash src/recover.sh
sha256sum --quiet -c config/prepanel.sha256
python -Bu src/panel.py
python -Bu src/coverage.py
sha256sum --quiet -c config/before_live.sha256
bash src/live15.sh
python -Bu src/sensitivity.py
bash src/analysis.sh
python -B src/tables.py
```

- `recover.sh` 只在 4090 重建原训练批次随机索引，按旧采样种子和完全相同的 Batch14 采样器回放 A3/A3m/A2，记录中间状态。它不训练或申请 B3。输出是 `raw/training-ids-*.npy` 和 `raw/trace-*.npz`。
- `panel.py` 先从历史对照结果计算投影，再按原始数据集抽取不同的组成。`config/prepanel.sha256` 锁定抽样、难度、校准及护栏。`config/before_live.sha256` 进一步锁定名单、调度、主要审计和 Batch14 引用。
- `live15.sh` 调用 W48 auto、Batch14 原 `live.py`，固定六路和三槽。第 21 次运行有完整输出后外层退出码 143。检查该臂全部回执后重新调用同一脚本，自动跳过已完成的 21 次，从第 22 次继续。原因 UNKNOWN。脚本遇部分输出会停止。最终以 schedule.log 和 schedule.txt 字节相等、60 份互异总回执及逐槽验证排除重复计费。
- `raw/live-块-种子序号-方法-generate` 有所有候选账本、模型身份和生成时间。相邻去掉 `-generate` 的目录有三槽队列、实际工作者回执、结构文件、代理评价和 D4。只有未完成重构的池没有 D4。`results` 保存按提议、槽、池、组成、块、种子、分层等粒度的结果。`results/effects.csv` 质量率差使用百分点，relative_unique_pct 和 time_effects 使用相对百分数，distance 和 graph_unique 分别为距离差与每池图数差。置信区间是探索性配对重抽结果。
