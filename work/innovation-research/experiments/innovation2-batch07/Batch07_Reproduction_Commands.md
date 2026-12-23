# 主干实验复现

本地需要冻结项目、相邻实验、CPU 与 4090 环境。原始模型、物性模型与受限依赖仅保留路径和校验，须按原有许可取得。压缩包保留实测结果，Git 包保留源码和封存顺序。历史文件中有本机绝对路径。先在解压目录核对。

```bash
sha256sum --quiet -c Batch07_SHA256SUMS
for p in I??; do (cd "$p" && sha256sum --quiet -c SHA256SUMS); done
sha256sum --quiet -c config/archived.sha256
sha256sum --quiet -c config/pre.sha256
sha256sum --quiet -c config/run.sha256
```

仅复算在同级实验副本运行 bash src/rescore.sh。它依次重算 B3 计费和 D4 交付、匹配三维结构、核对 CIF 字节、分析训练与生成记录，不训练模型或发起新 B3。首次建立的 raw/validation 目录是三维匹配的缓存。完整重新实验须用新的同级副本。

```bash
git clone report/Batch07.bundle ../innovation2-replay07
cd ../innovation2-replay07
bash src/reproduce.sh
```

脚本按封存的 config/live-seal.json 与 roster 文件复跑。名单生成使用 src/rosters_new.py 和 src/prior.py，历史暴露会变化，复跑不重新抽样。原始输入按 src/data.py 重建。src/fit.py 只更新新增参数，保存单独权重。单独方法可在已有输入的新副本中使用 python -B I01/test.py 和 GPU 环境 python -B I01/run.py cuda。src/screen.py 0 和 1 分别运行一套随机带，src/plan.py 按预先规定规则选择，src/series.sh 每组 180 秒超时。二进制序列化和时间可能有差异，复跑保留原散列并要求选中集合一致。

早期 config/task.md 为历史参考。当前按用户的主干内部改造要求分成四个方向，不将参数差异单列。20 项均用真实主干执行。每臂沿用 W48 auto，固定共享快版、未优化原六候选、W49 S2 另行对照。中间层普通适配器与候选同为 24 步训练，AdamW 学习率 0.0005，梯度范数上限 1。既有训练分区的不重复组成取 192 拟合、64 验证。每套筛查八个组成、48 条提议。完整开发重放同一批 A 组成并加入 B，筛查没有物理重构，重放不充作独立验证。正式六组须全部严格超过 10%。

新增表用 python -B src/pair_flow.py 从第六批和本批完成的 E3 文件复算。src/unseen.py 只作未暴露组成的编码前计数，不用于候选选择。该批所有方法在 48 词位置检查整段和增量一致性，用前 32 位置检查后缀泄漏。首次 24 步短样本未触发连续两条边的 I16，改用更长测试覆盖机制。CPU 逐层定位使用单线程和 1e-5 变化检测阈值以排除微小舍入差。未改变验收。
