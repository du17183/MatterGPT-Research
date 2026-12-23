# 复核与复现

工作目录为 `work/innovation-research/experiments/innovation2-i11-rescue`。归档包含本次的代码、参数、诊断、原始运行目录和统计表。按原工程目录结构读取历史源码与环境。权重、JARVIS 数据、冻结重构程序、第三方虚拟环境和整个旧 Batch04 不随本包重新分发。校验包内文件不要求 GPU。

## 只读校验

在实验目录执行。第一份清单覆盖本次归档内的常规文件，第二份额外核对原项目内实际引用的源码、二进制与预注册输入。

```bash
sha256sum --quiet -c SHA256SUMS
sha256sum --quiet -c config/pre.sha256
(cd ../../../../outputs/thesis-r2 && sha256sum -c RELEASE_SHA256SUMS)
```

## 复算统计

可在位于同一 experiments 下的试验包副本中运行。下列命令只读历史及本次原始回执，重写派生表和展示。运行独立性检查时，若同目录出现本研究的重复副本，历史扫描会将其视为先前试验。因此保留原目录名并避免同时放两份。

```bash
source ../../../../slices-inverse-generation/.rebuild_local/activate-cpu.sh
python -B src/independence.py
python -B src/audit_results.py
python -B src/crosscheck.py
python -B src/write_results.py
python -B src/attribution.py
python -B src/robust.py
python -B src/chart.py
```

`raw/blocks.json` 从 Wave1 与 Wave7 的计时和评价函数重算。每个配对块须有已完成的 checked 回执。`raw/differences.json` 比对同预算同种子各臂的槽级签名。`raw/summary.json` 同时记录未通过项目，所有门槛使用未舍入值。HTML 为离线页面，点击不同基线可展开完整表。

## CPU 诊断与选择器

原始记录采用独占写入。再次执行使用同层独立目录，复制 src、.gitignore、config 中的 roster-*.json 与 live-seal.json，建立空的 raw、logs、report、history 和本地 Git。避免覆盖本次任何记录。若验证原策略，请直接用归档的 config/policy.json 和 config/menu.json。若重做校准，计时有噪声，可能产生不同掩码，应另存为新实验。

```bash
source ../../../../slices-inverse-generation/.rebuild_local/activate-cpu.sh
export MPLCONFIGDIR="$PWD/raw/mpl"
bash src/diag.sh 1 observe
for slot in 0 1 2; do bash src/diag.sh "$slot" endpoint; done
python -B src/check_guard.py
bash src/profile.sh trace prior
python -B src/plan.py build
python -Bu src/calibrate.py
python -B src/plan.py select
bash src/profile.sh ordinary auto manual
../../../../slices-inverse-generation/.venv-alignn/bin/python -B src/verify_policy.py
```

最初的封样入口为 `python -B src/seal_rescue.py`。它会去除当时目录中的已见组成。为了重现本次试验，优先使用已封存的名单，不要在历史库已有新记录时重新抽样。诊断阶段只重放旧的弛豫输入，危险 ASE 调用在 10,000 个平移后强制结束。无需故意复现 39 GiB 占用。

## 端到端测量

在同一主机 CUDA、CPU、ALIGNN 三环境已经恢复的前提下运行。若要复现冻结实验，在同层隔离目录复制 src、config 并建立空 raw、logs、report，使用已锁定的预注册清单。仅在独立的新实验中才使用 src/freeze.sh 重新锁定。以下命令会使用真实 RTX 4090 和 B3 资源。不要在已经封存的目录重跑。

```bash
source ../../../../slices-inverse-generation/.rebuild_local/activate-cpu.sh
sha256sum --quiet -c config/pre.sha256
python -Bu src/run.py >>logs/series.log 2>&1
python -B src/audit_results.py
python -B src/crosscheck.py
python -B src/write_results.py
python -B src/attribution.py
python -B src/robust.py
python -B src/chart.py
```

队列按 [封存顺序](../config/protocol.json) 串行执行，每臂调用 `bash src/baseline.sh 组名 方法 种子序号`，限时 180 秒。已有完整回执的臂直接跳过。出现仅部分写入的运行目录则报错停止。应保留失败记录，不能事后重排或挑选数据。完整实验 60 次独立进程冷启，开发 24 次，正式 36 次。每臂每次 8 个组成、24 个计费槽。

归档以同版本冻结源码、相同模型摘要和环境为前提。硬件频率、页缓存和系统负载会改变墙钟时间，未承诺精确复现秒数。
