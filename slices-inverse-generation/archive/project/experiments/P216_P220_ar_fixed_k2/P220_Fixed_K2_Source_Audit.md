# MatterGen Fixed-K2 冻结实现

【已直接核查】C0 在目标磁密度 0.1 上使用 atomic、pos、cell 三字段 CFG=2，全程 1000 级。C1 代码先独立跑一遍 C0 以认证恢复，再从同一初始状态和 RNG 走至完成 400 级后，保存全图张量、条件与随机状态。独立 C0 和分支入口重放的 C0 要求原子序号、坐标和晶胞逐位相同。部署无需独立复现额外 C0。

```text
batch0, rng0
  └─ C0 级 0–399 → CP400(batch, RNG)
      ├─ clone + restore → CFG 2.0 至末级 → C0
      ├─ clone + restore → GPulse 级 400–499 三字段 1.9 → 2.0 至末级
      └─ clone + restore → PPulse 级 400–499 仅 pos 1.9 → 2.0 至末级
          → CHGNet 磁密度代理误差 + MatterSim 质量 → SAFE-A → 分支或精确 C0
```

K=2 指两个额外后缀，候选总数三。扩散状态和恢复时的噪声流相同，分支改变引导强度，目标属性标签保持 0.1。共享 400 级后，三条各 600 级，部署 2 × (400+3×600)=4400 逻辑 score，C0 为 2000，每级含 Corrector 和 Predictor。联合 CFG 不将 c/u 重复计作两个逻辑 score。C1 原始采集三种分配器加独立 C0 复现，11200 score/种子，与部署成本分别登记。各部署组还包含 3 次 CHGNet 和 3 次 MatterSim 候选评价。源码证据见 [confirmatory_sampler.py](../../../mattergen_v1_thesis_final/thesis_release/innovation1/method/confirmatory_sampler.py#L134)、[run_confirmation_generation.py](../../../mattergen_v1_thesis_final/thesis_release/innovation1/method/run_confirmation_generation.py) 和 [field_decoupled_cfg.py](../../../mattergen_v1_thesis_final/mattergen/diffusion/sampling/field_decoupled_cfg.py#L98)。

SAFE-A 要求属性代理误差至少改善 1e-6、有条件的评价有效性和 Stable 不劣于 C0、两边 E-hull 有限且候选至多增加 0.01 eV/atom。合格候选按误差、策略 ID、排名排序，空集回退 C0。MaxF 与 RMSD 未参与选择。评价使用了参与选择的代理。见 [归档选择器](../../../mattergen_v1_thesis_final/thesis_release/innovation1/method/analyze_confirmation.py#L44)。

| C1-128 指标 | C0 | Fixed-K2 |
|---|---:|---:|
| CHGNet 代理 MAE | 0.03479644 | 0.02633236 |
| E-hull | 0.1042963 | 0.0811350 |
| Stable | 58.59% | 70.31% |
| Novel | 71.09% | 65.63% |
| Unique | 99.22% | 100% |
| NUS | 32.81% | 37.50% |
| Validity | 100% | 100% |
| MaxF | 0.385927 | 0.358976 |
| RMSD | 0.075983 | 0.067294 |
| 采纳分支 | 0/128 | 53/128 |
| 回退 C0 | 128/128 | 75/128 |

MAE 降 24.32%，绝对改善的配对 95% CI [0.005817, 0.011391]。冻结的 Linear-K2 在 C1 未通过继续门，后 128 个 C2 注册种子未执行。Formal256 是独立的 RC-NFGD 力反馈确认队列。本轮将这三件事分别归档。[C1 紧凑表](../../../mattergen_v1_thesis_final/thesis_release/innovation1/results/c1_metrics.csv) · [C1 继续门](../../../mattergen_v1_thesis_final/thesis_release/innovation1/results/c1_continuation_decision.json) · [Formal256](../../../mattergen_v1_thesis_final/thesis_release/innovation2/README.md)

search_baseline 的另一批 128 种子上，C0、独立 Best-of-2、Fixed-K2 代理 MAE 分别为 .0376232、.0280966、.0295063。Fixed-K2 减独立重抽 +.001410，95% CI 约 [−.0021,+.0050]，两臂为 4400 和 4000 score。该队列不能支持脉冲优于严格等预算重抽。见 [配对核查](../../../mattergen_v1/research/fixed_k2_vs_reroll_20261111/full_report.md)。

模型 SHA、大小和源码归档校验对照见 [完整校验收据](manifests/mattergen_frozen_receipt.json)。
