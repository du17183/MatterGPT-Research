## Batch10-I05　块后统计量回投

Xiong 等（2020）[On Layer Normalization in the Transformer Architecture](https://arxiv.org/pdf/2002.04745)

用第四层块前的均值方差校正块后输出，插值回写。受归一化位置启发，跨整块做统计匹配，不交换双塔的统计量。
首个实测变化在第 4 层。新增参数 1024，验证 NLL 0.451431。两套筛查带改变 0/48 个入槽位置上的文本。SCREEN_STOP。
训练的主目标为普通词交叉熵，具体辅助项和张量表达见实现。部署共用条件预填、提示和逐步生成路径。开发需比原六候选同底座和 MLE 多交付 ≥5%，质量护栏和配对线同时通过，吞吐按封存协议审核。

在独立复跑副本用 python -B I05/test.py 或 python -B I05/run.py cuda。所需输入见批次复现命令。
