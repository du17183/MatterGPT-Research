# 第 236 项复验命令

在恢复工作区根目录执行。复用冻结 CPU 环境、GPU 环境、B3 和三个权重的原路径。启动各组之前保持 RTX 4090 空闲，各组按封存顺序串行运行。脚本进入一个固定的 CPU 核集合，并保存每条请求的生成、重构、代理与 D4 收据。完成过的目录会被跳过。

```bash
wave="$PWD/work/innovation-research/experiments/innovation2-r3"
python3 -B "$wave/src/run_plan.py" confirmation.json confirm
python3 -B "$wave/src/run_plan.py" confirmation-refined.json refined
python3 -B "$wave/src/run_plan.py" ablation-pilot.json pilot
python3 -B "$wave/src/run_plan.py" ablation.json ablation
python3 -B "$wave/src/run_plan.py" cost-development.json cost-dev
python3 -B "$wave/src/run_plan.py" cost-confirmation.json cost
for phase in confirm refined pilot ablation cost-dev cost; do
    python3 -B "$wave/src/audit.py" "$phase"
done
python3 -B "$wave/src/report.py"
```

成本版通过独立门槛后，成本感知版消融用 `cost-ablation.json cost-ablation` 运行并复核。成本诊断复用了 L、M，独立成绩只来自 N–Q。验收吞吐以合理唯一 CIF 数除以完成最后一次 D4 为止的壁钟时长，D4 选中数单列。消融 T0V1 在原生 CPU 校验进程内生成原 C2 表，并用固化表核对。同步附加组把每池的校验结束作为下一池 GPU 计算的启动条件。

[全部口径](protocol.md) · [成本版口径](cost-method.md) · [逐区组报告](decision.md)
