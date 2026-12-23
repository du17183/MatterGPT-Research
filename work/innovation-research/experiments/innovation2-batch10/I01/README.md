## Batch10-I01　多层标量残差步长

Bachlechner 等（2020）[ReZero Is All You Need: Fast Convergence at Large Depth](https://arxiv.org/pdf/2003.04887)

以零初始化的修正标量控制前六层每一塔的整个块更新步长。保留原残差，新增系数从零学习扰动。区别于逐通道 FFN 重标定。
首个实测变化在第 1 层。新增参数 12，验证 NLL 0.451417。两套筛查带改变 4/48 个入槽位置上的文本。SCREEN_STOP。
训练的主目标为普通词交叉熵，具体辅助项和张量表达见实现。部署共用条件预填、提示和逐步生成路径。开发需比原六候选同底座和 MLE 多交付 ≥5%，质量护栏和配对线同时通过，吞吐按封存协议审核。

在独立复跑副本用 python -B I01/test.py 或 python -B I01/run.py cuda。所需输入见批次复现命令。
