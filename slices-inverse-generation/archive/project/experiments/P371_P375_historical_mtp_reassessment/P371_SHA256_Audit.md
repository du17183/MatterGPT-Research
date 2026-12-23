# 历史输入与新交付完整性

【已直接核查】P45 的 51 项、P86 的 340 项、P88 的 134 项、P89 的 171 项，共 **696/696** 已登记核心源码、配置、报告、选择记录、更新日志和逐请求结果与各自历史 SHA256SUMS 一致。该计数使用文件名规则过滤清单，未涵盖所有模型权重和二进制。[逐件 SHA](evidence/core_sha_verification.csv) · [规则和实现](src/audit_hashes.py)

【已直接核查】P88/P89 的 K2、AdaMTP、FixedCoverage 选步 checkpoint 共 **12/12** 文件完整 SHA 匹配对应 test/configs/cases.json。P45 的 M3、M3K2、M4 的终点均以原身份严格 CPU 验证。P45 step 0 的早期身份文件未供验证，使用已核对的冻结权重和冻结辅助头初始化种子恢复诊断用权重。它们和原存训练产物分别记录。[P88/P89 权重身份](evidence/selected_weight_hashes.csv) · [P45 严格载入记录](evidence/p45_checkpoint_checks.csv) · [首次失败记录](logs/mtp_probe_first.log)

【已直接核查】P370 归档的 **1,879/1,879** 项按其原始 SHA256SUMS 逐一验证一致。[逐项日志](logs/p370_hash_verification.log)

【覆盖边界】文件登记表中 full 对应全文件 SHA，preview 对应所读前缀 SHA。元数据行未计算内容 SHA。封存与未读对象未打开。新交付受 [SHA256SUMS](SHA256SUMS) 与分阶段清单保护，历史文件保持只读。
