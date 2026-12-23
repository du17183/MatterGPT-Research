# P225 数据与基线

P195 v4.0.2 双属性 AR step3000 是本轮统一起点。冻结 SHA256 11b05527f4438ef111a6754b725e60a7fab49f664ee66de55364b838281aab2f。v4.0.2 源码 HEAD 为 94ef8e079b69c37138159805e3c701b8df87a5d7。183 词、415 上下文、318,720 参数。冷启动时见过 P195 Train，历史 Validation 用于模型监测。已知结构属性来源为 CDVAE 发布的 MP20 CSV。原 DFT task ID 和修正未逐条验证。

| 分区 | 记录 | 组成 |
|---|---|---|
| Train | 19508 | 17678 |
| Validation | 2368 | 2161 |
| Discovery | 1033 | 969 |
| Independent | 1020 | 934 |

比较面板排除 400 个已知旧组成及 493 个目标对。组成互斥阻断相同结构等价类跨集。保留 CIF SHA 与原周期元组 SHA，未将元组散列冒充全 E2 等价 ID。Discovery 和 Independent 各锁定 12 个目标；实际只用 Discovery。独立性结论限已审计旧清单与 checkpoint 已知暴露。P146 Final 未访问。

冻结 C2 回放 1096 个实际训练/验证例和 145579 个 Token，合法集违规 0。B0 原生、B1 原生+C2、B2 固定 B1 池 + D4（D2 同池）、B3 等 Token MLE、B4 同参数位置对照。正式 B5 等墙钟未运行，本轮先验证同候选数。固定 P96、P0、ALIGNN 的身份及源文件。E3 去重是目标池内口径，Novel 对应冻结训练库。生成属性均为代理。

[冻结身份](input_locks.json) · [评价锁](../../P216_P220_ar_fixed_k2/manifests/frozen_eval_lock.json) · [历史报告 SHA](historical_evidence_sha256.csv)
