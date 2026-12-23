# Q07 复现与原始数据

从恢复工作区执行。CPU 归因读取 Q01 的原始收据，保持原文件位置。CUDA 复验需要可以访问本机 RTX 4090，B3 调度工作进程需要本地进程通信。所有命令在原始封存的组成、权重和随机带上执行。

```bash
exp="$PWD/work/innovation-research/experiments/innovation2-q07"
(cd "$exp" && sha256sum -c config/SEALED_SHA256SUMS && sha256sum -c config/ANALYSIS_SHA256SUMS)
source slices-inverse-generation/.rebuild_local/activate-cpu.sh
export MPLCONFIGDIR="$exp/data/mpl"
python -B "$exp/src/attribute.py"
python -B "$exp/src/diagnostic_stats.py"
python -B "$exp/src/run_plan.py" pilot.json pilot
python -B "$exp/src/complete.py" pilot
taskset -c 17-24 python -B "$exp/src/compare.py" pilot
python -B "$exp/src/resolve_holdout.py"
if [ -f "$exp/config/holdout.json" ]; then
  python -B "$exp/src/run_plan.py" holdout.json holdout
  python -B "$exp/src/complete.py" holdout
  taskset -c 17-24 python -B "$exp/src/compare.py" holdout
fi
python -B "$exp/src/report.py"
```

正式臂存在完整收据后运行器会跳过该臂。若外部中断，保留失败尝试后再重试。同组成的六条候选和三槽计时在 `raw/*-generate` 和对应的计时目录。诊断只执行原先未入选的三条，保存在 `raw/*-complement`。跨三槽的实际 E3/D4 输出、性质值、结构距离和所有三元组收据在 `raw/pool-audit`。

- [完整原始数据目录](../raw)
- [配置、组成和随机带](../config)
- [统计和启动脚本](../src)
- [Q01 源数据](../../innovation2-q01-oracle/raw)
- [证据校验清单](EVIDENCE_SHA256SUMS)
