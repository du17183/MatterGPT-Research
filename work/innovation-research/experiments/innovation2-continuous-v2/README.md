# 第六至十一批实测资料

先读 [汇总结论](Innovation2_Findings.md) 和 [研究判定](../innovation2-batch11/Research_Decision.md)。第九批的原诊断和修正版并列保存，解释以 [勘误](../innovation2-batch09/Correction.md) 为准。

总包包含六份原始批次归档、摘要索引和逐批散列。每份内层归档有独立代码、模块配置、运行日志、原始记录、Git bundle 和校验清单。部分权重、模型及上游项目以软链接或路径引用，需要本机原项目及合规的上游资源。批次索引延续到第 1 批，先前 1 至 5 批原始归档未重复打包。总包内额外保存旧批次的校验清单，复跑或查看旧实验原始文件需完整旧项目。

解开最外层 tar 后在全新的同级目录内运行以下命令，勿覆盖原件。

```bash
for b in 06 07 08 09 10 11; do
  sha256sum -c "Innovation2_Batch${b}.tar.gz.sha256" || exit 1
  tar -xzf "Innovation2_Batch${b}.tar.gz"
  (cd "innovation2-batch${b}" && sha256sum --quiet -c "Batch${b}_SHA256SUMS") || exit 1
done
(cd innovation2-continuous-v2 && sha256sum --quiet -c Innovation2_SHA256SUMS)
```

逐批重新计算请阅读各自的 Reproduction_Commands 文档。第六、七批代码与数据核验版本另列于第八批 Batch08_Code_Integrity.md，原有归档未被重写。汇总复算脚本 rollup.py 需原来的 1 至 11 批目录和旧版 innovation2-continuous 索引。
