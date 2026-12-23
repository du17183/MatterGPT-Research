# MatterGPT/SLICES 第二创新点筛选

[最终研究报告](reports/Innovation2_Status.md)提供 50 项逐项证据和门槛判断。[I07 方法文档](reports/I07_Method.md)给出模型依赖、缓存复杂度和先例。完整原始日志与生成数据在本机实验目录的 raw 子目录中。

## 复核

在已恢复的 new-server-rebuild-20261210-v2 工作区中，用实验目录的绝对路径运行。该版本加载冻结 seed-9301 权重、SLICES v4.0.2 和 C2。GPU 使用现有 4090 环境。CPU 重建和 P0/ALIGNN/D4 使用恢复项目的环境。复现实验从同一已留存的原始保留组轨迹按边界取前缀。

```bash
# 三个输出目录需使用新名称
bash src/reproduce_i07.sh fixed raw/fixed-replay
bash src/reproduce_i07.sh elastic raw/elastic-replay
bash src/reproduce_i07.sh natural raw/natural-replay

# 在项目 CPU Python 环境中重算本轮报告
python -B src/summarize.py .
python -B src/verify_evidence.py .
python -B src/report_screening.py .
```

- [候选机制和文献登记](config/candidates.tsv)
- [逐项实做和局限](config/assessment.tsv)
- [保留组的预登记](config/memory_confirmation.json)
- [生成计时与 KV 字节汇总](reports/gpu_budget_summary.csv)
- [P96 配对重建抽查](reports/p96_summary.csv)
- [在线交付实测](reports/live_evidence.json)
- [GPU 效果图](reports/I07_KV_Benchmark.png)
- [证据核验](reports/verification.json)

首次保留组运行存在梯度记录差异，鉴别之后以统一推理模式重测。首次在线试验的形成能条件为标量，冻结 D4 使用条件字典。正式报告中的在线结果取自适配修正后的新流程。首次记录留在本机 raw 目录。

归档含代码、登记、可核验的主要生成与重建记录和汇总。冻结依赖、学生权重、编译缓存、可重取的已发表相图文件留在本机工作区。公开相图文件 SHA-256 见其来源记录。当前材料参考子库覆盖有限，完整作者 Alex-20 来源身份仍待认证。
