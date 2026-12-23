# P443 远端与 Git 历史

GitHub API 确认 du17183/slices-inverse-generation 为 public，默认分支 main。起始 main 与本地发布副本同指 c403070bdf7a74f31661208fa394252f04914884。执行 remote -v、status、fetch、branch -vv、log，起始比较为 0 ahead / 0 behind，未见未解决索引冲突。原实验根是档案目录，发布操作用独立 Git 副本。

| 实验 | GitHub 提交 | 从 GitHub 读取的根树 |
| --- | --- | --- |
| P407–P410 | f92be3542a98739ceadcb738fdd12737eea72977 | d0fbba973ec72b83d544775abaa909439ffca8d4 |
| P411–P415 | 880fd8574b86a9cd0e5d9e6b15cb5247a61faae0 | 840ddc8d825c7532676ac61cc520048b5bfd90aa |
| P438–P442 | c403070bdf7a74f31661208fa394252f04914884 | 2f8030f4f66c6712a040676696463ee745ff47f8 |

从真实基线克隆读取 26,297 个路径，25,651 个去重 Blob，逐个计算字节 SHA256。基线中无 LFS 指针，无子模块项。此前有公开授权的三个冻结权重用 GitHub Releases 储存，实际重新下载通过 SHA256。P416–P437 在基线缺整目录，本轮独立补齐 B01–B20 的可公开证据。

对比把同路径等字节、脱敏或重定位的档案副本、外部依赖及普通排除分开。盘点包含项目内实验、源码、数据清单、运行缓存与检查点。原项目之外的早期同系列记录按已有 GitHub archive/early 与历史登记表引用，其外部本地源目录未等同纳入该项目根的文件分母。
