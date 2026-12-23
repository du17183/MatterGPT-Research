## Batch06-I08　并行虚拟前缀 Parallel Prefix Bank

Li 与 Liang（2021）[Prefix-Tuning: Optimizing Continuous Prompts for Generation](https://arxiv.org/pdf/2101.00190)

第四层查询额外 6 个连续记忆向量，与原注意力分开归一后相加。无文本词和新提议，不挤占词位。额外参数可能过拟合。
首个实测变化在第 4 层。新增参数 12288，验证 NLL 0.422752。两套筛查带改变 2/48 个入槽位置上的文本。SCREEN_STOP。
训练的主目标为普通词交叉熵，具体辅助项和张量表达见实现。部署共用条件预填、提示和逐步生成路径。开发需比原六候选同底座和 MLE 多交付 ≥5%，质量护栏和配对线同时通过，吞吐按封存协议审核。

在独立复跑副本用 python -B I08/test.py 或 python -B I08/run.py cuda。所需输入见批次复现命令。
