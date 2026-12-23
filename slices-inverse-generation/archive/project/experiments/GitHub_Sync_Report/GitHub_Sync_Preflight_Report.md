# GitHub 增量发布预检

目标为公开仓库 du17183/slices-inverse-generation，默认分支 main。授权凭据具有 push 能力，已用同一 Git 认证助手做目标分支 dry-run。原始项目目录没有 Git 元数据。使用之前发布工作副本的历史建立独立临时 checkout，并从目标 HTTPS origin 获取分支与标签。发布前本地及 origin/main 的基线均为 f93d9223c2d263cb257c3cc195eb6a59a8af155e，双方领先/落后为 0/0。先前的发布副本状态干净。隔离的本次扫描文件不写回原始项目和先前发布副本。

原公开树有 README、.gitignore、.gitattributes、LICENSE_AUDIT、archive、artifacts、docs、environment、manifests、scripts、src、tests、third_party。既有组件许可继续适用，仓库 API 返回 NOASSERTION，未新增整仓库许可。目标树无 LFS filter 或 LFS 文件，GitHub API 的 workflow 总数为 0。P115 的 Releases 及历史提交继续沿用。

文件逐路径使用 Git blob 和 SHA256 比较。对同路径不同内容，保留远端原路径与原字节，本地版本加内容哈希后缀，或者由公开清单指向已存在的同内容副本。保持 archive/project/experiments 与 archive/early 的结构。论文附录和结果表间的重复内容以公开清单指向同一份公共副本。历史 SHA 原资产摘录与公开增量 SHA 分开。

扫描含指定 P371–P406 六组目录、项目中已知更早实验、相关早期 MatterGPT/SLICES 实验、项目级代码、配置及论文可公开文件。P146 封存数据、临时环境、日志与模型工作缓存、第三方文件、目录快照及未授权数据不展开。P371 的低层原始路径盘点只保留索引、大小和可复核原封存 SHA。大文件、未分发和冲突项的具体决定记录在本地清单。

共享磁盘上的第一次独立 checkout 因历史小文件多而较慢，停止了本次创建的检出进程，切换到临时本地磁盘副本。未清理任何原记录。首轮扫描产生的临时副本另行留存；最终扫描剔除了 P371 高体量原始路径盘点表。

最终增量语法检查数量 {'csv_header': 1773, 'json': 9858, 'jsonl': 236, 'python_ast': 665, 'shell_syntax': 93, 'yaml': 1}。P115 的三项 CPU 测试及完整统计回放通过。B3 的 C 内核编译、预算器 import、严格预算事件重放与 P405 关键计数核对通过。Git diff --check 留存原始和复核日志，冻结代码/补丁的纯排版警告 15 条，语法验证与冻源 SHA 独立。
