# CPU 复现

本机项目根目录为 `/PROJECT_ROOT`。下列命令从项目根目录执行。无需联网或 GPU。原始语料按其使用条款从已恢复的本地项目读取，压缩包只附本轮派生数据及原始输入哈希，不复制两座完整数据库。

```bash
set -eo pipefail
source slices-inverse-generation/.rebuild_local/activate-cpu.sh
export PYTHONDONTWRITEBYTECODE=1
exp="$PWD/work/innovation-research/experiments"
audit="$exp/innovation2-generalization-audit"
(cd "$audit" && sha256sum --quiet -c SHA256SUMS && python -B src/validate.py)
(cd "$exp" && sha256sum --quiet -c "$audit/raw/input.sha256" && sha256sum --quiet -c "$audit/raw/history.sha256")
bash "$audit/replay.sh" "$exp"
```

若只检查解压包，可将 `audit` 改为解压目录，在相同 Python 环境中执行第一条括号内的操作。完整重跑需要 `raw/input.sha256` 指明的 7 份原始资产。历史原文仅供查证，不参与算分。依赖见 [input_audit.json](raw/input_audit.json)，本机 Python 3.10.22、NumPy 2.2.6、SciPy 1.15.3、pymatgen 2025.6.14、spglib 2.7.0。并行程序使用 Linux 的 fork 行为，8 个进程，BLAS 单线程。

重跑脚本建立全新的临时目录，首行打印位置。原始结果只读。它重新解析来源结构和外部面板，核对候选、封存哈希并比较逐槽 3D 匹配、配对统计和诊断。`proposals.json` 只在剔除两个毫秒字段后比较，`support.csv` 为同表字段的汇出且含计时，不做逐字节要求。所有其余结果表逐文件比对。首次重跑见 [replay.log](logs/replay.log)。本次为同一环境、同一数据的可复现性检查。

## 文件索引

| 过程 | 决策输入与代码 | 主要结果 |
|---|---|---|
| 来源核验 | [来源提取](src/sources.py)、[告警定位](src/source_check.py) | [来源结构](raw/templates.json)、[告警](results/source_diagnostics.json) |
| 公式到结构 | [计划](config/plan.json)、[位点分配](src/predict.py)、[评分](src/match.py)、[统计](src/first_stats.py) | [逐候选](results/matches.csv)、[分层](results/first_summary.csv)、[配对差](results/first_pairs.csv) |
| 参考获取 | [计划](config/acquisition.json)、[面板](src/panel.py)、[匹配与选择](src/acquire.py)、[评分](src/external.py)、[统计](src/external_stats.py) | [参考名单](results/acquired.json)、[逐候选](results/external_matches.csv)、[汇总](results/external_summary.csv)、[配对差](results/external_pairs.csv) |
| 跨库补查 | [计划](config/transfer.json)、[固定算法](src/transfer.py)、[统计](src/transfer_stats.py) | [逐候选](results/transfer_matches.csv)、[逐参考库](results/transfer_summary.csv)、[配对差](results/transfer_pairs.csv) |
| 解释与自检 | [归因](src/attribution.py)、[顺序回放](src/certificate.py)、[交叉校验](src/validate.py) | [目标清单](results/attribution.csv)、[交集](results/attribution_summary.csv)、[所需来源](results/exact_reads.csv)、[校验日志](logs/validate.log) |

`target` 的内部整数 ID 对应 `raw/target_identity.json`，外部 ID 直接对应 `raw/external_queries.json`。`donor` 在 `raw/reference_identity.json` 中查找。候选的 `labels` 按来源等价轨道大小降序、代表位点索引升序排列。由 `src/predict.py` 中的 `source_info` 第五个返回值展开到各位点，再套用 `raw/templates.json` 的晶格与坐标。`key` 包含目标和来源，仅供计算缓存，不能作为三维唯一性键。`ONE_DIRECTION` 和 `EMPTY` 均计零。`Random` 行是 8 组均值，胜负统计按目标均值差符号计数，不能直接相减代替净命中差。
