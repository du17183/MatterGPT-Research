## Batch08-I07　双塔跨相关去冗余

Zbontar 等（2021）[Barlow Twins: Self-Supervised Learning via Redundancy Reduction](https://arxiv.org/pdf/2103.03230)

训练时将第四层双塔投影到 24 维，在有效位置上使跨相关矩阵接近单位阵。把两种条件表示看作两视图，风险是过分抹掉条件差别。
首个实测变化在第 4 层。新增参数 36912，验证 NLL 0.422576。两套筛查带改变 9/48 个入槽位置上的文本。SCREEN_STOP。
训练的主目标为普通词交叉熵，具体辅助项和张量表达见实现。部署共用条件预填、提示和逐步生成路径。开发需比原六候选同底座和 MLE 多交付 ≥5%，质量护栏和配对线同时通过，吞吐按封存协议审核。

在独立复跑副本用 python -B I07/test.py 或 python -B I07/run.py cuda。所需输入见批次复现命令。
