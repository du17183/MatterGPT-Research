# 完整性核验

在实验同级副本执行以下命令。第一项含源码、原始训练输入及样本划分，第二项含候选封存、训练权重和所用上游脚本。打包脚本另行核对上游和 Q 系列清单以及原版 R2 的全部发行文件。

```bash
sha256sum --quiet -c config/pre.sha256
sha256sum --quiet -c config/run.sha256
sha256sum --quiet -c config/archived.sha256
for p in I??; do (cd "$p" && sha256sum --quiet -c SHA256SUMS); done
```

各批完整包独立保存自身 SHA256、源码 Git bundle 以及外部软链接列表，核对脚本见 src/check_archive.py。原始依赖没有打入归档。
* Batch09 机制封存 ad65da39144a2d7d5bed83bfbd27ebc1a5825496，配对封存 a1e1772b7df94a3bfdacf0d897468803a62ae604。
