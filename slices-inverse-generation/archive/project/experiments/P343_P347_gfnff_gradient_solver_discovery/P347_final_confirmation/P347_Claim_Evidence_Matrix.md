# 可引用证据

| 命题 | 直接证据 | 限定 |
|---|---|---|
| 独立 GFN 单点存在解析能量梯度联合 ABI | [源码](P347_Energy_Gradient_Interface.md) · [27 个方向核对](../P343_gfnff_source_audit/P343_Vendor_Singlepoint_Final.csv) | 3 个实际 CIF，stock 物理入口，仅接口探针 |
| 49,853 次 Stage2 评价来自差分 | [归因](../P344_numerical_gradient_profiling/P344_Convergence_Profile.csv) · [live](../P344_numerical_gradient_profiling/P344_Live_FG_Reconciliation.csv) | 其中多数是不同 xo 扰动；49 个完全精确重复经旧缓存实际命中 |
| 主要耗时在数值差分，而线搜索 FG 与其嵌套 | [原始剖析](P347_LBFGSB_Convergence_Analysis.md) | 6 live probe 的 97.34% 是插桩 Stage2，不能当作全 P96 |
| 现有 P6 解析梯度已很便宜 | [局部基线](../P346_twenty_direction_pilots/P346_Common_Baselines.csv) · [AD](../P346_twenty_direction_pilots/P346_P6_Autodiff_Control.csv) | 本板中位 0.2148 ms，现成 P6 全 AD 中位 1.0327 ms；端点已另核对 |
| N01 减少一轴的原生扰动 | [公式](../P345_twenty_algorithm_directions/P345_20_Algorithm_Definitions.md) · [实跑](../P346_twenty_direction_pilots/P346_Paired_Effects.csv) | 总 F 13,844 对 D01 13,026；梯度和轨迹会变化，不能代替严格端点结果 |
| 第二创新点未通过 | [裁决](P347_GO_STOP_Decision.md) | 64 个样本未执行；没有作 DFT 物理质量结论 |
