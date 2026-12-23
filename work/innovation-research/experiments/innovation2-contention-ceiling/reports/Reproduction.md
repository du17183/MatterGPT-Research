# 固定阶段并发实验复现

从恢复工作区执行。RTX 4090 与冻结 B3 的本地工作进程需要可用。用同一 4090、CPU 绑定和恢复环境逐臂执行。静态容量配置与两轮反序均已封存；测试时不要并行启动两臂。已完成的收据会被安全跳过，未完成臂应保留原始日志后重试。

```bash
exp="$PWD/work/innovation-research/experiments/innovation2-contention-ceiling"
(cd "$exp" && sha256sum -c config/SEALED_SHA256SUMS && sha256sum -c config/ANALYSIS_SHA256SUMS)
python3 -B "$exp/src/run_plan.py" r1.json r1
python3 -B "$exp/src/run_plan.py" r2.json r2
source slices-inverse-generation/.rebuild_local/activate-cpu.sh
python -B "$exp/src/check_c2_seeds.py"
python -B "$exp/src/analyze.py"
python -B "$exp/src/report.py"
```

每个运行目录保留实际 GPU 生成、原生候选、B3 收据、GFN‑FF 探针、属性代理、E3/D4 和墙钟。组内候选固定通过三槽 RTX 4090 冷生成实现，逐字段与配对运行核对。六个 B3 工作进程都在冷进程中启动。静态派发将组成池和槽号映射到固定 CPU 核，因此同一候选在任意臂都使用同一核心。阶段限制只在派发队列与 GFN‑FF helper 入口施加。阶段探针包在冻结 B3 调用周围，参数、函数体和结果不变。

主比较用两轮合计时间。跨轮核验先用一轮冻结选择再在反序的另一轮复验。频率和 CPU 压力是辅助遥测，不能单独从相关性断言争用来源。

[封存协议](../config/protocol.md) · [冷进程原始数据](../raw) · [统计与调度实验脚本](../src) · [证据校验清单](EVIDENCE_SHA256SUMS)
