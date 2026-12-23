## Batch10-I17　前缀分量起始事件

Hamilton 等（2017）[Inductive Representation Learning on Large Graphs](https://arxiv.org/pdf/1706.02216)

对闭合边统计两端全新与单端全新的事件，累计后向第四层回写。以邻域是否出现定义扩张过程，不追踪真实连通分量数量，不修改 C2。
首个实测变化在第 5 层。新增参数 1024，验证 NLL 0.451322。两套筛查带改变 16/48 个入槽位置上的文本。SCREEN_STOP。
训练的主目标为普通词交叉熵，具体辅助项和张量表达见实现。部署共用条件预填、提示和逐步生成路径。开发需比原六候选同底座和 MLE 多交付 ≥5%，质量护栏和配对线同时通过，吞吐按封存协议审核。

在独立复跑副本用 python -B I17/test.py 或 python -B I17/run.py cuda。所需输入见批次复现命令。
