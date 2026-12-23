# 独立生成质量

FP32 CPU、256 个组成、8 个原请求及 3 个 D4 槽/组；标准化由冻结 C2、P96、P0、ALIGNN、E3、D4 决定。下面为 B3 相对 B1，按组成配对 bootstrap 20,000 次，14 项 Bonferroni 同时区间。结构距离用相对差，其他差值用百分点。原请求失败保留分母，连续误差仅适用于有限有效代理。

| 层级/指标 | BPE 均值 | N07 均值 | N07−BPE | 同时 95% CI | 过门 |
| --- | ---: | ---: | ---: | --- | --- |
| RAW/valid | 0.89160 | 0.87695 | -1.46pp | [-4.90pp, +2.02pp] | False |
| D4/valid | 0.99609 | 0.98437 | -1.17pp | [-2.99pp, +0.13pp] | False |
| D4/eform_hit | 0.85937 | 0.83854 | -2.08pp | [-5.73pp, +1.43pp] | False |
| D4/gap_hit | 0.80338 | 0.79687 | -0.65pp | [-4.04pp, +2.73pp] | False |
| D4/joint | 0.70703 | 0.69401 | -1.30pp | [-5.47pp, +2.99pp] | False |
| D4/unique_ratio | 0.87630 | 0.88411 | +0.78pp | [-2.21pp, +3.65pp] | False |
| D4/geometry | 0.06889 | 0.07259 | +5.37% | [-11.28%, +25.35%] | False |

共 0/7 过门，0 项区间上界仍低于门槛。其余按不确定处理。系统参照 B0 仅有形成能作为条件，带隙是评价参考。B2 为短预算诊断。正式等训练实际时间 B4 无结果，任何条件下都不能据此宣布主要 Gate2 PASS。

[完整统计](P159D_generation_quality/quality_cpu/Paired_Quality.csv) · [失败](P159D_generation_quality/quality_cpu/Failure_C2_Rows.csv) · [分层](P159D_generation_quality/quality_cpu/Stratified_Descriptive_Quality.csv)。
