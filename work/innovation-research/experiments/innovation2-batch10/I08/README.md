## Batch10-I08　输出配分稳定项反传至主干

Zoph 等（2022）[ST-MoE: Designing Stable and Transferable Sparse Expert Models](https://arxiv.org/pdf/2202.08906)

计算有效位置 logsumexp 的平方均值，辅助约束中层适配器。借用 z-loss，在冻结读出下只训练中层，无专家路由。
首个实测变化在第 4 层。新增参数 24600，验证 NLL 0.451205。两套筛查带改变 10/48 个入槽位置上的文本。SCREEN_STOP。
训练的主目标为普通词交叉熵，具体辅助项和张量表达见实现。部署共用条件预填、提示和逐步生成路径。开发需比原六候选同底座和 MLE 多交付 ≥5%，质量护栏和配对线同时通过，吞吐按封存协议审核。

在独立复跑副本用 python -B I08/test.py 或 python -B I08/run.py cuda。所需输入见批次复现命令。
