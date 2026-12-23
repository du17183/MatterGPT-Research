## Batch09-I13　跨层扩张时间卷积

Yu 与 Koltun（2015）[Multi-Scale Context Aggregation by Dilated Convolutions](https://arxiv.org/pdf/1511.07122)

从两层历史值取一、二、四步延迟，以深度和时间联合卷积回写。与单层移位、动态短边窗不同，直接学习二维非连续模板。仅六参数。
首个实测变化在第 6 层。新增参数 6，验证 NLL 0.422745。两套筛查带改变 9/48 个入槽位置上的文本。SCREEN_STOP。
训练的主目标为普通词交叉熵，具体辅助项和张量表达见实现。部署共用条件预填、提示和逐步生成路径。开发需比原六候选同底座和 MLE 多交付 ≥5%，质量护栏和配对线同时通过，吞吐按封存协议审核。

在独立复跑副本用 python -B I13/test.py 或 python -B I13/run.py cuda。所需输入见批次复现命令。
