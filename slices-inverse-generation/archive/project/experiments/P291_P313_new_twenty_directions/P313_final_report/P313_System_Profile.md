# P291 系统 Profile

P195 冻结模型 318,720 参数、183 词表、窗口 415。两支并行，各有一层 96 隐维和四个头。真实 GPU 上按 P107 SlotKV 重放，和全前缀原模型读出最大差 3.81e-06。已在 3 组归档 CPU/GPU 工作负载上计时，合格有效 CIF 全链新采样未开展。

历史 P107 B2 较静态 B0 的生成中位由 25.705 s 变 20.739 s，合理唯一 CIF/min 89.846→93.316。旧模型的 KV 分配 520 MiB，当前 P195 在 B=32 时只有 19.50 MiB，不能把两者合并。无同一次真实任务的逐段内核重叠分解，阶段数值不强制合计为 100%。

| 阶段 | 实测 | 单位 | 口径 | 占比/空项 |
| --- | --- | --- | --- | --- |
| Transformer decode | 1681.214714 | us/batch | P259 same native SlotKV with LM head replaced by identity for this isolated timing | not additive across archived cohorts |
| KV Decode including original head | 1757.060432 | us/batch | P195 warmed forced prefix single step; B1/8/32 | measured scope |
| Dense LM Head | 55.056798 | us/batch | GPU same hidden size 96→183 | 3.13% of matched decode estimate |
| CPU C2 | 5.39907 | us/batch | warmed C2 with same prefix support cache; excludes host-to-GPU | unseparated in end-to-end |
| C2 Cold-ish exact mask all valid rows | 22.605188 | ms total | P268 CPU 2260 row states | archive only |
| Native Sampling | 105.232533 | us/batch | P259 native multinomial + mask/softmax; separate GPU timer | 5.68% of decode+sample envelope |
| KV slab peak | 19.5 | MiB | P195 batch32 two branches 1 block each, horizon 416 FP32 | under 0.1% of one H20 |
| Peak table torch allocated | 61.830078 | MiB | same experiment phase, reserved/driver memory not equated | measured |
| P96 | 101.216 | s | sum of incremental three archived B1 96-request stages | only historical separated stage |
| ALIGNN | 66.635 | s | measured historical campaign total of all arms, B1 stand-alone unavailable | unseparated for B1 |
| D4 | 0.273736 | ms | 12 groups of 4 selections on already evaluated pools, P268 CPU | not complete workflow |

[P108_B2_performance_baseline.md](../../P108_b2_grouped_prefix_drift/reports/P108_B2_performance_baseline.md) · [P291_gpu_profile.csv](../P291_baseline_audit/P291_gpu_profile.csv) · [backbone_gpu.csv](independent/backbone_gpu.csv) · [P268_Generation_Cost_Baseline.csv](../../P268_P290_constrained_generation_second_contribution/P268_baseline_audit/P268_Generation_Cost_Baseline.csv)。
