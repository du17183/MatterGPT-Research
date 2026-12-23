## Batch06-I18　前缀关联计数分布 Incidence Profile

Ying 等（2021）[Do Transformers Really Perform Bad for Graph Representation?](https://arxiv.org/pdf/2106.05234)

第四层记录编号出现次数，聚合为已见、一次、两次、高次及最高频五维量，取 log1p 注入。只用已生成的编号，含未闭合的边，不用目标图。不同拓扑可有同分布。
首个实测变化在第 4 层。新增参数 17088，验证 NLL 0.422722。两套筛查带改变 6/48 个入槽位置上的文本。SCREEN_STOP。
训练的主目标为普通词交叉熵，具体辅助项和张量表达见实现。部署共用条件预填、提示和逐步生成路径。开发需比原六候选同底座和 MLE 多交付 ≥5%，质量护栏和配对线同时通过，吞吐按封存协议审核。

在独立复跑副本用 python -B I18/test.py 或 python -B I18/run.py cuda。所需输入见批次复现命令。
