# 第 236 项固定方案复验

在恢复工作区根目录运行。GPU 冷启动全链串行执行，统一使用冻结 C2、三份冻结权重、原生校验及 P96/B3。过程保留全部候选和失败的请求分母。

```bash
base="$PWD/work/innovation-research/experiments"
exp="$base/innovation2-236-fixed"
python3 -B "$exp/src/run_plan.py" q-diagnostic.json qdiag
python3 -B "$exp/src/run_plan.py" confirmation.json independent
python3 -B "$exp/src/audit.py" qdiag
python3 -B "$exp/src/audit.py" independent
python3 -B "$exp/src/report.py"
```

单独执行 Q 的 CPU 子阶段重放时，激活原 CPU 环境并在 GPU 对照之外运行 `src/inner_probe.py`。重放保留原慢尾请求的核心 2，六任务并发组也复用原同时间首波五条请求。每次重放独立工作目录，在实际 B3 之前通过一个起始门栓对齐启动。微探针记录 `run_gfnff_helper` 运行区间，核验优化轨迹和 CIF，与原 Q 的在线冷启动指标分开。

GPU 测试时的主机压力、核心频率和 GPU 状态记录在 `raw/qdiag-telemetry.jsonl` 与 `raw/independent-telemetry.jsonl`。这些数据按墙钟与 `runtime.json` 的起止时刻对齐。CPU 压力的 avg10 为系统窗口统计，不能当成该方案单独占用的 CPU 时间。

[固定调度复验报告](fixed236.md) · [试验封存与指纹](../config/SEALED_SHA256SUMS) · [C2 掩码融合](../../innovation2-c2-fusion/reports/decoder-prototypes.md) · [Transformer 注意力在线验证](../../innovation2-attention-short/reports/attention-online.md)
