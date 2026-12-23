# 4　复现与证据索引

环境为 Python 3.12.3、NumPy 2.2.6、pandas 2.3.3、SciPy 1.16.3、scikit-learn 1.7.2、spglib 2.7.0、pymatgen 2025.6.14。全部运行在 CPU，仅拟合小型表格分类器。无生成训练，无新增 CIF 或 B3 作业。

## 便携包复算

解压后进入 Inversion_Audit_20261223。已存 9,672 条主输入的原 SLICES、原 CIF、请求编号和摘要，及去重前的来源索引。无 CIF 的记录没有虚构标签。历史归档与完整外部库未重新分发。精确复算要求一致的软件环境。

```bash
sha256sum --quiet -c SHA256SUMS
python3 src/replay.py
python3 src/replay.py --models --labels
```

第一条复算路径从既有逐样本预测重建 9 份统计表。第二条重算 0.01 Å 与 0.10 Å 标签、读取已存数值特征重新拟合 CPU 分类器并比对结果。程序在临时目录执行，不改原始结果。可见的 spglib 诊断是库在内部搜索时产生的日志，最终标签和缺失计数另行核对。

## 当前机器重放全部特征

从本轮结果目录执行。依赖原机 SLICES 的空间群编码表，只用于前缀对照。主模型从未读取前缀特征。

```bash
source env.sh
(cd "$R" && sha256sum --quiet -c "$Z/config/assets.sha256")
for f in config/*.lock; do sha256sum --quiet -c "$f"; done
"$PY" src/replay.py --models --features --labels
bash src/integrity.sh
```

[完整回放](logs/full_verify.log)已核验开发与反证的原始字节摘要、全部标签、特征、模型预测、17 份结果 CSV 和条件上界 JSON。四种方法的开发折由同一组元素集合划分。仅保留可复现的分类器参数、特征和预测，不分发可执行模型序列化文件。

## 原始流程

- [历史检索](src/prior.py)、[历史命中](results/related.csv)、[研究方案](config/study.md)、[方法锁定](config/method.md)、[追加反证](config/falsify.md)。锁文件用于验证文件内容，未使用第三方时间戳。
- [回执核对](src/inputs.py)审核每个 draw 目录并检查成分、标签和摘要。[外部适配](src/falsify.py)复用同一提取和分类代码，切换到另行登记的补充来源。wave2 的少量队列使用 id，对应格式异常原样保留在 logs/format_exception.log。
- [图算法](src/graph.py)、[特征表](src/features.py)、[分组拟合](src/eval.py)、[独立运行](src/ext.sh)、[配对统计](src/pair.py)、[灵敏度](src/diagnose.py)、[跨连接检查](src/novel.py)、[实现检验](src/check.py)、[绘图](src/figure.py)。
- [首次回放日志](logs/first_replay.log)记录了临时目录没有挂入去重表的错误。补入只读表后重新跑完全套流程，见[最终回放](logs/full_verify.log)。[实验前](logs/pre.log)与[实验后](logs/post.log)的校验输出一致。
- 输入来源与输出由 [SHA256 清单](SHA256SUMS)锁定。原工作区生成档案仍在 work/innovation-research/experiments 下。包内 results/dev_all.csv、results/external_all.csv 的 path 列相对于这个目录。

