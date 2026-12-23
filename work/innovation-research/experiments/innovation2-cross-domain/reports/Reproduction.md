# 跨领域筛选复现

从 MatterGPT 工作区根目录运行。复用恢复环境里的 Python，设置空 CUDA 可见设备。程序读取 Q01 原始 E3/D4 集合收据、Q07 候选归因、历史固定与六候选臂的计时收据，以及 Q09 的已认证 CIF 重编码资料。本轮对子集做新的 CPU 原生 SLICES 检查，模型和重构均不执行。

```bash
exp=work/innovation-research/experiments/innovation2-cross-domain
env CUDA_VISIBLE_DEVICES= OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 \
  slices-inverse-generation/.venv-gpu/bin/python -B "$exp/src/screen.py"
(cd "$exp" && sha256sum -c reports/SHA256SUMS)
(cd outputs/thesis-r2 && sha256sum -c RELEASE_SHA256SUMS)
```

[统计脚本](../src/screen.py) · [逐候选与逐组结果](../raw/cpu-screen.json) · [50 项文献筛选](Algorithm_Map_50.md) · [综合报告](Cross_Domain_Decision.md)
