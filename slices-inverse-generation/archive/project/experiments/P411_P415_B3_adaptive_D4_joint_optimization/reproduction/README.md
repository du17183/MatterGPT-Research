# P411–P415 复现与核查

开发材料来自 P410 的 32 个正式目标、三份冻结检查点及同请求的 C0/C2 批次。CIF 和评价收据以 SHA 对齐。P395、P406、P410 和 P116 来源核对见 `manifests/historical_source_registry.csv`。P414 保留预注册的策略持出名单和冻结门，正式端点保持封存。

## 核查封存

从本实验目录执行。公开镜像使用 `sha256sum -c PUBLIC_SHA256SUMS` 核对发表文件。

```bash
sha256sum -c --quiet SHA256SUMS
sha256sum -c --quiet manifests/prereg.sha256 manifests/development_rules.sha256
sha256sum -c --quiet manifests/R4_coverage_addendum.sha256 manifests/holdout_gate.sha256 manifests/policy_holdout_targets.sha256
python3 reproduction/check_delivery.py
```

## CPU 重放

下列命令会重写实验输出，应在同项目 `experiments/` 下的独立工作副本运行。复制封存的预注册与来源表，以同样方式定位冻结历史档案、P111 选择器和 P38 特征支持文件，按顺序执行。

```bash
bash src/env.sh src/data.py development
bash src/env.sh src/oracle.py
bash src/env.sh src/analysis.py
bash src/env.sh src/r4_audit.py
bash src/env.sh reproduction/verify_and_snapshot.py
bash src/env.sh src/deliver.py
bash src/env.sh src/figures.py
```

`data.py` 中的结构匹配与 `verify_and_snapshot.py` 的 48,960 子集验证均使用历史结构。CPU 编排的即时墙钟和截止附近的计数可能因重新计时变化。预算重放先使用同一资源合同，再由实际历史服务记录推进完成事件。原始结果、差异和失败日志一并保存。P414 放行配置为 `admitted=false`。真实重建支持脚本单独存档供后续获得准入时使用。

## 原始证据索引

| 文件 | 用途 |
| --- | --- |
| `P411_reconstruction_redundancy_oracle/P411_Candidate_Pool_Manifest.csv` | 开发候选原始 SLICES、条件、关联 ID、端点状态、模型与耗时 |
| `raw/development_pools.json` | 见前特征与重建结果，供开发重放 |
| `raw/development_matches.json` | E3 匹配与几何距离核查 |
| `raw/development_trajectories.json` | 策略逐池比较、完成和跳过候选 |
| `raw/resource_events/` | 每个截止预算的排队、完成和扣减轨迹 |
| `raw/CIF_snapshot_manifest.csv` 与 `raw/endpoint_cif/` | 原始 CIF 字节与逐请求 SHA 映射 |
| `raw/oof_predictions.json` 与 `manifests/predictor_coefficients.json` | 折外预测和成本/质量预测器参数 |
| `manifests/budget_replay_event_parity.csv` | 89/90 个截止计数同值及一项差异 |
| `manifests/R4_source_coverage.csv` 与 `raw/R4_partial_policy_trajectories.json` | 首批置信度覆盖和探索性同子集比较 |
