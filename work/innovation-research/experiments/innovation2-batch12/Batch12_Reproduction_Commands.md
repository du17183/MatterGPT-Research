# Batch12 复核与复现

在原工作区进入 work/innovation-research/experiments/innovation2-batch12。归档含相对目录、全部本轮源码、输入清单、三个随机初始状态、逐组分数、失败记录、两套划分及原始日志。外部历史代码、原始权重和原始 CIF 库按本机原目录与许可引用，不再分发。复算历史需相邻历史实验目录。独立解压可以直接验证主校验清单。

## 只读验证

```bash
sha256sum --quiet -c Batch12_SHA256SUMS
sha256sum --quiet -c config/preprobe.sha256 config/size.sha256 config/frozen.sha256
(cd ../innovation2-q09 && sha256sum --quiet -c reports/EVIDENCE_SHA256SUMS)
python3 -B src/verify.py
```

## 重新计算

在保持相同目录结构的工作区副本中操作，避免覆盖封存证据。配置依赖旧 Q09、W41、Wave8、Wave1、P62、P63、P104、P105、P251–255 及本机两个虚拟环境。保留原有 config/roster 文件和 live-seal.json。src/roster.py 是最初封存名单的来源，使用实时历史暴露，历史变化时不重新抽选。src/history.py 也依赖扫描时已有的目录。所有脚本在 Batch12 目录下调用。

```bash
set -euo pipefail
source ../../../../slices-inverse-generation/.rebuild_local/activate-cpu.sh
export MPLCONFIGDIR="$PWD/raw/mpl"
python -B src/history.py
python -Bu src/dataset.py
python -Bu src/recheck.py
python -Bu src/warnings_by_view.py
python -B src/objectives.py
python -B src/analyze.py
python -B src/quarantine.py
python -B src/verify.py
```

原生解析器会写出日志，回放的返回布尔值与内部告警分别留存。重新计算的筛选数据依赖历史快照。原编译环境的确定性计算仅在同一硬件软件栈核验。src/analyze.py 读取历史数表和匹配记录，不启动生成。未提供重新训练旧目标的脚本，以免误把前置 STOP 当成已获放行。

## GPU 第零步复核

初始检查对应 config/preprobe.sha256。第一次非确定性尝试的逐位断言失败，源码和日志归入 logs/probe_attempt1*，旧预检散列 config/attempt1.sha256 仅用于查错。正式诊断保留逐位断言。第二次附加检查的输入包含第一次成功结果的运行耗时，在副本复跑时需先验证归档输入，再仅更新副本中的诊断结果散列。

```bash
unset CUDA_VISIBLE_DEVICES NVIDIA_VISIBLE_DEVICES
sha256sum --quiet -c config/preprobe.sha256 config/size.sha256
bash src/probe.sh
sha256sum src/size_control.py config/size_control.md raw/gpu_diagnostic.json >config/size.sha256
bash src/control.sh
python -B src/quarantine.py
python -B src/verify.py
```

脚本以模型初始状态为核验对象。weights/init-9301.pt 是同容量随机初始化，绝对不能当作原始训练模型。两次成功执行的模型摘要、耗时和 GPU 峰值在 raw/gpu_diagnostic.json 与 raw/size_diagnostic.json 中。若同一模型初始权重不一致，脚本会停止。没有生成 CIF、训练曲线或本批新模型成绩。
