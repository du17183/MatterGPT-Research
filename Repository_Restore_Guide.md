# 从空目录恢复

## 只需代码、图表和离线复算

~~~bash
git clone --branch v1.0-thesis-archive https://github.com/du17183/MatterGPT-Research.git restored-research
cd restored-research
python3 scripts/verify_tree.py
python3 -I scripts/recheck.py
~~~

使用已获授权的个人账户。需要修改时在克隆中创建自己的工作分支。随后按[环境](docs/environment_setup.md)和[复算](docs/reproduction_guide.md)运行 CPU 复验。

## 恢复含原始数据的另一个工作区

本机备份根目录为个人 Documents/Codex/MatterGPT_Backup_20261223。复制到新主机时保持私有权限。先验证完整性，再解包到**不存在**的空白目标。原目录和私有数据不要放进公开仓库。

~~~bash
D="$HOME/Documents/Codex/MatterGPT_Backup_20261223"
(cd "$D" && sha256sum -c CONTENT_SHA256SUMS)
python3 scripts/restore_pack.py "$D" "$HOME/mattergpt-recovered" --links
~~~

若只需主权重，在另一新目录使用 --prefix slices-inverse-generation/local_runs/run-fetch-resumed/assets/weights。程序对每个对象复算散列，发现同名文件拒绝覆盖。只自动建立能验证的内部符号链接，其他链接查 links.csv。hashes.csv 给出原文件名、大小、SHA256、权限。该对象库不含虚拟环境和 Git 对象，单独装包或使用归档的离线依赖。核对[权重](docs/model_checkpoints.md)与[数据来源](docs/dataset_guide.md)。

旧历史从 [Git 清单](Git_History_Inventory.md)选择 bundle，例如 git clone "$D/bundles/git00.bundle" recovered-git00。Git 工作树中未提交的试验文件以恢复出的快照为准。两套上游稀疏库从原地址取固定提交。个人论文及模板副本在 school 和恢复后的 outputs。不要直接将旧环境的绝对路径、软链接、私有配置或脚本写回系统。恢复原项目只用于单机研究，线上发布另做权限核对。

[范围和缺口](Missing_Assets.md) · [磁盘与大文件](docs/LARGE_FILES.md) · [研究总览](docs/research_overview.md)
