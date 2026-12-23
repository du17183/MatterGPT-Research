# 复现及数据核验

本机从项目根目录运行以下命令。解包后可在同版本环境里直接运行 `bash replay.sh`。

```bash
source slices-inverse-generation/.rebuild_local/activate-cpu.sh
cd work/innovation-research/experiments/innovation2-window-search
bash replay.sh
```

[软件环境](config/env.json)为 Python 3.10.22、NumPy 2.2.6、SciPy 1.15.3、scikit-learn 1.7.2、pymatgen 2025.6.14。脚本不调用 GPU，在临时目录重建组池、候选特征和 CPU 统计模型，先计算开发上界，再核验独立预测后复制独立复核标签。重算静态对照、逐步查询、配对统计与并列敏感性。原始快照和清单不被覆盖。

- [初始筛查](config/plan.json)、[第二任务](config/allocation.json)和[行动规则](config/policy.json)记录各阶段约束。第二任务是第一项开发分析后单独提出的工作。开发记录不能当作独立确认。config 下的 SHA 记录供本地追溯，没有外部时间戳认证。
- `src/roster.py` 和 `src/newpanel.py` 记录基于原 JARVIS 压缩包与项目历史清单的提取。独立包使用已抽出的数据，不附整个第三方数据库。源压缩包摘要为 `03e5af365067117d97c73b83fc74b86f79cdba4cc592b346f5aa2209a24c3925`。第一任务的 test 名单只有特征，无复核标签。confirm 是第二任务的独立面板。
- [开发上界](results/dev_triples.csv)列出第一阶段每个三元组。第二任务结果目录的 static_actions 是每个静态基线的配对及查询索引，events 是每个序贯算法的锁定顺序、反馈和先验，transactions 是所有臂的逐条命中台账，blocks 是整批计数，policies 是汇总。结果按每臂独立计费。不可把同一标签在不同对照中的重复回放算成更多独立数据。
- [复跑日志](logs/replay.log)对重新拟合的浮点预测逐项要求绝对误差不超过 1e−11，再用封存的原概率文件复现原决策，逐字节比对结果表。首次重拟合最大偏差约 1.78×10⁻¹⁵，曾改变开发集 residual 点估计基线的并列配对，未改变该次总命中。另用未替换的重拟合预测核对 [主算法、mix 和 blend](logs/retrain_sensitivity.log)，两批决策均相同。
- [并列审计](results/ties.csv)固定三元组并枚举距最优分数不超过 1e−10 的指派。独立面板中 opt 可能为 63 至 121，residual 为 103 至 127。mix 与 blend 没有指派并列。这个敏感性区间没有用于挑选预测器。[遮蔽检查](results/verification.json)把主方法在每批未查的 18 条标签全部替为 NaN，逐步回放全部动作和反馈均一致。
- [C2、B3 相关关键文件](logs/frozen.log)依项目发布清单核验。[R2 发布件](logs/r2.log)四项通过。没有新生成、B3 作业、GPU 训练或新 DFT 计算。

[决策报告](Decision.md) · [方法与查重](Method.md) · [独立统计](results/confirm_stats.json)
