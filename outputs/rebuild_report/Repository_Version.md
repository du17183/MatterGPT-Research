# 冻结项目版本

| 项目 | 核验结果 |
| --- | --- |
| Git origin | `https://github.com/du17183/slices-inverse-generation.git` |
| 冻结标签 | `new-server-rebuild-20261210-v2` |
| 完整提交 | `2d6997998dbd9abfc72d74a716874d48c7a516f9` |
| 本地检出 | Detached HEAD，标签和 HEAD 完全一致 |
| 跟踪文件数 | 26,768 |
| Git 对象 | `git fsck --strict --no-dangling` 通过 |
| P445 发布清单 | 527/527 SHA256 通过 |
| 旧版全量清单 | 在 `f93d9223c2d263cb257c3cc195eb6a59a8af155e` 的独立快照上 10,464/10,464 通过。该清单在新标签的工作树上有 48 项历史版本差异。 |

实际 Git 状态与校验记录见 [仓库记录](evidence/repository.txt)、[发布身份核验](evidence/public-identity.txt)和[旧清单差异](evidence/historical-root-sha256.log)。

源码与配置位置按冻结版本的 `docs/new_server_rebuild.md`、`docs/project_reconstruction_20261210.md` 和 `P444_Core_Code_Audit.csv` 核对。项目根的 `.rebuild_local/` 是独立适配目录，由本地 Git 排除规则管理。
