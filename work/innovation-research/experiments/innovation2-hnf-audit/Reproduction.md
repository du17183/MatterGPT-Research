# CPU 复现说明

在新目录复现，脚本不回写原始研究数据。使用本机冻结的 Python 3.10.22、pymatgen 2025.6.14、NumPy 2.2.6、SciPy 1.15.3 和 g++ 13.3。操作系统和 CPU 记录在 [runtime.log](logs/runtime.log)。运行前核对 pymatgen 源码哈希，版本相同而源码不同也会停下。

## 从项目目录运行

```bash
cd /PROJECT_ROOT
source slices-inverse-generation/.rebuild_local/activate-cpu.sh
cd work/innovation-research/experiments/innovation2-hnf-audit
sha256sum --quiet -c SHA256SUMS
bash replay.sh check
```

若从压缩包复现，在激活相同环境后进入解压得到的 innovation2-hnf-audit 目录，执行最后两条命令。三种模式都创建并打印临时目录。原始存档只读，无需重新访问 JARVIS、生成器或重构器。

| 命令 | 操作 |
|---|---|
| `bash replay.sh check` | 重编译、核验全部计时块的输出摘要、重做 504 次结构测试，并从逐目标记录重新计算区间、分解与统计表。核对输出文件字节。 |
| `bash replay.sh deep` | 在 check 之外重建四份原生方向标签、逐结构约化与热缓存对照、Python/C++ 算子结果、825 个内核测试及实测操作计数。已执行，见[独立复算日志](logs/deep_replay.log)。 |
| `bash replay.sh full` | 全部重做并产生新计时，包括主实验、补充消融、旧版桥接、串行复测和热缓存微基准。各面板依次运行，默认固定到进程允许的第一个逻辑核。墙钟和区间会随环境浮动。 |

## 逐层追溯

- [计划](config/plan.json)和 [起始哈希](config/start.sha256)记录范围、样本和上轮源码。[来源筛选](src/catalog.py)与[构建脚本](src/collect.py)说明如何用相邻历史实验目录恢复面板。后两者需要本项目完整归档，日常复现直接用包内的 raw 数据。Batch15 逐文件在构建时核对归档哈希，结构 JSON 聚合保存，文件拆分时不应将重新序列化的字节哈希误作原哈希。外部哈希使用排序后的结构字典。
- [数据清单](config/collected.sha256)和[主实验封存](config/protocol.sha256)覆盖原始数据、原生标签、核心代码。补充对照另有 supplement、bridge、confirm 哈希。parent 保留上一轮用到的源码、计时与哈希，previous.sha256 对应完整上轮目录，包内复核所需子集。
- [主实验](src/bench.py)、[关闭预检](src/bypass.py)、[历史桥接](src/bridge.py)、[串行复测](src/confirm.py)分别写入 results 下各面板的 trials、bypass、bridge 和 serial 文件。detail 后缀为逐目标纳秒记录。rep 是计时轮次，seq 是轮内顺序。主表 n 指活跃桶数，Batch15 的统计簇数为 48。未被上轮 Record 记录的统计字段在兼容表中填 0，应按 oldD 的 primitive_call 与 hnf_certificate 读取原生回退与预筛计数，不得用该行的 built=0 推断没有构造。
- [参考标签](src/refs.py)与[逐结构复核](src/diagnostic.py)保留方向、热缓存和逐例原始证据。diagnostic_initial.py 只保存最初发现缓存差异时的版本，正式复现用 diagnostic.py。[统计脚本](src/stats.py)、[补充统计](src/extras.py)和[结果校验](src/check.py)共同核对逐轮输出。
- 主面板计时日志见 [内部](logs/internal.log)、[外部](logs/external.log)。[热缓存微基准](logs/kernel.log)单独计量，未计入主结果。所有对比均在 CPU 执行，未经 GPU 计时外推。

[研究决策](Decision.md) · [验证范围](Validation.md) · [数学依据](Method.md) · [归因分析](Attribution.md)
