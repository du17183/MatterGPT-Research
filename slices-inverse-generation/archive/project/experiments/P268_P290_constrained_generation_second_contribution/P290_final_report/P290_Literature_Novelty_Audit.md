# 文献与机制去重

访问日期 2026-12-07（北京时间）。链接用于核对公开方法或作者实现。已测强基线限定为总表标明的本地实现；外部仓库的端到端移植未执行。没有从相关论文引入跨任务效果量。

## I01–I03

条件于全局合法语言的分布、可达补全/重要性校正已有。这里的周期约束 oracle 只覆盖两步或小域，未显示新概率机制。

[P-GCD](https://starai.cs.ucla.edu/papers/DangICML26.pdf) · [ASAp](https://arxiv.org/abs/2405.21047) · [TreeCoder](https://doi.org/10.1145/3808347)。

## I04–I06

已有回退、草稿约束、树搜索。P166 N18 本地另有尾部修复；本轮只测 witness 单编辑增量。

[Approximately Aligned Decoding 作者实现](https://github.com/amazon-science/Approximately-Aligned-Decoding) · [DCCD](https://proceedings.mlr.press/v306/reddy26a.html) · [TreeCoder](https://doi.org/10.1145/3808347)。

## I07–I09

词表剪裁、GPU 约束更新和 mask 压缩有前驱。尚无周期状态专用布局在 H20 的独立收益。

[Neural Vocabulary Selection](https://arxiv.org/abs/1610.00072) · [Gram2Token](https://proceedings.mlr.press/v306/hua26b.html) · [CFGzip](https://arxiv.org/abs/2605.29986) · [XGrammar 源码文档](https://github.com/mlc-ai/xgrammar/blob/main/docs/start/constrained_decoding.md)。

## I10–I12

异步 grammar、迭代批处理和分块调度已有。历史 B2/B3 是可直接核查的强本地对照，相关机制不重复申报。

[XGrammar](https://catalyst.cs.cmu.edu/projects/xgrammar.html) · [Orca](https://www.usenix.org/conference/osdi22/presentation/yu) · [PagedAttention](https://arxiv.org/abs/2309.06180) · [Sarathi](https://arxiv.org/abs/2403.02310)。

## I13–I16

成本预测、缓存复用、预算配置已有近邻。I14 投影约束状态，与 P173 F03/F04 邻近；I16 需要稳定超过普通 UCB。

[Learning-to-rank for LLM scheduling](https://proceedings.neurips.cc/paper_files/paper/2024/file/6c8985579293e0209bdaa4f21bb1d237-Paper-Conference.pdf) · [FastServe](https://arxiv.org/abs/2305.05920) · [SGLang](https://arxiv.org/abs/2312.07104) · [XGrammar2](https://arxiv.org/abs/2601.04426) · [Test-time compute allocation](https://arxiv.org/abs/2408.03314)。

## I17–I20

形式化受限解码、差分模糊测试、语法模糊测试和风险门禁均有前驱。真实状态覆盖、故障注入、理论定理及端到端系统改善分开。

[Machine-checked constrained decoding](https://arxiv.org/abs/2611.38514) · [Lean 源码](https://github.com/ucsd-formal/constrained-decoding-formalization) · [NEZHA](https://www.cs.columbia.edu/~suman/docs/nezha.pdf) · [Pythia](https://arxiv.org/abs/2005.11498) · [Nautilus](https://www.ndss-symposium.org/ndss-paper/nautilus-fishing-for-deep-bugs-with-grammars/) · [Conformal Risk Control](https://arxiv.org/abs/2208.02814)。

## 本地历史

同一方法的学术去重需结合代码、逐目标结果和决策。[P268_Historical_Evidence.csv](../P268_baseline_audit/P268_Historical_Evidence.csv) 包含 P166、P173、P159、P225、P260 等真实路径与 SHA。
