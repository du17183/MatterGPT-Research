# 复现说明

## 冻结结果校验

在研究根目录执行 `sha256sum -c SHA256SUMS`。同一 SHA 文件以相对路径记录。静态协议校验另见 `manifests/protocol.sha256`，实际物理声部的源码和样本输入均记录在 `manifests/execution_inputs.sha256`。运行之前的附录有各自 SHA。公开镜像另有 `PUBLIC_SHA256SUMS`；本地原始数据使用授权的历史数据位置及其 SHA。

## CPU 重放环境

P96 的项目运行环境使用 Python 3.10，指定 P96 原 ShA 锁以及 SLICES v4.0.2、SciPy 1.15.3、NumPy 2.2.6、CPU Torch 2.9 / NequIP 0.17.1。C0/C2 生成的输入来自 P116 归档，三份模型权重只做身份核验。没有使用 CUDA。P96 CPU NequIP S/L 的预编译文件用原路径身份核验后放进独立临时缓存，实际精修使用 S，P0 为历史归档。

## 重跑与复算

本地复制代码到新的结果目录，保持在同一 experiments 目录层级，并重新引用历史资产。不要在既有原始输出根目录复跑 `prepare` 或 `execute`。新根目录需包含 `src`、`raw`、`manifests`、`logs`、四个阶段目录及复现资产。命令在新根目录执行。

```bash
bash src/env.sh src/campaign.py prepare
bash src/env.sh src/audit.py
bash src/env.sh src/campaign.py execute
bash src/env.sh src/profile_prepare.py
bash src/env.sh src/cold.py
bash src/env.sh src/analyze.py
bash src/env.sh src/robustness.py
bash src/env.sh src/deliver.py
bash src/env.sh src/figures.py
```

CPU 主程读取经锁定的 12/32 个历史目标，只执行冻结的 P96 重建。由于新环境共享负载，配对时间应重新测量。预算档根据当次 Pilot 冻结，禁止按新正式结果反查档位。实际流水线未运行，已给定的服务时间表可以作为复算的直接输入。公开镜像中的图表 CSV 可复算汇总和重新制图；完全重建需要原始结构身份、评价权重及许可资产。

[环境](../P407_evidence_audit_and_protocol/P407_Environment_Manifest.md) · [协议](../P407_evidence_audit_and_protocol/P407_Experiment_Protocol.md) · [验收](P410_GO_STOP_Decision.md)
