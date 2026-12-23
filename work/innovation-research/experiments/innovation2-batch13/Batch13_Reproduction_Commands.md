# Batch13　复现与校验

## 离线验证

在原工作区进入 `work/innovation-research/experiments/innovation2-batch13`。归档解压后同样在此目录执行。第一条检查交付文件完整性，第二条只使用 Python 标准库复算记录数量、整数矩阵见证、回执重叠、冷启动运行和预算结论。

```bash
sha256sum --quiet -c Batch13_SHA256SUMS
python3 -B src/validate.py
```

`validate.py` 末行应为 PASS。完整复现依赖原工作区的历史归档、CPU 环境、MP-20 CSV、冻结库及同级实验目录。交付包保留本轮源码、统计输入、三视图证据及回执明细和哈希。未另行分发外部 CIF 库、旧权重、R2 或第三方程序。

## 原工作区全量 CPU 回放

```bash
bash src/replay.sh
```

脚本在 experiments 下创建唯一的 replay-b13- 开头的相邻目录，避免覆盖原测量。首先验证上游文件、Batch12 全清单及直接输入，随后加载 `slices-inverse-generation/.rebuild_local/activate-cpu.sh`。CUDA 和 NVIDIA 设备均设为空，每进程 BLAS/OMP 单线程。不同阶段最多 10 个 CPU 进程，读池阶段用 10 个线程，计时阶段单进程。没有生成或优化调用。结束后按字节比对确定性统计结果，CPU 时间和机器环境只作复测，不要求逐位一致。新增外部历史目录、变更文件或依赖版本可能改变检索范围与原生日志。

## 运行顺序与输入

| 脚本 | 结果 |
|---|---|
| `base13.py` | 从已核查原文件用 AST 载入指定函数，保留旧算子，避免导入实验主程序 |
| `sources.py` | 对齐 Batch12 的 views、native_replay、numerical_flags 与 quarantine。Q09 原 CIF 重编码，三视图逆置换与多重集、原生求基、精确零空间、证书、建邻敏感性，输出 `raw/sources.jsonl` |
| `ledger.py` | 读取历史队列、提议、B3 receipt、pools 和 pipeline_result，保留 `raw/ledger.csv`、`raw/inputs.sha256`、`raw/sequences.json`、`data/pool_scope.csv` |
| `endpoints.py` | 将 17,093 个输入按文本去重。C2、native、旧路由与 P74/P96 精确诊断，输出 `data/graphs.csv` |
| `analyze.py` | 分母对账、按输入和槽逐条匹配、冷启动与 CPU 账、来源影响、备用文本计数，输出 data 下各表 |
| `cross.py` | 用历史 P102 在全部 60,000 条来源表示和全部去重生成文本独立计算 Smith 因子。对满格告警生成序列出具证书 |
| `profile13.py` | Q01 单核微基准，预热、固定乱序种子 1300–1306、七轮。原始纳秒及摊销列见 `data/cpu.csv`，机器信息见 `raw/machine.json` |
| `deadlines.py` | 逐边检查可能触发的原生通过文本及 1,131 个未通过事件，记录最早命中边。零代表无触发。只计算已完成三元组 |
| `supplement.py` | 回核每个 ledger_row 的提议和种子，保存未通过原生输入、隔离来源原始视图及上游清单 |
| `search.py` | 扫描可访问历史源码、协议、报告与结果表，导出主题计数、散列、行号和示例片段 |
| `validate.py` | 离线重算关键决策数量、乘回单位阵，并按原始哈希检查同批 six、rawsix 对应关系 |

`ledger_row` 从 2 开始，首行是字段名。`native` 表示该行历史原生标记，`slot` 是队列是否占槽，`receipt` 只计原生通过且已核同输入的直接执行。`d4` 记录 ID 在 selected_ids 内，未通过时不得当成合理交付。`solver` 只表示 B3 的 stages 非空。`sha` 取原始有序文本 UTF-8 的 SHA256。`data/graphs.csv` 的 left 含可用于 EOS 的剩余位置。`data/attribution.csv` 中三字符列按文本读，保留前导零。日志见 `logs/`。

可从实验目录分别复核本机的历史输入。配置清单有 39 个冻结路径、34 个补充路径，队列清单有 100,934 个哈希条目，按对账路径引用。

```bash
sha256sum --quiet -c config/frozen.sha256 config/upstream.sha256
(cd .. && sha256sum --quiet -c innovation2-batch13/raw/inputs.sha256)
(cd ../innovation2-batch12 && sha256sum --quiet -c Batch12_SHA256SUMS)
```

若只查看结果，先读 [决策](Batch13_GO_STOP_Decision.md) 和 [实测分母](data/headroom.csv)。微基准不能取代正式系统性能复验。

## 本次复验记录

已在独立相邻目录完整复跑上述脚本。确定性记录逐字节一致，见 [对比清单](logs/replay_deterministic.log)。复验的 [计时样本](logs/replay_cpu.csv)、[中位数](logs/replay_profile.log)及[验证结果](logs/replay_validation.log)单列保留。两次均为相同历史输入的 CPU 复算，不能当作第二套独立生成样本。
