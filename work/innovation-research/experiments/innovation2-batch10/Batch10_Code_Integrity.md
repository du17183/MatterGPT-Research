# 完整性核验

在实验同级副本执行以下命令。第一项含源码、原始训练输入及样本划分，第二项含候选封存、训练权重和所用上游脚本。打包脚本另行核对上游和 Q 系列清单以及原版 R2 的全部发行文件。

```bash
sha256sum --quiet -c config/pre.sha256
sha256sum --quiet -c config/run.sha256
sha256sum --quiet -c config/archived.sha256
for p in I??; do (cd "$p" && sha256sum --quiet -c SHA256SUMS); done
```

各批完整包独立保存自身 SHA256、源码 Git bundle 以及外部软链接列表，核对脚本见 src/check_archive.py。原始依赖没有打入归档。
* Batch10 机制封存 ad6d61e0c82b4cc19d625b1b06fbd7cc8b6b4bb9，配对封存 0cf95458a6df9c5cdfca270f63d809fd9fd92c1b。
