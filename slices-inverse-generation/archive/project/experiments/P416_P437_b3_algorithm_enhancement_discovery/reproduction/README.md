# P416–P437 复现

CPU 环境沿用冻结项目的 `environment/.venv`，从本实验根目录运行。启动器默认屏蔽 CUDA，并将模型缓存和临时目录限制在本实验。首轮数据由冻结 P338 真实 Stage 2 输入构建，4 个压缩输入同时保存在 `manifests/frozen_inputs/`。参照和候选同用 P406 的 `native_original` 扰动目标。完整试验通过 `P437_FULL=1` 固定为 P410 驱动，候选仅替换其 `Kernel` 对象的局部实现。

## 只读核验

```bash
python3 -B reproduction/verify.py
sha256sum -c --quiet SHA256SUMS
```

## 重新测量

运行前复制到同一项目下新的独立实验目录。以下命令写出新的结果。真 P96 依赖本地已冻结的 CPU NequIP 权重与外部物理目标工具。两条模板级别的重放不调用 NequIP，不生成 CIF。完整配对由原 P96 单独生成 CIF 和收敛收据。

```bash
python3 -B src/registry.py
bash reproduction/env.sh src/workbench.py
bash reproduction/env.sh src/fd_pilots.py
bash reproduction/env.sh src/system_pilots.py
P437_FULL=1 bash reproduction/env.sh src/full_campaign.py development original,metric_scalar,numpy,broadcast
bash reproduction/env.sh src/full_gate.py development
```

开发命令采用已准入的 B16。比较臂为原 B3、逐行套用同一度量计算、常量复用的向量化预处理、每批从原式重算常量的 NumPy 预处理。只有 `full_development_gate.json` 中列出了通过的候选，才允许以独立名单执行确认。确认不从旧 P406、P410、P415 持出结果中选参数。

## 统计与运行单位

- `manifests/objective_states/input_verification.csv` 列出状态、参考差分成本、边界占比与支路变化。梯度误差以分支内解析式与高精度数值核对，连续算术参考不对分支断点提供保证。
- `P417` 至 `P436` 的 `Results.csv` 中区分局部目标、故障注入、调度、阶段终点和复用旧证据。每种 FD 的 1,500 上限含完整 FG 预留，表内明确保存了实际使用量；外部参考的评价另计。
- `full/development/paired_receipts.csv` 是每请求/算法/物理预算模式的结果，逐请求目录含 JSON、gzip 轨迹和输出 CIF。过程 RSS 是各已预热 worker 的进程峰值。完整时间含该次重建所用 CPU 过程及模型单点，缓存准备与子进程启动另记。
- `full/development/effects.csv` 报告按组成配对的整体时间比例与 20,000 次 Bootstrap 区间。CIF、梯度、目标、停止、物理评价量与逐位轨迹分别留存。任何微基准都不纳入整程端点数和 GPU·h。
- B14 第一次的历史数组哈希不合合同，修复是读回冻结格式，原失败与原始输出在 B14 私有目录。

本机冷启动重试的输入保持原环境。若重现包扫描超时，可按 `manifests/cpu_import_mirror_source.json` 对同一 Transformers 源实施临时逐文件校验副本，设置 `P437_IMPORT_MIRROR` 后调用完整入口。已校验范围包括 2,240 个文件、52,124,225 字节。不可改动冻结 NequIP 模型、安装环境或依赖版本。冷启动与开发名单的失败、修订和封存见 `manifests/cold_start_audit.md` 与 `manifests/development_roster_addendum.md`。
