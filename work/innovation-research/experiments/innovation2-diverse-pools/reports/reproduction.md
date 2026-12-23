# 候选去重解码的复现命令

在新机恢复工作区的根目录执行。实验复用冻结模型、C2、SLICES 和 P96/B3。运行次序已经封存，同一张 RTX 4090 上串行执行。两轮的独立组成来自此前未使用的 JARVIS-DFT 3D 2021 条目，同已有实验和可核验的训练分割按约化组成排除重合。[JARVIS 数据来源](https://pages.nist.gov/jarvis/databases/)

```bash
base="$PWD/work/innovation-research/experiments"
exp="$base/innovation2-diverse-pools"
python3 -B "$exp/src/run_plan.py" development.json development
python3 -B "$exp/src/run_plan.py" independent.json independent
python3 -B "$exp/src/audit.py" development
python3 -B "$exp/src/audit.py" independent
python3 -B "$exp/src/check_c2.py" independent --require-full
python3 -B "$exp/src/report.py"

axis="$base/innovation2-periodic-quotient-routing"
python3 -B "$axis/src/run_plan.py" independent.json independent
python3 -B "$axis/src/audit.py" independent
python3 -B "$axis/src/check_c2.py" independent --require-full
```

每个候选组在生成目录的 `proposal-ledger/` 中保留全部六条提议、C2 状态、原生标志、商图分量、绕行秩、路由槽位及随机带指纹。仅三条原生检查后的提议进入 B3 槽，指标累计真实候选的重构、P0、ALIGNN 和 D4 输出。启动至最后一次 D4 的壁钟包含未入选的提议。

[主方案](diverse-decoding.md) · [候选筛选历史证据](../raw/archived-duplicate-screen.json)
