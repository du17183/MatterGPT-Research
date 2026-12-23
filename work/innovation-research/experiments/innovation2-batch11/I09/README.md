## Batch11-I09　分支更新体积正则

Kulesza 与 Taskar（2012）[Determinantal Point Processes for Machine Learning](https://arxiv.org/pdf/1207.6083)

通过中心化通道尺度经共同投影后得到六个向量，在训练中最大化正则化 Gram 行列式。只借用行列式度量，无候选事后筛选，无增加槽。矩阵满秩也不保证 3D 唯一。
首个实测变化在第 4 层。新增参数 24744，验证 NLL 0.519603。两套筛查带改变 7/48 个入槽位置上的文本。SCREEN_STOP。
训练的主目标为普通词交叉熵，具体辅助项和张量表达见实现。部署共用条件预填、提示和逐步生成路径。开发需比原六候选同底座和 MLE 多交付 ≥5%，质量护栏和配对线同时通过，吞吐按封存协议审核。

在独立复跑副本用 python -B I09/test.py 或 python -B I09/run.py cuda。所需输入见批次复现命令。
