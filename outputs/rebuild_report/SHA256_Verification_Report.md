# SHA256 和资产身份

| 范围 | 本机结果 |
| --- | --- |
| 冻结 Git | `new-server-rebuild-20261210-v2` 与 HEAD 相符，Git 对象校验通过 |
| P445 发布清单 | 527/527 |
| 历史公开清单 | 10,464/10,464，在对应历史提交 `f93d9223c2d263cb257c3cc195eb6a59a8af155e` 核对 |
| 公开 Release | 权重 4/4 附件、CIF 与封存 3/3 附件，发布摘要和清单一致。成员级检查为 1,901 项 CIF 归档文件和 7 份历史封存清单 |
| 私有基础 Release | 6/6 附件。官方验证器读回 24,553 个原文件通过 |
| 私有补档 Release | 21/21 附件。官方验证器检查 14 个包中的成员路径、类型和 SHA256 |
| R2 Release | 5/5 附件。完整论文包内 181/181 成员通过 |
| 冻结运行源与模型 | 源闭包 79/79，九个冻结模型映射 9/9 |
| 原服务器路径重建 | 两批私有包合并保留 78,414 个路径，包含 78,381 个原始路径和验证元数据。16 个重复路径内容相同，冲突为零 |

文件大小、实际 SHA256、来源和本地提取位置见 [恢复资产清单](Recovery_Asset_Manifest.csv)。原始包留在项目内。历史封存清单的成员记录作为身份依据，已归档原文件按其对应的实际包核验。

[基础成员校验](evidence/private-base-members.log) · [补档成员校验](evidence/private-supplement-members.log) · [公开成员校验](evidence/public-archive-members.log) · [论文成员校验](evidence/thesis-member-sha256.log)
