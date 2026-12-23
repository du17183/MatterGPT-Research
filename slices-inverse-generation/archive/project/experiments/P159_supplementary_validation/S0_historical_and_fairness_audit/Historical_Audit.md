# 历史身份与正确性

P159/P158/P153 三个目录的 SHA 清单共核对 52,272 个条目。归档 B0–B3 与源文件身份见 [historical_audit.json](../manifests/historical_audit.json) 和 [Source_Identity.csv](Source_Identity.csv)。P159 冻结证书登记 24,324 条支持域记录。A0–A5 在同一个冻结 checkpoint 上重放原词转移，CPU 通过 6 类适配检查。

S6 入组在同一已校验 MP-20 发布版 val/test 内，与训练、历史发现和整个 Alexandria B 按组成排除重叠。没有读旧 Final 清单。每个新权重由统计入口逐一重算 SHA256。

故障记录中，第一次历史检查因并行校验尚未完成而触发断言，随后完成一致性核对。该尝试没有分配 CUDA。[排除与配置](../manifests/fresh_screen_receipt.json)
