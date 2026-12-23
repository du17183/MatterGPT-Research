# MatterGPT/SLICES 第二创新点第二轮

- [候选、来源、强对照与指标 051–100](config/051-100.tsv)
- [50 项逐条结果及执行深度](reports/Wave2_Results.md)
- [101/102 的方法、消融、三轮完整结果](reports/Second_Innovation.md)
- [在线原始结果、端点与身份核验](reports/pipeline_audit.json)

101 与 102 为发现首批逐条代理候选之后的推进项。第一创新点 C2、冻结 B3 物理路径和论文 R2 作为已恢复对照。新运行通过独立适配层调用历史代码。未改写原冻结脚本。

使用本机已恢复的 CPU Python 运行以下核验。

```bash
python -B src/audit_pipeline.py .
python -B src/deliver.py .
```

公开 WBM 文件所有使用口径和 SHA 见相应 scope.json。可重取数据包和模型二进制保留在各自来源。两版 WBM 数据下载入口为 Figshare file 64706751 与 71653870，使用发布方公布的 MD5 校验。 [Matbench Discovery 数据登记](https://raw.githubusercontent.com/janosh/matbench-discovery/main/matbench_discovery/data-files.yml)

首轮架构验证没有加载冻结词法路径，第二次 retention 原型混用了 NumPy 与 CUDA 张量操作。二者已修复并按原样本与种子重测。记录完整保存在 raw 中。
