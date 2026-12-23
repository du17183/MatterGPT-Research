# 存储边界

Git 只携带代码、许可、配置、索引和选定证据。没有 LFS 指针或本轮新增上传的大型模型。GitHub 对普通 Git 超过 50 MiB 的对象发出警告，超过 100 MiB 时阻止上传，见[文件限制](https://docs.github.com/en/repositories/working-with-files/managing-large-files/about-large-files-on-github)。[LFS 计费规则](https://docs.github.com/en/billing/concepts/product-billing/git-lfs)列出的个人 Free/Pro 标准包含额度为存储与带宽各 10 GiB。当前授权无法读取账户实际余量，本轮未启用 LFS、采购或其他网盘。

[模型和二进制](../checkpoints/MODEL_MANIFEST.csv)与[数据](../data/DATASET_MANIFEST.csv)记录相对路径、来源、字节数、散列与恢复方法。数据表优先列出不小于 1,000,000 字节的文件、已有压缩包和部分数据根目录下的表。逐文件的百万级 CIF、日志、论文和其他小文件按私有清单恢复。目录级 [Project Inventory](../Project_Inventory.csv) 是筛选阶段的聚合表，实际在线文件以 SHA256SUMS 为准。

本地锚点为个人 Documents/Codex/MatterGPT_Backup_20261223。**首选 files.pack 加 offsets.csv、hashes.csv、links.csv 与 CONTENT_SHA256SUMS**。解包程序按路径选取对象并核对每个 SHA256。清单中 container 名描述分层 tar 的归属，分层副本仅在有相应校验记录时可用。本机只有同一文件系统可用于本次数据备份，separate_disk=NO。原目录误删可以恢复，磁盘损坏无法靠这份本地副本恢复。请保留全部伴随索引。
