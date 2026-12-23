# 完整性核验

在实验同级副本执行以下命令。第一项含源码、原始训练输入及样本划分，第二项含候选封存、训练权重和所用上游脚本。打包脚本另行核对上游和 Q 系列清单以及原版 R2 的全部发行文件。

```bash
sha256sum --quiet -c config/pre.sha256
sha256sum --quiet -c config/run.sha256
sha256sum --quiet -c config/archived.sha256
for p in I??; do (cd "$p" && sha256sum --quiet -c SHA256SUMS); done
```

各批完整包独立保存自身 SHA256、源码 Git bundle 以及外部软链接列表，核对脚本见 src/check_archive.py。原始依赖没有打入归档。
* Batch06 机制封存 d6b3cf74ea286726225ec2f2c3e4a8a08e7cff1a，配对封存 6fa1c7dc37065a4b4c53b642f95839f245fdcc75。
* Batch07 机制封存 b39157fd6321a06f08bb2b98c7e9b234c3908d5e，配对封存 6627af810f9cb387d191c00df1d0dfb31893c84f。
* Batch08 机制封存 b32c68880a063a053b74f03c713fc8d44771b6c9，配对封存 aaae254dae26c0a6bf49e60fbcf677f558a40cd0。
