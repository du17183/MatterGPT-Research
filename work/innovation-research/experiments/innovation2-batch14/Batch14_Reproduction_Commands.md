# Batch14 校验与复现

## 归档离线复算

从工作区根目录执行。若已经进入 `work/innovation-research/experiments/innovation2-batch14`，可直接执行最后两行。

```bash
cd outputs
sha256sum -c Innovation2_Batch14.tar.gz.sha256
dest=$(mktemp -d)
tar -xzf Innovation2_Batch14.tar.gz -C "$dest"
cd "$dest/innovation2-batch14"
sha256sum --quiet -c Batch14_SHA256SUMS
python3 -B src/validate.py
```

`validate.py` 只用 Python 标准库。它从原始日志重新计算交付、属性命中、距离与冷时，核对模型、输入和 CIF 摘要并判定门槛，预期末行为 PASS、864、862、A1g、146、STOP。PASS 是证据一致性检查通过。该步骤无训练、无新生成和重构。

## 原工作区 CPU 统计回放

```bash
cd work/innovation-research/experiments/innovation2-batch14
sha256sum --quiet -c config/frozen.sha256 config/before_training.sha256 config/live.sha256 config/checkpoints.sha256 config/upstream.sha256
bash src/replay.sh
```

`replay.sh` 新建同级 `replay-b14-XXXXXXXX`，只读引用测量、训练数据和权重，禁止可见 GPU。先独立复算，再执行 `evaluate.py`、`replay.py`、`diagnose.py`、`subgroups.py`。最终按字节比较结果表，仅排除宿主符号链接定位表。原机已通过，见 `logs/verify-replay.log`。此流程加载已冻结 CPU 解释器、原始 SLICES 和 C2、同级历史模块。原生回放仅验证记录文本。`diagnose.py` 对训练好的模型做条件打分，未生成新候选。

## 数据和机制前置复现

以下为独立复现实验记录，未执行追加研究。运行需要原项目布局以及 Batch12、Batch13、Q01 的 JARVIS 压缩包、Q09、历史配置、P 系列、W41 和 W48 等依赖。为使历史曝光排除与原运行一致，使用 2026-12-14 的研究目录快照，并在独立副本中保持当前目录名。不要覆盖交付包。

```bash
# 进入原项目副本的 experiments/innovation2-batch14
set -eo pipefail
(cd ../innovation2-batch12 && sha256sum --quiet -c Batch12_SHA256SUMS)
(cd ../innovation2-batch13 && sha256sum --quiet -c Batch13_SHA256SUMS)
source ../../../../slices-inverse-generation/.rebuild_local/activate-cpu.sh
export CUDA_VISIBLE_DEVICES="" NVIDIA_VISIBLE_DEVICES=""
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
export MPLCONFIGDIR="$PWD/raw/mpl"
python -Bu src/history.py
python -Bu src/prepare.py
python -Bu src/roster.py
python -Bu src/check.py
sha256sum --quiet -c config/before_training.sha256
```

`prepare.py` 使用 10 个 CPU 进程。结果依赖上游版本和平台，若历史目录新增实验，检索范围和组成排除会改变。数据或清单不符需单列为不同复现。当前包中 `data/clean.csv` 是完整 19,229 来源行号、摘要及划分，`data/samples.npz` 是实际 4,000+256 图张量。检查 `config/roster_manifest.json` 的外部数据源 SHA 和 24 个条件。预先锁定的开发规则保存在 `protocol.json` 和 `prelaunch.md`。

## GPU 原实验命令

以下仅记录重建路径，未设自动重跑或续训。若将来复现，应在独立新目录运行，保持本次实验权重只读。以下从原主目录进入，使用现有训练输入和封存协议，无需重新构造条件。要求原工作区的 RTX 4090 和所列 CPU 亲和性。新训练会产生自己的耗时和权重清单。不同环境下权重摘要与冷时不保证相同。

```bash
set -eo pipefail
original=$PWD
scratch=$(mktemp -d ../reproduce-b14-XXXXXXXX)
cp -r src config data "$scratch/"
cd "$scratch"
mkdir -p logs models raw
cp "$original/raw/cpu.json" raw/
sha256sum --quiet -c config/before_training.sha256 config/frozen.sha256
unset CUDA_VISIBLE_DEVICES NVIDIA_VISIBLE_DEVICES
bash src/train.sh
source ../../../../slices-inverse-generation/.rebuild_local/activate-cpu.sh
python -B src/lock.py
sha256sum models/*.pt raw/train-*.json >config/checkpoints.sha256
sha256sum --quiet -c config/live.sha256
bash src/panel.sh
python -B src/evaluate.py
python -B src/replay.py
python -B src/diagnose.py
python -B src/subgroups.py
python3 -B src/validate.py
```

`train.sh` 和 `train.py` 具有约 12 小时超时限制，固定 4×2 次、每次 4,800 更新。`lock.py` 核对权重、主干初始化、样本顺序并生成轮换表。`panel.sh` 启动实际六臂配对和无 B3 的验证集步数探针，已完成记录会跳过，主臂部分写入会中止。`live.py` 只把组成、预设计量与形成能送给生成器，后台原生进程及 C2 全文重放。图臂 tape_sha 标识随机源、种子、通道和步数的描述符，不是随机张量内容哈希。

## 文件定位和依赖

- `raw/train-*`、`raw/curve-*`、`models/*.pt`、`logs/train.log` 保存训练与验证轨迹、八份新权重和计时。`raw/gpu.json` 与 `logs/before_training.txt` 保存硬件记录。
- `raw/live-块-种子序号-臂-generate/proposal-ledger` 保存全部提议。相邻同名去掉 `-generate` 的目录保存每次冷启动、工作者和各池数据。`pool_*/draw-*/receipt.json` 为 B3 回执。`pools.json`、`pipeline_result.json`、`metric_receipt.json` 为属性、去重、交付与错误检查。`raw/step-*` 是验证步数试验。
- `results` 下的 proposals、slots、pools、blocks、seeds、summary 六级 CSV 可相互核对。配对区间在 paired.csv，数量、合理率与属性用百分点，rate 为相对百分比，distance 用原单位。胜平负栏仅对 unique 定义。每个池只重构三个槽，未重构候选不存在真实三维标签。
- `config/frozen.sha256` 为冻结资产及 R2 等 39 项，`config/before_training.sha256` 为训练前 21 项，`config/live.sha256` 为主评测代码和计划 11 项，`config/checkpoints.sha256` 为权重和训练回执 16 项。另附 `config/upstream.sha256` 记录收尾时核对的 21 个上游来源和直接依赖。外部文件需原工作区复核。`Batch14_SHA256SUMS` 只覆盖本目录普通文件，不含自己。归档不跟随或打包现场的 180 条外部符号链接，位置另存 `results/external_links.csv`。沿用原项目依赖及许可，未复制外部评估器权重、旧 checkpoint、历史第三方源码或论文。
